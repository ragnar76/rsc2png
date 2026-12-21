# T-0007 audit (auditor)

Spec: SPEC.md section 5 (Mono pixels, Mono pixel size, Error classes and exit code), AC-6. Read: src/image.c,
src/main.c export_all/run_export, git diff of tests/test_broken.py in c85b462, the tester evidence T-0007-test.md.
I built and ran nothing.

## Code tested = code audited (read)
- `git log d06cc47..HEAD -- src tests scripts ref`: only c85b462 (tests/ only, no src/, scripts/, ref/).
- `git log --stat d06cc47^..HEAD`: d06cc47 touches src/icon.c, image.c, image.h, main.c (+3), outname.c, png_out.h
  (plus decisions/ticket). 8a15681 touches only .incipit files (no source change). So the tested src is d06cc47's.
- c85b462 changed only T-0007-test.md, rscgen_broken.py, test_broken.py, test_icon_more.py. No other ticket's evidence file
  overwritten (read, stat list). No code taken from ref/ (read: image.c has no ref content; no ref/ path in the diffs).

## Spec conformance of src/image.c (read)
- Size bi_wb*8 x bi_hl, ob_*/bi_x/bi_y/bi_color ignored (image.c 38-45); data 1 -> black, 0 -> white, alpha 255, MSB first (59-65).
- BITBLK 14 bytes checked before reading (34); 0 dims rejected (40); cap 2048 compared before malloc (42, 84); data extent
  via rsc_range_ok with unsigned long (46). Object-level defect: message, return -1, no PNG; export_all (main.c 221-230)
  continues with other objects and returns 1. Matches P-0006 object-level rule. Scope limited to G_IMAGE.

## Tester's weakening of test_broken.py (read, diff c85b462)
- Object cases: exit must be 1..127, stderr non-empty, no timeout/signal/sanitizer text, and the exact file
  case_<i>_<type>.png of the defective object must be absent; other PNGs allowed. This is what SPEC 'Error classes'
  ("the other valid objects ... still exported") and AC-6 verification column ("PNGs of the valid objects allowed") say, and
  A9 (b)(c). Covered by P-0006. File-level cases keep "no PNG anywhere". Not a weakening beyond the spec.
- Can still fail: mutants in test_broken.py (OBJ_MUTANTS writes-defective-png, valid-only-exit0, silent-skip;
  PARTIAL_OK pair that must PASS only where its skipped object is the defective one; partial export on file-level cases
  must FAIL) with "check(...)" assertions on the judge results. Real, non-trivial (A9 f satisfied). Observation (derived):
  object cases in test_broken do not require the valid object to be present; that is covered by test_icon_more.py (exact
  pixel and file counts, own mutation proof, per tester evidence), which I did not re-run.
- Note (read): "safe" cases now allow PNGs with any exit. Harmless: safe cases name no defective object.

## Criterion 4
Tester judged check.sh not exit 0 as a whole because of T-0011 (colour icons, real files), T-0013 (free images, 4 run_tests
failures), T-0015 (thgtxt exit expectation in check_real.py). I read nothing contradicting this in the diffs (no src change
touches those). Literally the criterion "check.sh runs clean" is not met; I accept it for T-0007 as the failing checks cover
the out-of-scope items named in the ticket scope (free images, colour icons). Lead must not treat check.sh as green. derived.

## G_CICON-only file writes 0 PNG and exits 0 (derived from tester evidence and main.c)
SPEC: exit 0 only if no defect and at least one PNG. That is a spec violation of the product as a whole, but the skip of
type 33 ("not exported yet") predates T-0007 (d06cc47 changed main.c by 3 lines for G_IMAGE only) and is a provisional
placeholder for colour icons. Finding for T-0011 (and T-0015 for exit-code consolidation), not for T-0007. Note only.

## Criterion 8 record
Present in the test evidence: all 9 bitblk cases listed with class and SPEC passage. Cases are object-level, defective object
(2, image). Spec gap odd bi_wb: SPEC says "bi_wb is the even row width in bytes" without saying what happens for odd values;
bitblk-wb-odd-3 is marked safe (accept or reject, no crash). The tester did not decide it: correct. For the owner: decide
whether odd bi_wb is a defect or accepted (the product currently accepts it, read: image.c has no parity check). Not a FAIL.

## Findings
No read finding that breaks the spec or the evidence. Notes: (1) check.sh not green (other tickets); (2) G_CICON-only file
exit 0 (T-0011); (3) odd bi_wb spec gap (owner); (4) name-based checks are host-Linux only.

Verdict: PASS
