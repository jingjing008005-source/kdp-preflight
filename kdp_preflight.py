#!/usr/bin/env python3
"""kdp-preflight: zero-dependency Amazon KDP paperback preflight checker.

Reads a manuscript PDF (page count, MediaBox/CropBox, object streams,
encryption) or a plain page count, then reports the KDP inside-gutter
minimum, a safe recommended gutter, spine width, bleed size and full
cover dimensions. Standard library only.
"""
import argparse
import json
import re
import sys
import zlib

# KDP spine caliper, inches per page (matches KDP help pages and the
# BookTemplatesPro calculator checked 2026-12-17).
CALIPER_IN = {"cream": 0.0025, "white": 0.002252, "groundwood": 0.00235}
# (max pages in band, KDP minimum inside gutter in inches,
#  safe recommended gutter in mm)
GUTTER_BANDS = [
    (150, 0.375, 18),
    (300, 0.5, 22),
    (500, 0.625, 25),
    (700, 0.75, 28),
    (828, 0.875, 31),
]
BLEED_IN = 0.125
BOUNDARIES = [150, 300, 500, 700]


def gutter_for(pages):
    for max_pages, minimum_in, safe_mm in GUTTER_BANDS:
        if pages <= max_pages:
            return minimum_in, safe_mm
    return GUTTER_BANDS[-1][1], GUTTER_BANDS[-1][2]


def _streams(data):
    """Yield decompressed FlateDecode stream bodies (incl. ObjStm)."""
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", data, re.S):
        raw = m.group(1).rstrip(b"\r\n")
        try:
            yield zlib.decompress(raw)
        except zlib.error:
            continue


def _boxes(text, name):
    out = []
    for m in re.finditer(
        rb"/" + name + rb"\s*\[\s*([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s*\]",
        text,
    ):
        out.append(tuple(float(x) for x in m.groups()))
    return out


