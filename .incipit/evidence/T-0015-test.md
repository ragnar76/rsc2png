# T-0015 test evidence (tester, build order)

Tested state: HEAD 558ee7a plus working tree changes of this ticket (tests/check_real.py rewritten, scripts/check.sh: stages realmut and realself added, docs/test-plan.md rows). Committed with this evidence. rsrc/ present locally (34 .rsc files); contents are not reproduced here, only counts.

Full `scripts/check.sh`: 20 passed, 0 skipped, 0 failed (realfiles, realmut, realself PASS). Wall time 2 min 58 s for the whole script; the three new stages take about 2 s (realfiles), 38 s (realmut), 28 s (realself).

## Design
- `realfiles` (python3 -I tests/check_real.py): every file runs under build/rsc2png AND build/rsc2png-san (UBSAN halt_on_error, ASAN detect_leaks), timeout 10 s each. Judge: no timeout, no signal / exit >= 128, no "Sanitizer"/"runtime error"/"==ERROR" on stderr, a message on stderr whenever the exit is non-zero, every output file has the PNG signature; then count == `count_objects.count_png()['total']`; count 0 means non-zero exit + message + no output file. plain and san counts must agree. A CountError of the oracle on an unmutated file is a FAIL.
- Names: files are counted in the output folder (all of them, any name); nothing is looked up by file name (criterion 6).
- `realmut` (--mutate): 12 real files (b&w and STMID mono icons, colortos/big/small colour icons, thgfnd and thgicn G_IMAGE, thing, thing0 and thingbw0 chains, two thgtxt) under the sanitizer binary. Per file 12 fixed truncations (0, 1, 2, 17, 35, 36, 37, 100, n/4, n/2, 3n/4, n-1), N random truncations and N byte-flip mutants (1, 2, 4 or 8 flipped bits/bytes; a third of them in the 36-byte header). RNG seeded per file with "seed:relative path". Rule: exit 0, or exit 1..127 with message; never signal, timeout, sanitizer text. The oracle on a mutated file may raise CountError: then no count expectation. Where the oracle counts and the product exits 0, agreement is only logged.
- Why separate stages: realfiles stays a quick deterministic table (2 s); realmut has a tunable cost; realself proves the checks. Missing rsrc/ or binary: exit 77, which check.sh prints as SKIPPED (realself runs its judge part without rsrc/).
- Raise the mutation count: `python3 -I tests/check_real.py --mutate --seed S --flips N --truncs M`.

## Criterion 1, 2, 3, 6: counts (AC-1) and sanitizer runs, re-measured
Command: `python3 -I tests/check_real.py` -> "34 files, 0 failed", about 2 s. Columns: oracle = count_png total; plain = files written by build/rsc2png; san = by build/rsc2png-san. Result PASS for all 34 (no sanitizer report, no timeout, exit 0 except thgtxt = exit 1 with message and no PNG).

PASS  icons/STMID/ICONS.RSC            56     56     56  ok
PASS  icons/b&w/icons.rsc              99     99     99  ok
PASS  icons/big/icons.rsc             780    780    780  ok
PASS  icons/colortos/icons.rsc        118    118    118  ok
PASS  icons/small/icons.rsc           778    778    778  ok
PASS  thgfnd/thgfnd.rsc                 5      5      5  ok
PASS  thgfnd/thgfnd0.rsc                5      5      5  ok
PASS  thgfnd/thgfnd1.rsc                5      5      5  ok
PASS  thgfnd/thgfnd14.rsc               5      5      5  ok
PASS  thgfnd/thgfnd2.rsc                5      5      5  ok
PASS  thgfnd/thgfnd5.rsc                5      5      5  ok
PASS  thgicn/thgicn.rsc                 6      6      6  ok
PASS  thgicn/thgicn0.rsc                6      6      6  ok
PASS  thgicn/thgicn1.rsc                6      6      6  ok
PASS  thgicn/thgicn14.rsc               6      6      6  ok
PASS  thgicn/thgicn2.rsc                6      6      6  ok
PASS  thgicn/thgicn5.rsc                6      6      6  ok
PASS  thgtxt/thgtxt.rsc                 0      0      0  ok
PASS  thgtxt/thgtxt0.rsc                0      0      0  ok
PASS  thgtxt/thgtxt1.rsc                0      0      0  ok
PASS  thgtxt/thgtxt14.rsc               0      0      0  ok
PASS  thgtxt/thgtxt2.rsc                0      0      0  ok
PASS  thgtxt/thgtxt5.rsc                0      0      0  ok
PASS  thing/thing.rsc                 100    100    100  ok
PASS  thing/thing0.rsc                104    104    104  ok
PASS  thing/thing1.rsc                104    104    104  ok
PASS  thing/thing14.rsc               104    104    104  ok
PASS  thing/thing2.rsc                104    104    104  ok
PASS  thing/thing5.rsc                104    104    104  ok
PASS  thing/thingbw0.rsc              100    100    100  ok
PASS  thing/thingbw1.rsc              100    100    100  ok
PASS  thing/thingbw14.rsc             100    100    100  ok
PASS  thing/thingbw2.rsc              100    100    100  ok
PASS  thing/thingbw5.rsc              100    100    100  ok

