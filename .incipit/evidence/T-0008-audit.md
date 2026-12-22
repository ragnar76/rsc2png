# T-0008 audit (auditor, independent of the tester)

Method: git and file reading only; nothing built or run. Commit under audit: 9ce26c6 (`git log e8859cb..HEAD`,
`git show --stat 9ce26c6`, `git show 9ce26c6 -- scripts tests docs/test-plan.md`).

## Verdict: PASS, with notes N1-N3

## Criteria

- AC-1 (stages, exit, SKIPPED does not fail): read. scripts/check.sh:20-24 maps 0 -> PASS, 3|77 -> SKIPPED, anything
  else -> FAIL with bad=1. check.sh:28 makes a non-zero build always fatal (`bad=1`), build.sh exits only 0 or 1.
  A missing test script (python exit 2) is now FAIL (was SKIPPED). Summary line (check.sh:44) and `exit $bad` use the
  same counters: nfail>0 implies bad=1. Only edge where they could disagree (build.sh exiting 3/77, which it cannot:
  build.sh:5-6 exit 1 only) is derived, not reachable.
- AC-2 (OOB and hang mutants): evidence is credible (scratch copies, per-stage output shown, sanitizer failures only on
  rsc2png-san, hang ends by the 10 s timeout). Not re-run (could not verify by running).
- AC-3 (lint fails on defect, passes on tree): scripts/lint.sh:12-17 sets rc=1 on cppcheck, gcc and clang findings; the
  mutant is plausible. Not re-run.
- AC-4 (timeouts): read. All `rsc2png` invocations use subprocess.run with timeout: check_real.py:35 (60),
  run_tests.py:70-72 (10), test_objects.py:28 (10), test_reader.py:35 (10), test_broken.py:110 (TIMEOUT),
  test_freeimage.py:73 (60), test_icon.py:33 (20), test_icon_more.py:41 (30). See N1 for the exceptions.
- AC-5 (no SPEC/src change by this ticket): read. `git show --stat 9ce26c6` lists no file in src/ or SPEC.md, and the
  Makefile is not changed (`git diff e8859cb 9ce26c6 --stat -- src SPEC.md Makefile` empty). SPEC.md differs only in
  the later separate commit 40bd836 (P-0008/P-0009), not this ticket.
- AC-6 / AC-7 (pngout, reader, icon, iconmore wired; test-plan lists them): read. check.sh:34-38 has the stages;
  docs/test-plan.md table rows for pngout T-0003, reader T-0004, icon and iconmore T-0006. All 15 stages in check.sh
  (build, lint, selftest, be-env, cross, pngout, test, reader, icon, iconmore, freeimage, broken, brokensan, brokenself,
  realfiles) appear in the test-plan table. test_icon_more.py is in git (tester states commit 497ce1d; not separately
  verified, file is tracked: only its exit-code edit is in 9ce26c6).
- AC-8 (cross stage): read. tests/cross_compile.sh:10-11 SKIPPED (exit 3) only for missing compiler or missing header
  dir with an explicit message; line 12 globs `src/*.c` (all 7 .c files in src/ are covered); line 16 uses
  `-std=c99 -Wall -Wextra -Werror -I"$INC" -c`, no -Wpedantic, no -fsyntax-only; failure sets rc=1. Mutation proofs
  (pre-T-0021 lstat re-introduction, unused variable) plausible; not re-run.

## Can a failing stage hide as SKIPPED? (every path to 77 or 3 read)

- Missing tool: lint.sh:8 (3), cross_compile.sh:10-11 (3), be/selftest.sh:5, be/run_hatari.sh:7,14 (77). Legitimate.
- Missing binary: run_tests.py:127, test_broken.py:198, test_freeimage.py:289, test_icon.py:189, test_icon_more.py:486,
  check_real.py:27-29 (77). Only reachable when the build stage passed (otherwise the stage is not run), and a passing
  build produces the binaries, so a hidden failure is not reachable; a failed build is fatal anyway (check.sh:28).
- Missing data: check_real.py:24-26, test_reader.py:158-161/185-187, test_icon_more.py:448-451/496-498 (rsrc/ empty ->
  77), taken only when nothing else FAILED (`if FAILED: return 1` comes first in both files). No empty result passes.
- test_broken.py:205-207 returns 77 for PENDING cases (see N2).
- lint.sh:6 "no sources" is 77 (SKIPPED); build.sh:5 gives 1 for the same, so an emptied src/ still fails the build.

## Notes (not failing)

- N1 (read): tests/test_png_out.py:25 `sh()` runs the compile and the png_out/outname driver with no timeout, and
  test_freeimage.py:273 (selftest child) has none either. docs/test-plan.md ("every product invocation goes through
  subprocess.run(..., timeout=N)") is therefore not literally true for the png writer driver. A hang in png_out.c would
  hang the pngout stage and check.sh. The rsc2png binary itself is fully covered, so AC-4 is judged met; recommend a timeout
  in sh() (tester follow-up).
- N2 (read): test_broken.py:97,152-159,205-207: a case where the product still answers "not implemented" or "not exported
  yet" is PENDING and the stage exits 77. Before this ticket that failed check.sh; now it prints SKIPPED and exits 0. It is
  printed with its reason ("N case(s) pending ...") and AC-1 requires this behaviour, but it is a way for a missing product
  feature to go green. At the tested state the broken stages PASS (no pending). Recommend the owner knows this, or that PENDING
  maps to a failing code once the product is complete.
- N3 (derived): the first hang mutant was stopped by the session; no leftover file exists (`git ls-files --others` shows only
  pal/, not this ticket's; `git diff --stat` shows only ticket/decisions json changes). A leftover process cannot be checked
  with the read-only shell.

## Could not verify without running

That the mutants really produce the shown stage lines; that scripts/check.sh gives the stated summary on the current tree;
that no stray process remains; the 497ce1d commit claim (not looked up).
