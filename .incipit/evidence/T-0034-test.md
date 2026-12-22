# T-0034 test evidence (tester, build order)

State tested: HEAD c020b0d plus the uncommitted tester files of this ticket (tests/test_chain.py new,
scripts/check.sh, tests/count_objects.py, tests/test_cicon.py, tests/cicon_model.py, docs/test-plan.md).
`git status --short src` is empty before and after every run: the tree of src/ is unchanged.
Other uncommitted files in the tree (.incipit/tasks/T-0035.json, docs/colour-icon-export.md) are not mine.

## What was built
- `tests/test_chain.py` (new): 35 file cases (13 F1, 22 F3) + 4 L1 cases on scratch -DPNG_LIMIT builds
  + 3 byte-compare "twin" pairs = 42 checks. Modes: default (release binary), `--san` (sanitizer binary,
  38 checks, no L1), `--selftest`, `--mutants`. Generator files only (rscgen_cicon, rscgen_objs,
  rscgen_broken patch helper); expectations (PNG set and pixels, message lines, exit code) come from the
  generator layout (`oracle()`), literal message lists are in each case and cross-checked in the selftest.
- `scripts/check.sh`: four new stages `chain`, `chainsan`, `chainself`, `chainmut` (no stage weakened).
- A1: `count_png` in `tests/count_objects.py` now skips a repeated plane count and its _sel image
  (still reported in `dup_depth`); selftest case "duplicate depth reported, not subtracted" (total 4)
  became "duplicate depth subtracted, reported" (total 3); five more selftest cases (dup with _sel,
  three equal, [9,4,4], [17,1], same count in two objects), cyclic case now total 1. 30 cases, 0 failed.
- Criterion 3: `tests/test_cicon.py` over8-<N>-alone and over8-<N>-in-chain now require stderr to be
  exactly the one line `rsc2png: colour icon object <idx>: entry <n> has <planes> planes (1 to 8 are
  supported), entry skipped` (idx 1/entry 1, resp. idx 2/entry 2). `tests/cicon_model.py` (the model
  product of the selftest) prints the same fixed text. over8-*-size-outside keep the loose hint (their
  message is a different one: "entry size lies outside the file, object skipped"; not in this criterion).
- `docs/test-plan.md`: one row for the four stages.

## Criterion 1 (F1): PASS
`python3 -I tests/test_chain.py`: cases f1-count0-alone (exit 1, exactly the line
`rsc2png: '<file>': no PNG written, nothing exportable`, 0 PNG), f1-count0-twice, f1-count0-with-mono and
f1-mono-then-count0 (exit 0, the icon PNG pixel-exact, empty stderr), only-defective objects:
f1-9planes-alone, f1-9planes-sel-alone, f1-count0-and-9planes, f1-defective-icon, f1-defective-image (exit 1,
exactly the one defect line, NO nothing-exportable line), f1-9planes-with-mono (exit 1, 1 PNG, one line),
object-less/no-objects/empty file (exit 1, the old message once). Result: 42 pass, 0 fail (release),
38 pass, 0 fail (sanitizer).

## Criterion 2 (F3): PASS
Cases f3-*: [4,4], [4,8,4,8] (messages for entries 3 and 4), [4,4,4], [8,8,8], [4,4] nosel, [1..8,1..8]
(messages for entries 9..16 with the plane counts 1..8), [4 nosel, 4 sel] (no _sel PNG at all), [4 sel, 4
nosel], samemask, [9,4], [9,4,4], [0,4,4], [4,9,4], [9,4,9,4], [17,1], [33,1,1], [16,8,8], two objects [4],[4]
(exit 0, no message), [4,4],[4,4],[4] (messages for objects 1 and 2 only), mono+[4,4]+mono, mono+[1,1].
Per case: exit code, stderr lines exactly and in order, PNG name set exactly, PNG count literal, each PNG
pixel-exact (pngcmp.diff) against the generator grid of the FIRST entry of that plane count. A repeated
entry has other grids than the first (selftest proves per plane count 1..8 that normal and _sel differ), so
an overwrite is detected. Twins (byte compare): [4,4] vs [4] , [4,8,4,8] vs [4,8], [9,4,4] vs [9,4]: the
PNG files are byte-identical (the chain height follows the deepest entry: 4 resp. 16 rows in both files of
a pair). Cross-check with count_png (A1): for every generator case count_png total equals the literal PNG
count (selftest, 0 differences).

## Criterion 3: PASS
test_cicon.py 150 pass, 0 fail (99 cases) on the current product; `test_cicon.py --selftest` passes
(model product updated, stubs and model mutants still caught).

