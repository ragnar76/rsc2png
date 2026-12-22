# T-0036 audit (auditor)

Read: ticket, tests/check_real.py (lines 168-215 and the diff of 6e1dee6), scripts/check.sh stage() lines 13-25, tester evidence T-0036-test.md.
Not run: python3 and the build (read-only shell). Run results below are the tester's, not mine.

## Findings
1. read: mutate_stage (check_real.py:206-215): exit 0 plus a count from count_fn that differs gives st["disagree"]+=1, st["fail"]+=1 and a "FAIL  file label: oracle N png, product M" line. The INFO and "differ (info only)" wording is gone (git show 6e1dee6; summary now "failures %(fail)d (including %(disagree)d count differences)"). AC-1 met.
2. read: CountError and the generic Exception branch (lines 200-205) still only count oracle_error and continue; crash_problem runs before. Selftest case "stub drop1 with oracle CountError" injects a raising oracle and requires 0 failures, 0 disagree, oracle_error > 0. It can fail if the branch were changed. AC-2 met.
3. read: git show 6e1dee6 -- tests/check_real.py has no hunk touching MUT_SUBSET, SEED, mutations() or the defaults; mutate_stage signature gains an optional count_fn only. AC-3 code part met.
4. read: drop1 stub (removes one PNG on exit 0) is wired into selftest_stubs. It requires n>0, n==disagree and all FAIL lines of the count kind; with the old INFO behaviour n would be 0 and the case would fail, so it detects weakening. 306 FAIL lines in the wrapper run is plausible: it equals the 306 exit-0 countable cases of the default seed (derived; matches the 306 agree). AC-4 met.
5. read: main_selftest: bad (judge or stubs) gives "selftest FAILED" and 1 before any skip is considered (failure wins); skip (san missing or no rsrc files) prints SKIPPED and returns 77; "selftest ok" only on the path where selftest_stubs ran. AC-5 met.
6. read: check.sh stage() maps rc 3/77 to "SKIPPED (last line)". git log --oneline -3 -- scripts/check.sh: newest commit ec5aeb1 (T-0028), older than ccff5a5; no change since the T-0028 close. AC-6 mapping met; the three scratch-copy proofs are the tester's evidence (not rerun by me).
7. read: git show --stat 6e1dee6 lists only .incipit/decisions.json, evidence, ticket file and tests/check_real.py. Nothing in src/ or SPEC.md (git log ccff5a5..HEAD -- scripts/check.sh src SPEC.md is empty). Scope kept.
8. read: evidence shows seed 20261222: 768 runs, 306 agree, 0 count differences; seed 7: 312 agree, 0 differences; mutant run rc 1 with 306 FAIL lines, unmodified product rc 0. Discrepancy 1157 vs 312: the ticket number came from the larger T-0015 run; the evidence states it openly and the criterion's point (0 differences, stage stays green) is shown at the default size. Acceptable, derived explanation not independently verified by me.
9. read: docstring/exit-code text updated (diff lines 15-26). Criterion 8 overlap comment is in the ticket history.

## Notes (not findings)
- The drop1 selftest case sees only 1 failure in 30 runs (small seed/flip count); it is enough to prove detection but weakly sized.
- decisions.json was changed in the tester commit (log entry); not a code scope issue.

Verdict: PASS.
