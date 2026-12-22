# T-0008 test evidence (tester, order build)

Tested state: HEAD e8859cb plus working-tree changes of this ticket (scripts/check.sh, scripts/lint.sh,
tests/cross_compile.sh (new), tests/test_reader.py, tests/test_icon_more.py, docs/test-plan.md).
`git status` shows no change to SPEC.md or src/.
All mutants were made in scratch copies of the tree under the session scratchpad (no rsrc/, no .git), run
with the copy's own scripts/check.sh, and removed afterwards. The repository tree was never mutated.

## What changed

- check.sh: a SKIPPED stage (exit 77 or 3) is printed as such and no longer fails (before: it set the exit
  status). Only 77 and 3 mean SKIPPED: a missing test script (python exit 2) is now a FAIL, not a silent skip.
  A build that did not pass fails whatever its exit code was. Final line `summary: N passed, M skipped, K failed`.
  New stage `cross`.
- lint.sh: "nothing to lint" now exits 77 (was 2, which collided with python exit 2).
- tests/cross_compile.sh (new, called by stage cross): `m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror
  -I/usr/m68k-atari-mint/include -c -o /dev/null` on every src/*.c. Exit 3 (SKIPPED) with a message naming the
  missing compiler or header directory. The first version used -fsyntax-only; the warning mutant showed it does
  not report unused-variable, so it was changed to -c.
- test_reader.py and test_icon_more.py: missing rsrc/ was a FAIL (reader) or a silent PASS (iconmore). Now both
  exit 77 with a last line "rsrc/ missing: other checks passed, ... not run" if nothing else failed (SKIPPED
  is reported, never PASS).
- docs/test-plan.md: stage table (all stages incl. pngout, reader, icon, iconmore, cross with T-0003, T-0004,
  T-0006), exit-code convention, timeout values.
- tests/test_icon_more.py was already in git (commit 497ce1d, T-0006); only the exit-code edit is new.

## AC-1 stages, exit status, SKIPPED does not fail: PASS

Real tree with rsrc/ (`scripts/check.sh`):
```
build PASS / lint PASS / selftest PASS / be-env PASS / cross PASS / pngout PASS / test PASS / reader PASS
icon PASS / iconmore PASS / freeimage PASS / broken PASS / brokensan PASS / brokenself PASS
realfiles FAIL (PASS  rsrc/thing/thingbw5.rsc: expected 100 png, got 100 (exit 0)) -> .../realfiles.out
summary: 14 passed, 0 skipped, 1 failed        exit=1
```
realfiles fails for known product reasons (colour icons T-0011, thgtxt* T-0015); it is not hidden or skipped.
That the script exits 1 because of it is the specified behaviour. All other stages pass.

Scratch copy without rsrc/ (unmutated baseline): `reader SKIPPED (rsrc/ missing: ...)`,
`iconmore SKIPPED (...)`, `realfiles SKIPPED (rsrc/ missing or empty)`, `summary: 12 passed, 3 skipped, 0 failed`,
exit=0.
Lint tool missing (scratch lint.sh looking for `cppcheck_absent`): `lint SKIPPED (cppcheck_absent is missing)`,
`summary: 11 passed, 4 skipped, 0 failed`, exit=0.
Cross tool missing: `CROSS_CC=m68k-nonexistent-gcc tests/cross_compile.sh` -> "cross compiler
m68k-nonexistent-gcc is not installed", rc 3 (SKIPPED); `CROSS_INC=/nonexistent` -> "cross headers directory
/nonexistent is missing (libpng for m68k-atari-mint)", rc 3.

## AC-2 sanitizer and hang mutants: PASS

Out-of-bounds read (main.c: `volatile char q = zz[argc + 8]` on a 4-byte stack array):
```
broken PASS (release binary does not notice)   brokenself PASS
test FAIL (12 failed)  reader FAIL (26 failed)  icon FAIL (18 failed)  iconmore FAIL (72 failed)
freeimage FAIL (38 failed)  brokensan FAIL (450 failed)
summary: 8 passed, 1 skipped, 6 failed         exit=1
```
All 12 failures in test.out are `rsc2png-san` cases (0 on the release binary): the sanitizer stage found it.

Hang (main.c: endless loop when argv[1] is `--version`):
```
test FAIL (2 failed): FAIL AC-8 rsc2png: --version exits 0 with output
                      FAIL AC-8 rsc2png-san: --version exits 0 with output
summary: 11 passed, 3 skipped, 1 failed        exit=1, 88 s total (69 s baseline: 2 x 10 s timeout)
```
The run ends after the timeout; check.sh does not hang. (A first mutant that hung on every invocation with
arguments was stopped by the session before it finished; it had already shown `test FAIL (36 failed)`.)

## AC-3 lint: PASS

Scratch main.c with `int zz_defect(void) { int *p = 0; *p = 1; return 0; }`: build PASS, `lint FAIL (1 error
generated.)`; lint.out shows cppcheck `nullPointer` and clang `core.NullDereference`; exit=1. Current tree: lint PASS.

## AC-4 timeouts: PASS

Every product call is `subprocess.run(..., timeout=N)` (grep: run_tests 10, test_reader 10, test_broken 10,
test_objects 10, test_icon 20, test_icon_more 30, test_freeimage 60, check_real 60); on expiry the case fails.
Proven by the hang mutant above (the case fails after 10 s). Values documented in docs/test-plan.md.
Default 10 s; the longer values are deliberate and listed there.

## AC-5 no change to SPEC.md or src/: PASS

`git status --short` lists only scripts/check.sh, scripts/lint.sh, tests/*, docs/test-plan.md, plus
.incipit/decisions.json and an untracked pal/ (both not mine). Nothing under src/ or SPEC.md.

## AC-6 reader and pngout stages, listed in test-plan, fail when their program fails: PASS

Both pass on the real tree (above). Fail when made to fail: reader FAIL in the OOB mutant (26 failed); pngout FAIL
in a mutant `png_set_IHDR(..., 16, PNG_COLOR_TYPE_RGBA` in png_out.c (`pngout FAIL (17 failed)`; also test, icon,
iconmore, freeimage, brokensan FAIL; exit=1). docs/test-plan.md lists pngout (T-0003) and reader (T-0004).

## AC-7 icon, iconmore, reader wired, test_icon_more.py committed: PASS

Stage lines exist and pass on the real tree. icon FAIL and iconmore FAIL in the OOB mutant (18 and 72 failed) and
in the png_out mutant. tests/test_icon_more.py is in git since commit 497ce1d. test-plan lists icon and iconmore
with T-0006.

## AC-8 cross stage: PASS

Current tree: `cross PASS` ("cross: 7 files compile with m68k-atari-mint-gcc").
Pre-T-0021 state re-introduced in a scratch copy (png_out.c `#define _XOPEN_SOURCE 700` ->
`_POSIX_C_SOURCE 200809L`): native gcc -Wpedantic -Werror still compiles it and build PASS, but
`cross FAIL (cross: src/png_out.c does not compile)`, cause `implicit declaration of function 'lstat'`;
full check.sh: `summary: 11 passed, 3 skipped, 1 failed`, exit=1 (only cross failed).
Deliberate warning (`static int zz_unused;` in main.c): cross FAIL, `'zz_unused' defined but not used`
(build also fails there; cross run directly: rc=1). SKIPPED path shown under AC-1. Same summary format as the
other stages.

## Notes for the implementer

- src/png_out.c comment at line 89 ("mintlib has none") is imprecise: mintlib defines O_NOFOLLOW only under
  __USE_GNU. Implementer matter, not touched.

## Result: PASS for all eight criteria. Audit pending (audit_required).