def parse_pdf(data):
    """Return dict with pages, mediaboxes, cropboxes, encrypted, objstm."""
    if not data.startswith(b"%PDF"):
        raise ValueError("not a PDF file")
    expanded = [data]
    objstm = b"/ObjStm" in data
    for body in _streams(data):
        expanded.append(body)
    blob = b"\n".join(expanded)
    page_objs = len(re.findall(rb"/Type\s*/Page(?![s\w])", blob))
    counts = [int(x) for x in re.findall(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", blob, re.S)]
    counts += [int(x) for x in re.findall(rb"/Count\s+(\d+)[^>]*?/Type\s*/Pages\b", blob, re.S)]
    pages = page_objs or (max(counts) if counts else 0)
    if counts and page_objs and max(counts) != page_objs:
        pages = max(counts)
    return {
        "pages": pages,
        "mediaboxes": _boxes(blob, b"MediaBox"),
        "cropboxes": _boxes(blob, b"CropBox"),
        "encrypted": b"/Encrypt" in data,
        "object_streams": objstm,
    }


def box_size_in(box):
    return ((box[2] - box[0]) / 72.0, (box[3] - box[1]) / 72.0)


def analyse(pages, trim_w, trim_h, paper, bleed, pdf=None):
    warnings = []
    if pages < 24:
        warnings.append("KDP paperbacks need at least 24 pages.")
    if pages > 828:
        warnings.append("Over 828 pages: exceeds KDP paperback maximum for most trims.")
    for b in BOUNDARIES:
        if abs(pages - b) <= 10:
            warnings.append(
                f"Boundary warning: {pages} pages is within 10 of the {b}-page "
                "gutter step; adding/removing a few pages changes the required gutter."
            )
    gutter_min_in, gutter_safe_mm = gutter_for(pages)
    spine_in = pages * CALIPER_IN[paper]
    bleed_in = BLEED_IN if bleed else 0.0
    interior_w = trim_w + (BLEED_IN if bleed else 0.0)
    interior_h = trim_h + (2 * BLEED_IN if bleed else 0.0)
    cover_w = 2 * trim_w + spine_in + 2 * BLEED_IN
    cover_h = trim_h + 2 * BLEED_IN
    result = {
        "pages": pages,
        "paper": paper,
        "trim_in": [trim_w, trim_h],
        "bleed": bleed,
        "gutter_min_in": gutter_min_in,
        "gutter_safe_mm": gutter_safe_mm,
        "gutter_safe_in": round(gutter_safe_mm / 25.4, 3),
        "spine_in": round(spine_in, 3),
        "spine_mm": round(spine_in * 25.4, 2),
        "interior_page_in": [round(interior_w, 3), round(interior_h, 3)],
        "cover_in": [round(cover_w, 3), round(cover_h, 3)],
        "cover_mm": [round(cover_w * 25.4, 1), round(cover_h * 25.4, 1)],
        "warnings": warnings,
    }
    if pdf is not None:
        result["pdf"] = {
            "encrypted": pdf["encrypted"],
            "object_streams": pdf["object_streams"],
            "mediabox_sizes_in": [list(map(lambda v: round(v, 3), box_size_in(b))) for b in pdf["mediaboxes"]],
            "cropbox_sizes_in": [list(map(lambda v: round(v, 3), box_size_in(b))) for b in pdf["cropboxes"]],
        }
        if pdf["encrypted"]:
            warnings.append("PDF is encrypted (/Encrypt present); KDP will reject it.")
        if pdf["mediaboxes"] and pdf["cropboxes"]:
            if pdf["mediaboxes"][0] != pdf["cropboxes"][0]:
                warnings.append(
                    "MediaBox != CropBox: KDP uses the trim/crop area; "
                    "check the visible page size matches your trim + bleed."
                )
        expected = (round(interior_w, 2), round(interior_h, 2))
        for b in pdf["cropboxes"] or pdf["mediaboxes"]:
            w, h = box_size_in(b)
            if abs(w - expected[0]) > 0.02 or abs(h - expected[1]) > 0.02:
                warnings.append(
                    f"Page box {w:.3f} x {h:.3f} in does not match expected "
                    f"interior {expected[0]} x {expected[1]} in."
                )
                break
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description="Amazon KDP paperback preflight (zero dependencies)")
    ap.add_argument("pdf", nargs="?", help="manuscript PDF to inspect")
    ap.add_argument("--pages", type=int, help="page count (instead of a PDF)")
    ap.add_argument("--trim", default="6x9", help="trim size in inches, e.g. 6x9 (default)")
    ap.add_argument("--paper", choices=sorted(CALIPER_IN), default="cream")
    ap.add_argument("--bleed", action="store_true", help="interior uses full bleed")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)
    try:
        trim_w, trim_h = (float(x) for x in args.trim.lower().split("x"))
    except ValueError:
        ap.error("--trim must look like 6x9")
    pdf = None
    if args.pdf:
        with open(args.pdf, "rb") as fh:
            pdf = parse_pdf(fh.read())
        pages = args.pages or pdf["pages"]
        if not pages:
            print("Could not determine page count from PDF.", file=sys.stderr)
            return 2
    elif args.pages:
        pages = args.pages
    else:
        ap.error("give a PDF path or --pages N")
    r = analyse(pages, trim_w, trim_h, args.paper, args.bleed, pdf)
    if args.json:
        print(json.dumps(r, indent=2))
        return 0
    print(f"Pages: {r['pages']}  Paper: {r['paper']}  Trim: {trim_w} x {trim_h} in  Bleed: {args.bleed}")
    print(f"Inside gutter: KDP minimum {r['gutter_min_in']} in, safe {r['gutter_safe_mm']} mm ({r['gutter_safe_in']} in)")
    print(f"Spine width: {r['spine_mm']} mm ({r['spine_in']} in)")
    print(f"Interior page: {r['interior_page_in'][0]} x {r['interior_page_in'][1]} in")
    print(f"Full cover (with 0.125 in bleed): {r['cover_in'][0]} x {r['cover_in'][1]} in "
          f"({r['cover_mm'][0]} x {r['cover_mm'][1]} mm)")
    for w in r["warnings"]:
        print(f"WARNING: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
