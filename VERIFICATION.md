# Verification

Date: 2026-12-17. All outputs below are real, captured from local runs.

## Unit tests

```
$ python3 -m unittest discover -s tests -v
test_150_pages (test_kdp_preflight.GutterTests.test_150_pages) ... ok
test_151_pages_steps_up (test_kdp_preflight.GutterTests.test_151_pages_steps_up) ... ok
test_boundary_warning (test_kdp_preflight.GutterTests.test_boundary_warning) ... ok
test_spine_264_cream (test_kdp_preflight.GutterTests.test_spine_264_cream) ... ok
test_encrypt_detected (test_kdp_preflight.PdfTests.test_encrypt_detected) ... ok
test_mediabox_ne_cropbox (test_kdp_preflight.PdfTests.test_mediabox_ne_cropbox) ... ok
test_objstm_pages (test_kdp_preflight.PdfTests.test_objstm_pages) ... ok
test_plain_pdf (test_kdp_preflight.PdfTests.test_plain_pdf) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.002s

OK
```

Coverage includes the 150/151-page gutter step, boundary warning,
compressed object streams (ObjStm), MediaBox != CropBox and /Encrypt
detection.

## Cross-check against the BookTemplatesPro calculator

Fetched https://booktemplatespro.com/calculator/ on 2026-12-17 and read
its inline script. Coefficients found: cream 0.0025 in/page, white
0.002252 in/page, groundwood 0.00235 in/page. Safe gutter ladder:
18 mm (<=150 pp), 22 mm (151-300), 25 mm (301-500), 28 mm (501-700),
31 mm (>700). This tool uses the same coefficients and ladder.

The calculator's default state is 264 pages on cream paper, showing
spine 16.76 mm (0.660 in) and gutter 22.0 mm (0.866 in). Local run:

```
$ python3 kdp_preflight.py --pages 264
Pages: 264  Paper: cream  Trim: 6.0 x 9.0 in  Bleed: False
Inside gutter: KDP minimum 0.5 in, safe 22 mm (0.866 in)
Spine width: 16.76 mm (0.66 in)
Interior page: 6.0 x 9.0 in
Full cover (with 0.125 in bleed): 12.91 x 9.25 in (327.9 x 234.9 mm)
```

Spine and gutter match the calculator exactly. The calculator's
default trim size was not read, so cover dimensions were not compared.
No paid template was purchased or evaluated.
