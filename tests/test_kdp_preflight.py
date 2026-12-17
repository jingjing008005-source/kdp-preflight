import os
import sys
import unittest
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import kdp_preflight as kp


def make_pdf(pages=3, mediabox=(0, 0, 432, 648), cropbox=None, encrypt=False, objstm=False):
    objs = []
    kids = " ".join(f"{4 + i} 0 R" for i in range(pages))
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {pages} >>".encode())
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    page_dicts = []
    for _ in range(pages):
        d = f"<< /Type /Page /Parent 2 0 R /MediaBox [{mediabox[0]} {mediabox[1]} {mediabox[2]} {mediabox[3]}]"
        if cropbox:
            d += f" /CropBox [{cropbox[0]} {cropbox[1]} {cropbox[2]} {cropbox[3]}]"
        d += " >>"
        page_dicts.append(d.encode())
    if objstm:
        header = b""
        body = b""
        offset = 0
        for i, d in enumerate(page_dicts):
            header += f"{4 + i} {offset} ".encode()
            body += d
            offset += len(d)
        stream = zlib.compress(header + body)
        objs.append(
            b"<< /Type /ObjStm /N " + str(pages).encode() + b" /First " + str(len(header)).encode()
            + b" /Filter /FlateDecode /Length " + str(len(stream)).encode()
            + b" >>\nstream\n" + stream + b"\nendstream"
        )
    else:
        objs.extend(page_dicts)
    out = b"%PDF-1.5\n"
    for i, o in enumerate(objs, 1):
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    trailer = b"<< /Size 99 /Root 1 0 R"
    if encrypt:
        trailer += b" /Encrypt 9 0 R"
    trailer += b" >>"
    out += b"trailer\n" + trailer + b"\n%%EOF\n"
    return out


class GutterTests(unittest.TestCase):
    def test_150_pages(self):
        r = kp.analyse(150, 6, 9, "cream", False)
        self.assertEqual(r["gutter_min_in"], 0.375)
        self.assertEqual(r["gutter_safe_mm"], 18)

    def test_151_pages_steps_up(self):
        r = kp.analyse(151, 6, 9, "cream", False)
        self.assertEqual(r["gutter_min_in"], 0.5)
        self.assertEqual(r["gutter_safe_mm"], 22)

    def test_boundary_warning(self):
        r = kp.analyse(148, 6, 9, "cream", False)
        self.assertTrue(any("Boundary" in w for w in r["warnings"]))

    def test_spine_264_cream(self):
        r = kp.analyse(264, 6, 9, "cream", False)
        self.assertEqual(r["spine_in"], 0.66)
        self.assertEqual(r["spine_mm"], 16.76)


class PdfTests(unittest.TestCase):
    def test_plain_pdf(self):
        info = kp.parse_pdf(make_pdf(pages=5))
        self.assertEqual(info["pages"], 5)
        self.assertFalse(info["encrypted"])
        self.assertEqual(info["mediaboxes"][0], (0, 0, 432, 648))

    def test_objstm_pages(self):
        info = kp.parse_pdf(make_pdf(pages=7, objstm=True))
        self.assertTrue(info["object_streams"])
        self.assertEqual(info["pages"], 7)

    def test_mediabox_ne_cropbox(self):
        info = kp.parse_pdf(make_pdf(pages=2, cropbox=(9, 9, 423, 639)))
        r = kp.analyse(info["pages"], 6, 9, "cream", False, info)
        self.assertTrue(any("MediaBox != CropBox" in w for w in r["warnings"]))

    def test_encrypt_detected(self):
        info = kp.parse_pdf(make_pdf(pages=2, encrypt=True))
        self.assertTrue(info["encrypted"])
        r = kp.analyse(2, 6, 9, "cream", False, info)
        self.assertTrue(any("encrypted" in w for w in r["warnings"]))


if __name__ == "__main__":
    unittest.main()
