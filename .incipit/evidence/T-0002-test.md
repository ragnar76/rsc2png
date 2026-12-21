# T-0002 test evidence (tester, build order)

State tested: working tree on top of a4e73ac; new files tests/rscgen_objs.py, tests/test_objects.py; tests/run_tests.py gets 3 lines (import, selftest call, product call). rscgen.py and scripts/check.sh not touched.

Design notes
- Own files instead of extending rscgen.py (to avoid clashing with the parallel T-0005 work). The generator is `tests/rscgen_objs.py`; its docstring names core-format.md F1, F3-F7, F9.
- A G_IMAGE cannot express a width that is not a multiple of 16 (bi_wb is in bytes, even; F5). "Non-multiple-of-16 width" is therefore tested two ways: an image drawn 20 px wide (bi_wb 4, PNG expected 32 px wide, padding white) and a 20x6 mono icon (ICONBLK width 20, stride 4 bytes, PNG expected 20 px; derived from F4, "unconfirmed for non-multiples" there).
- Expected image for G_IMAGE: opaque, bit 1 black, bit 0 white (owner decision for mono output plus F5/F6; the opacity of an image without mask is my reading, not stated by the spec: flag for the owner/auditor).
- Matching by content as a multiset; no file names used.

## AC-1 (ticket criterion 1): generators
Inspection of tests/rscgen_objs.py plus `count_objects.count_objects` on every file: partly_masked_icon {icon:1}, odd_width_image {image:1}, mixed_three {image:1, icon:2}, free_image_only {0,0,0} with nimages 1, object_less {0,0,0}, mixed_with_free_image {image:1}. Header words follow F1 (nstring before nimages). Mixed file mixes G_ICON, G_IMAGE, G_ICON in one tree. PASS.
Independent check of the layout: a scratch decoder (not in the repo, /tmp scratchpad fake.py) written from F1-F7 only parsed all files and produced the expected grids (see below). PASS.

## Criterion 2: cases in run_tests.py
`python3 -I tests/run_tests.py` now runs per binary: AC-1 count for the 3-object file (3 PNG), AC-2/AC-4 pixel-exact incl. alpha (via pngcmp) for icon, image, mixed file, image+free; object-less case (stderr message, exit 1 or 2, no PNG). PASS (cases exist and run).

## Criterion 3: free image
Case "free image only" and "image object plus free image": assert only PNG count (1 and 2); the content check of the second one covers only the object PNG (`expected[:n_obj]`). PASS.

## Criterion 4: cases fail against a stub
Stub: `fake/stub.sh` exits 0 and writes nothing. Driver calls test_objects.product_tests on it: 10 FAIL lines, no PASS line among the new cases, including the object-less case (exit 0). PASS.
Against the real product build (build/rsc2png and build/rsc2png-san; the product does not export yet, as the existing icon case also fails): 20 FAIL, the object-less case PASSes (exit 1 with message).
Positive proof that the cases can pass: scratch decoder `fake.py` (reference implementation written from the format notes) gives 0 failed for all new cases.
Mutants of the decoder, each caught:
- MUT=invmask (mask polarity inverted): 2 FAIL (partly masked icon, 3 mixed objects).
- MUT=nofree (free images skipped): 2 FAIL (both free-image cases).
- MUT=emptyok (object-less file exits 0): 1 FAIL (object-less case).
PASS.

## Criterion 5: selftest stage
`python3 -I tests/run_tests.py --selftest`: all passed (existing cases plus 11 new "selftest objects" cases, among them matcher accepts any order, reports a missing PNG, detects one wrong pixel). `scripts/check.sh`: build, lint, selftest, be-env, pngout PASS; test FAIL (20, product exports nothing yet; same as before my change for the existing icon case), realfiles FAIL (product exports nothing). No case uses file names. PASS.

Verdict: PASS for the tester-built tooling. The product-side `test` stage fails until the exporter exists; that is not a defect of this ticket. Audit pending (audit_required).