Sum of oracle totals 3017 (`count_objects.py --table`: "files 34, errors 0, sum of totals 3017, largest rsrc/icons/big/icons.rsc = 780"); sum of product counts = 3017 both binaries (every row equal).
Colour icon files (breakdown from count_objects.py --table: chain entries + selected images): icons/colortos 72+14, icons/big 776+4, icons/small 774+4, thing0/1/2/5/14 8+0. Count of CICON entries with more than 8 planes: reported by the oracle as "unexportable", 0 in every real file (column unexp is 0 in all 34 rows).

## Criterion 8: PNG_LIMIT
PNG_LIMIT = 10000 (src/png_out.h:30). Largest count: rsrc/icons/big/icons.rsc with 780 PNGs (oracle and product, plain and san); next icons/small 778, colortos 118. All below 10000: YES. No blocker.

## Criterion 4: AC-6 mutation runs
Default run (the one in check.sh): `python3 -I tests/check_real.py --mutate`
  seed 20261222, 40 flips + 12 fixed + 12 random truncations per file, 12 files, timeout 10 s
  runs 768: exit 0 306, non-zero with message 462, failures 0; oracle: 209 CountError, 306 agree, 0 differ
  runtime 37.7 s -> PASS
Larger run, once: `--mutate --seed 7 --flips 150 --truncs 40`
  runs 2424: exit 0 1157, non-zero with message 1267, failures 0; oracle: 495 CountError, 1157 agree, 0 differ; runtime 133.6 s -> PASS
Finding about the product: none (no signal, timeout or sanitizer report; and on every mutant where the product exits 0 and the oracle can count, the counts agree).

## Criteria 5 and 7: proofs the checks fail when they must
Command: `python3 -I tests/check_real.py --selftest` (28 s, in check.sh stage realself). Stubs are shell scripts in a scratch temp folder, not in the repository.
    judge: 16 count cases, 9 robustness cases, 0 wrong
    ok   mutant count-off-by-one caught by ['count+1', 'count-1']
    ok   mutant thgtxt-exit0     caught by ['empty-exit0', 'empty-exit0-msg']
    ok   mutant san-ignored      caught by ['sanitizer', 'crash:asan', 'crash:ubsan']
    ok   mutant signal-ok        caught by ['crash:sigsegv-msg', 'crash:exit139-msg']
    ok   mutant nomsg-ok         caught by ['empty-nomsg', 'crash:exit1-nomsg']
    stub real (control): 0 failures
    stub noop (exit 0, no output): 34 of 34 files fail, 6 of 6 thgtxt files
    stub png-for-thgtxt (PNG + exit 0 for thgtxt, real otherwise): 6 fail, all thgtxt: True
    stub segv, count stage: 34 of 34 fail
    stub hang (timeout 1 s), count stage, 4 files: 4 fail, text:   -      -  plain: timeout; san: timeout
    stub segv, mutation runs: caught (3 failures in 3 runs)
    stub hang, mutation runs: caught (3 failures in 3 runs)
    stub exit1-nomsg, mutation runs: caught (3 failures in 3 runs)
    stub san-report, mutation runs: caught (3 failures in 3 runs)
    stub real, mutation runs (control): 0 failures in 30 runs
    selftest ok

Mutants of the check logic (environment REAL_CHECK_MUTANT, applied to the judge in the selftest): count-off-by-one (accepts count +-1), thgtxt-exit0 (accepts exit 0 for a file without objects), san-ignored (sanitizer text ignored), signal-ok (signal accepted), nomsg-ok (non-zero without message accepted). Each is caught by at least one judge case (lines "ok mutant ... caught by" above). End to end: `REAL_CHECK_MUTANT=thgtxt-exit0 python3 -I tests/check_real.py --selftest` ends "selftest FAILED" (stub noop: 28 of 34 files fail, 0 of 6 thgtxt files, i.e. the stub is wrongly accepted for thgtxt) -- the mutant is detected.

## Verdict per criterion
1. PASS (builds on T-0014 oracle; SKIPPED/77 where rsrc/ or binary missing; code path checked by reading, rsrc/ present here so the skip itself was not executed)
2. PASS (34-file table, thgtxt expect non-zero exit + message + no PNG)
3. PASS (both binaries, 10 s, all 34 files)
4. PASS (seed logged, 768 and 2424 runs, 0 failures)
5. PASS (wired as realfiles/realmut/realself; noop stub fails 34 of 34)
6. PASS (counts files, no name lookup)
7. PASS (noop stub fails the thgtxt files; PNG-writing stub with exit 0 fails exactly the 6 thgtxt files)
8. PASS (largest 780 < 10000)
