# T-0036 evidence (tester, build order)

State tested: HEAD ccff5a5 plus the working-tree change of tests/check_real.py (committed with this evidence).
Scratch material (wrapper, driver, copies) lives in the scratchpad /tmp/claude-1000/s/497726443441/scratchpad. The product tree was never mutated (git status: only tests/check_real.py, plus the pre-existing .incipit/decisions.json).

## AC-1 (a) count difference is a FAIL
mutate_stage: on exit 0 and a count from count_png, a different count prints
`FAIL  <file> <mutation>: oracle N png, product M`, increments st["fail"] and st["disagree"]. The INFO line and
"differ (info only)" are gone. Summary: `failures F (including D count differences); oracle: E CountError, A agree`.
Observed in the AC-4 run (306 FAIL lines, exit 1). PASS.

## AC-2 (a) CountError means no expectation
mutate_stage got an injectable oracle (count_fn, selftest only; default count_objects.count_png). Selftest case
"stub drop1 with oracle CountError": a product that drops one PNG on every exit-0 run, oracle raising CountError:
`0 failures, 30 CountError of 30 runs (no expectation)`. The CountError and generic-exception branches are unchanged. PASS.

## AC-3 (a) seeds stay green, list unchanged
- `python3 -I tests/check_real.py --mutate` (seed 20261222): rc 0, `runs 768: exit 0 306 ... failures 0 (including 0 count differences); 209 CountError, 306 agree`.
- `--mutate --seed 7`: rc 0, `runs 768: exit 0 312 ... failures 0 (including 0 count differences); 219 CountError, 312 agree`.
  (The ticket cites 0 of 306 and 0 of 1157; 306 matches the default seed, 1157 came from a larger T-0015 run. The default-size seed-7 run has 312 comparable cases. 0 differences in all.)
- `git diff -U0 tests/check_real.py | grep -n "MUT_SUBSET|SEED|def mutations"`: only match is the hunk header context of the mutate_stage signature; MUT_SUBSET, SEED, mutations() and the defaults (40 flips, 12 truncs) are untouched. PASS.

## AC-4 (a) mutant proof
Wrapper drop1.sh: runs build/rsc2png-san and on exit 0 deletes one PNG from the -o dir. Driver drive.py sets check_real.SAN to the wrapper and calls main_mutate.
- mutant: rc 1, 306 FAIL lines, e.g. `FAIL  rsrc/icons/STMID/ICONS.RSC flip@34: oracle 56 png, product 55`; summary `failures 306 (including 306 count differences)`.
- unmodified build/rsc2png-san through the same driver: rc 0, failures 0.
- Wired into --selftest: `stub drop1 (one PNG removed, exit 0), mutation runs: 1 failures in 30 runs, 1 count differences` (selftest requires n>0 and all FAIL lines of the count kind). PASS.

## AC-5 (b) selftest SKIPPED / 77
main_selftest: judge failure prints "selftest FAILED", exit 1 (wins). Else, if san is missing or rsrc/ empty, the last line is
`SKIPPED: judge part ok, stub proofs not run (<reason>)` and the exit is 77. "selftest ok" only after selftest_stubs ran. PASS.

## AC-6 (b) proof
Scratch copies (tests/ + build/; ROOT follows the script location):
1. t1: rsrc symlinked, build/rsc2png-san removed: rc 77, last line `SKIPPED: judge part ok, stub proofs not run (build/rsc2png-san missing)`.
2. t2: no rsrc/: rc 77, last line `... (rsrc/ missing)`.
3. t3 (failure wins): a judge case altered to fail, san also missing: `selftest FAILED`, rc 1.
4. normal tree: rc 0, stub proofs listed (real, noop, png-for-thgtxt, segv, hang, mutation stubs, drop1, CountError), `selftest ok`.
check.sh mapping (scripts/check.sh stage(), lines 20-23): rc 3 or 77 prints `<stage> SKIPPED (<last output line>)`. I ran the stage() text taken from check.sh on the three copies:
`realself  SKIPPED (SKIPPED: judge part ok, stub proofs not run (build/rsc2png-san missing))`, `... (rsrc/ missing))`, and for t3 `realself  FAIL (selftest FAILED)`. PASS.

## AC-7 check.sh and docs
`scripts/check.sh` in the normal tree: 31 passed, 0 skipped, 0 failed; realfiles, realmut, realself PASS. The docstring of check_real.py is updated (count differences fail, CountError means no expectation, exit 77 for selftest skip, failure wins). The cosmetic T-0034 notes were not touched (other lines). PASS.

## AC-8 overlap
T-0016, T-0017, T-0018, T-0019, T-0020, T-0023, T-0024 (open) concern reference PNGs, Atari/BE run, docs, icon output policy and limit tests; none has tests/check_real.py in its title/scope. T-0028 and T-0030 are closed and did not touch it (git log of the file: only T-0014, T-0015, T-0034). No overlap. PASS.

Audit is pending (audit_required): the ticket stays accepted after PASS.
