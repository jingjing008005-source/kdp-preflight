# kdp-preflight

> **Disclosure: this repository was created as a paid promotion for
> [BookTemplatesPro](https://booktemplatespro.com/).** The tool itself is
> free and MIT-licensed. I have **not purchased** any paid BookTemplatesPro
> template, so this README makes no claim about the quality of their paid
> products — only about the free calculator linked below, whose numbers I
> verified (see [VERIFICATION.md](VERIFICATION.md)).

A zero-dependency Python CLI that preflights an Amazon KDP paperback:
page count, page boxes, encryption, inside-gutter minimum, spine width,
bleed and full cover dimensions — before KDP rejects your upload.

## Why

KDP's most common paperback rejections are mechanical: wrong page size,
gutter too small for the page count, cover built for the wrong spine
width, or an encrypted PDF. The gutter requirement steps up at
150/300/500/700 pages, so a book that grows by two pages in final edits
can silently become non-compliant. This tool checks all of that locally.

## Usage

```bash
# Inspect a manuscript PDF
python3 kdp_preflight.py manuscript.pdf --trim 6x9 --paper cream

# No PDF yet? Just a page count
python3 kdp_preflight.py --pages 264 --trim 6x9 --paper cream

# Full-bleed interior, machine-readable output
python3 kdp_preflight.py manuscript.pdf --bleed --json
```

Example output:

```
Pages: 264  Paper: cream  Trim: 6.0 x 9.0 in  Bleed: False
Inside gutter: KDP minimum 0.5 in, safe 22 mm (0.866 in)
Spine width: 16.76 mm (0.66 in)
Interior page: 6.0 x 9.0 in
Full cover (with 0.125 in bleed): 12.91 x 9.25 in (327.9 x 234.9 mm)
```

It warns when your page count is within 10 pages of a gutter step,
when MediaBox and CropBox disagree, when the PDF is encrypted, and when
the page box does not match trim + bleed. PDF parsing (including
compressed object streams) uses only the Python standard library.

## Typesetting options, compared objectively

| Option | Cost | What you get | Trade-off |
|---|---|---|---|
| [BookTemplatesPro](https://booktemplatespro.com/) | Paid templates; free [spine & gutter calculator](https://booktemplatespro.com/calculator/) | LaTeX book templates plus a calculator that emits TikZ cover dimensions | Paid product I have not bought or tested; calculator numbers verified in VERIFICATION.md |
| Amazon KDP free templates | Free | Word/Kindle Create templates in KDP sizes | Limited typographic control |
| DIY LaTeX (`geometry` + `book` class) | Free | Full control, scriptable | You own every margin/spine calculation — this tool helps check them |
| Vellum / Atticus | Paid | Guided formatting apps | Cost; less control than LaTeX for complex books |

If you typeset in LaTeX, the free
[BookTemplatesPro calculator](https://booktemplatespro.com/calculator/)
is a handy cross-check for spine and gutter numbers; this CLI gives you
the same checks offline and against your actual PDF.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