## Criterion 4 (L1): PASS
Scratch builds of src/*.c with -DPNG_LIMIT=1 and 2 in a temp directory (compiled from the tree, nothing
written into it): l1-stop-rsc-limit1 (stop.rsc = [chain 4 planes sel, 9-plane object, mono icon]: exit 1,
exactly 1 stderr line (the limit message, first skipped cic_1_cicon_4bit_sel.png), 1 PNG; the later defect
line is absent), l1-50-objects-limit2 (50 colour icon objects), l1-8-depths-limit2 (one chain with 8 depths
with _sel), l1-50-mono-limit2: each exactly one message line and exactly 2 PNGs. A chain of 50 valid entries
is impossible (max 8 distinct plane counts); 50 objects is used as the brief says.

## Criterion 5 (mutants in scratch copies): PASS
`python3 -I tests/test_chain.py --mutants` (src copied to a temp dir, patch must match exactly once, built
with gcc -std=c99, tree untouched; `git status --short src` empty afterwards):
- 0 control (unmutated copy): 42 pass, 0 fail
- 1 duplicate check removed: caught by 21 checks (first f3-4-4-sel)
- 2 invalid entry reserves its (masked) plane count: caught by 2 checks, f3-17-1 and f3-33-1-1 only (as
  predicted: [9,4,4]-style cases cannot catch it)
- 3 set kept across objects: caught by 3 (f3-two-objects-4-4 first)
- 4 F1 count test replaced by the item count (`r.nitems == 0`): caught by 2 (f1-count0-alone, f1-count0-twice)
- 5 (extra) F1 also after a defect message (`rc == 0 &&` dropped): caught by 5
- 6 (extra) repeat does not set the exit code: caught by 12
- 7 (extra) repeated entry still exported (overwrites the first): caught by 21
- 8 (extra) object loop does not stop after the refusal (`&& !png_out_refused()` removed): caught by 1
  (l1-stop-rsc-limit1)
- 9 (extra) F1 line removed: caught by 2
Interpretation of mutant 4: "F1 count test" taken as the test `png_out_written() == 0` of the no-PNG message.

## Criterion 6: PASS
- Independent of rsrc/ and pal/: the script reads neither (grep: no path to them); runs in 0.5 s.
- Timeout 10 s per product call (`subprocess.run(..., timeout=10)`); `--selftest` shows a hanging stub failed
  by the timeout.
- Stubs (`--selftest`, run against all 42 checks each): exit 0 without output: 42 of 42 fail; SIGSEGV: 42/42;
  silent exit 1: 42/42; message + exit 1: 42/42; exit 139: 42/42; sanitizer text: 42/42; hang: timeout. A
  stub "writes an empty PNG then exit 1" first passed 3 twin checks (two identical empty files): found by
  the selftest and fixed (twins now require readable PNGs with the expected names); now 42/42.
- Difference to other tickets, one line each: T-0024 tests the output limit itself (when and what is
  refused); here only that after a refusal exactly one message is printed and the loop stops (L1).
  T-0031 tests the CICON parser faults; here only entry-level repeats, F1 and L1 messages on valid
  structures. T-0015 (check_real) runs real files and mutated real files for robustness; here only generator
  files with exact expectations. No duplicate scope: fault, limit and real-file cases are not repeated.

## Full run
`scripts/check.sh` (after all changes): build PASS, lint PASS, selftest PASS, be-env PASS, cross PASS,
pngout PASS, test PASS, reader PASS, icon PASS, iconmore PASS, freeimage PASS, broken PASS, brokensan PASS,
brokenself PASS, cicon PASS, ciconsan PASS, ciconself PASS, chain PASS, chainsan PASS, chainself PASS,
chainmut PASS, cparse PASS, cparsesan PASS, cparsemut PASS, realfiles PASS, realmut PASS, realself PASS.
summary: 27 passed, 0 skipped, 0 failed (about 4 min).
`python3 -I tests/count_objects.py --selftest`: 30 cases, 0 failed.

## Follow-ups from the T-0015 audit (not in the criteria, NOT done)
(a) realmut: a PNG count that differs from the count_png oracle on a countable mutated file with exit 0
    should become a failure (CountError on a mutated file = no expectation, per A1). (b) realself: if rsrc/ or
    the sanitizer binary is missing, the stub-proof part should report SKIPPED (exit 77) instead of PASS.
    Both touch only tests/check_real.py and are small, but they change that stage's verdict rules, so they
    are recommended as a separate ticket. Note: count_png now subtracts repeated plane counts (A1), which
    matches the product, so realfiles stays green (shown above).

## Audit pending
The ticket needs an auditor PASS; verdict recorded, not closed.
