# T-0002 audit (auditor)

Verdict: PASS (with notes N1-N4 for the architect/owner)

## Commits (read: `git log --stat -- tests/rscgen_objs.py tests/test_objects.py tests/run_tests.py`)
- Only 8a950a3 touches rscgen_objs.py and test_objects.py; run_tests.py has 8a950a3 (+3 lines: import, selftest call, product call; read via `git show 8a950a3 -- tests/run_tests.py`) after the setup commit. Nothing after the tester verdict.
- `git show --stat 8a950a3`: the commit also contains tests/rscgen_broken.py, .incipit/tasks/T-0005.json and .incipit/decisions.json (T-0005 work). Read: none of the T-0002 files imports rscgen_broken. For T-0002 it does not matter (no code dependency, no effect on cases); it is a commit hygiene issue only (derived: T-0005 history now has its generator under a T-0002 commit).

## Spec / format conformance
- read: tests/rscgen_objs.py docstring names core-format F1, F3-F7, F9. Header word order (nstring before nimages), OBJECT 24 bytes, types 23/31, ICONBLK 34, BITBLK 14 with bi_wb in even bytes, MSB first, mask 1 opaque, data 1 black, frimg table of 32-bit offsets into the BITBLK array, object-less file with nobs 0: all match docs/research/core-format.md (lines 11-17, 48-99). Expected grids are built in the generator from the input bit grids, not from product code (read: icon_expected, image_expected). Independent.
- read: P-0004 (.incipit/proposals/P-0004.json, status pending): mono = black/white RGBA, mask 0 = alpha 0, G_IMAGE every pixel alpha 255. The expected grids follow this (BLACK/WHITE/CLEAR, image opaque). Data bit set outside the mask is expected transparent (CLEAR) which is the architect's recommendation, still open for the owner (SPEC 11). Cases pin that choice; must be revisited if the owner picks EmuTOS behaviour.
- read: pngcmp.diff treats two alpha-0 pixels as equal regardless of colour (tests/pngcmp.py line 20-21). P-0004 asks for colour channels 255,255,255 on transparent pixels; this is not enforced by the tests (note N3, not a defect of this ticket since the proposal is pending).

## Honest evidence / can the cases fail
- read: matching is by content, multiset, order independent (test_objects.match); no file names used besides the output directory; PNG counts asserted per case. Selftest checks the matcher on a wrong pixel, a missing PNG, reversed order (read lines 68-79). Selftest also asserts the expected icon has transparent, black and white pixels, so polarity inversion changes expected data.
- read: free-image cases assert only the count for the free image; the object PNG in the second case is matched by content. Matches criterion 3.
- read: object-less case requires non-zero exit (1 or 2), non-empty stderr that is not a sanitizer report, and no PNG. Fails against exit-0 stub.
- Tester evidence (T-0002-test.md): stub gives 10 FAIL, mutants invmask, nofree, emptyok caught. The reference decoder `fake.py` is in the scratchpad, not in the repository, so the mutation runs cannot be repeated by others (note N4, derived). By reading the code I judge the claims plausible: a product that writes no PNG fails every pixel and count check; a product ignoring the mask fails the partly masked icon.
- No stubs, skipped checks or weakened assertions found.

## Scope
- Ticket scope said "extend tests/rscgen.py"; the tester made new files rscgen_objs.py/test_objects.py and left rscgen.py untouched, with a stated reason (parallel T-0005). Same outputs, no product code touched. Acceptable (note).
- Case generators for colour icons, broken files and product code: none in the T-0002 files. In scope.

## The two flagged points
1. 20 px G_IMAGE gives a 32 px PNG, 20 px icon gives a 20 px PNG (N1). Basis for 32: core-format F5 (EmuTOS blits bi_wb*8 wide) and the fact BITBLK has no pixel width; basis for 20 on the icon: ICONBLK ib_wicon, F4 (unconfirmed for non-multiples). The generator sets ob_width to 20 in the OBJECT for the image (read: build, `_obj(... o[2], len(o[1]))`), so a product using ob_width would legitimately produce 20 px. P-0004 says "width is the pixel width from the structure (padding bits ... are not output)", which does not decide it for G_IMAGE. The case therefore pins an interpretation that SPEC does not state. Not a FAIL (F5 supports it, the tester flagged it, no spec text contradicts it), but the architect should put the rule for G_IMAGE width into SPEC before the exporter ticket is accepted against this case; otherwise a correct implementation could fail it.
2. Mono G_IMAGE assumed opaque black/white: consistent with P-0004 text ("every pixel alpha 255"). EmuTOS draws bit 0 transparent (F5 line 61), so this is a policy choice; P-0004 is not applied yet (status pending) so the case rests on the owner decision recorded in the T-0002 ticket comment. Judged against the P-0004 text: conforms.

## Other notes
- N2: F9 says real thgtxt files seem to point object/tedinfo/iconblk tables to 0x3C (unverified); the generator uses 36. Both exercise the "count 0, offset not validated" hazard only partly; a reader that rejects offset 36 vs 60 differently is not distinguished. Derived, low impact.
- Free images: no real example exists (F7); the generator builds the layout from Windom/EmuTOS reading; unconfirmed on real files.

Result: spec conformance of the cases is adequate, expected values are independent, cases can fail. PASS.
