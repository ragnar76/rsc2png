# T-0031 test evidence (tester, build order)

State tested: HEAD 723db92 plus working tree: new tests/test_cparse.py, scripts/check.sh (3 stages added).
An implementer works on src/main.c, png_out.*, cicon_export.c (T-0032) in the tree at the same time;
src/cicon.c is unchanged (git status). Product binary rebuilt by scripts/check.sh before the runs.

## 1. Test derived from the T-0010 driver
tests/test_cparse.py: 119 cases = the 111 cases of .incipit/evidence/T-0010-driver.py (reproduced one to one, same
names; the driver still passes 111/111 against the current binary) + 8 new: 4x L2 short file (count 0xFFFFFFFF),
count-larger-than-data-3-of-1, count-above-256-skipped-with-message, last-entry-one-byte-short,
last-entry-whole-file-valid. Expected counts, planes and data/mask/selected extents come from tests/rscgen_cicon.py
(entry_off, mono_len, Entry.valid), never from product output. Every call: subprocess timeout 10 s; a timeout gives
rc None and FAILS (san_bad). PASS.

## 2. Plain and sanitizer
`python3 -I tests/test_cparse.py` -> 119 cases, 0 failed. `... --san` (build/rsc2png-san, -fsanitize=address,undefined,
same binary test_cicon.py --san uses) -> 119 cases, 0 failed. A signal, rc>127, "Sanitizer" or "runtime error" on
stderr FAILS a case. The mutant/scratch builds in the selftest use -fsanitize=address,undefined -fno-sanitize-recover=all.
PASS.

## 3. L2 regression and count cases (P-0013 applied, SPEC section 5)
- L2-count-ffffffff-short-file-{0,24,50,70}: count 0xFFFFFFFF, file ends N bytes behind the record head: message,
  exit 1..127, no timeout, no sanitizer: PASS.
- count-{ffffffff,7fffffff,10000,2,1000}, count-larger-than-data-3-of-1: message "object 1", exit 1: PASS.
- count-above-256-skipped-with-message and cap-257/-300: exit 1, "object 1 ... too large ... skipped", nothing listed;
  cap-255/-256 exact listing exit 0: PASS (P-0013 applied, so asserted, not PENDING).
- cycle-self/two with consistent count: only safe + entries equal the generator's; other counts: message, exit 1: PASS.
next_res is not asserted otherwise. PASS.

## 4. check.sh stages
Added: `stage cparse "$b" python3 -I tests/test_cparse.py`, `stage cparsesan "$b" ... --san`,
`stage cparsemut 1 python3 -I tests/test_cparse.py --selftest` (mutants + stubs, 72 s). Full `scripts/check.sh`:
23 passed, 0 skipped, 0 failed (all earlier stages unchanged and PASS; cparse, cparsesan, cparsemut PASS; ran with
the stage third named cparseself, renamed to cparsemut afterwards: sh -n ok, same command). Test uses only tests/ and
src/: no rsrc/ and no pal/ (grep), the generator files it imports are tracked (git ls-files). PASS.

## 5. Mutants (scratch copy of src/ in a temp dir, never in the tree)
Each built with gcc -fsanitize=address,undefined -fno-sanitize-recover=all; unmutated scratch build passes 119/119.
| mutant | failing cases | first |
| extent-off-by-one (data_off +1) | 64 of 119 | valid-1p-distinct |
| mask-extent-off-by-one | 64 | valid-1p-distinct |
| bounds-check-removed (entry_scan range check) | 2 | truncation-in-record-nonzero-with-message |
| bounds-check-weakened | 2 | truncation-in-record-nonzero-with-message |
| record-end-no-progress (pos += 0) | 5 | chain-mixed |
| record-end-no-count-bound (k < 0xFFFFFFFF) | 1 | chain-mixed |
| planes-above-8-valid (valid = planes>=1) | 21 | defect-alone-9 |
| entry-cap-removed (256 -> 0x7FFFFFFF) | 4 | cap-257 |
| sel-mask-fallback-removed | 20 | valid-1p-samemask |
All 9 caught (criterion 5 needs 4). Weak spots stated: the two bounds mutants and the count-bound mutant are caught by
one or two cases only (the listing never reads beyond the file, so only message/exit/listing differ).
After the selftest: git status shows only the intended files (tests/test_cparse.py, scripts/check.sh) plus the
implementer's T-0032 files and decisions.json; src/cicon.c unmodified. PASS.

## 6. Stubs
Selftest runs the whole suite against stub shell binaries: `exit 0` without output fails 118 of 119 (the one
vacuous pass is truncation-all-no-crash, which only asserts "no crash"); SIGSEGV stub fails 119/119; stub printing
AddressSanitizer text fails 118; stub that sleeps (timeout 1 s) fails 118. PASS.

## 7. Scope against other stages
- test_cicon.py (T-0009): export outputs (PNG pixels); this test only the --list-objects parse listing.
- T-0028: command-line option tests; this test uses only the hidden --list-objects.
- T-0030: palette tables; this test has no pixels and no palette.
- T-0015/T-0016: real files and golden PNGs of rsrc/; this test is synthetic, needs no rsrc/.
Depends on the closed T-0009 (generator) and T-0010 (--list-objects) only. PASS.

## Verdict
All 7 criteria PASS. Audit required (ticket audit_required): ticket stays accepted for the auditor.
