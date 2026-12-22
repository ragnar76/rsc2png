# T-0017 evidence (tester, order build)

State tested: HEAD 56b1646 plus the uncommitted tester files listed below (committed afterwards with task_commit).
Files: tests/be/{starter.c, argsprobe.c, fcopy.c, atari_run.sh, pngset_cmp.py, test_pngset_cmp.py, run_selftest.sh},
scripts/check.sh (stages be-cmp, be-run), docs/test-plan.md (two rows). No src/ or SPEC.md change.

## What is available on this machine
- /usr/bin/hatari (2.6.1), /usr/bin/m68k-atari-mint-gcc
- RSC2PNG_TOS not set; run_hatari.sh falls back to ~/Schreibtisch/emutos-512k-1.4/etos512de.img (exists). A real emulator was used for every emulator case below. Nothing is faked.

## Design
- starter.c (AUTO program on the Atari): reads C:\RUN.TXT (program, directory to create or "-", argument string), Dcreate, then Pexec(0, prog, cmd, NULL) with a Pascal command line (length byte + text, refuses > 126 chars), writes C:\RESULT.TXT: `mkdir ok|exists|error N|none` and `exit N` | `pexec error N` | `cmdline too long`.
- atari_run.sh HOSTDIR PROG MKDIR ARGS: builds starter, writes the job, runs Hatari (run_hatari.sh), reads RESULT.TXT back on Linux. Exit 0 only for `exit 0`; 1 otherwise (incl. no result file); 77 if prerequisites missing.
- pngset_cmp.py LINUX_DIR ATARI_DIR [--pixels]: names ignored; sorted multiset of sha256 (bytes, or decoded RGBA with transparent pixels normalised); count check; 8.3 collision prediction on the Linux names.

## Criteria

1. Builds on run_hatari.sh and endian_probe.c; builds with m68k-atari-mint-gcc: PASS.
   atari_run.sh calls run_hatari.sh; run_selftest.sh builds starter.c, argsprobe.c, fcopy.c with `m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror` without warnings. The older be-env stage (endian_probe) still passes in scripts/check.sh.

2. Pexec with Pascal command line, probe echoes arguments into a result file read on Linux: PASS.
   `tests/be/run_selftest.sh` (real Hatari run), args `exit=0 in.rsc -o OUT second`:
   `ok args reach the program (rc 0, mkdir none exit 0)` and
   `ok args file as expected: argc 6|[exit=0]|[in.rsc]|[-o]|[OUT]|[second]|` (ARGS.TXT written on the Atari, read on Linux; argc counts argv[0]).
   Also: `ok too long command line refused (rc 1, cmdline too long)` for 130 characters.
   Note: mintlib splits at blanks only, no quote handling; irrelevant for rsc2png arguments without blanks.

3. Comparison by content, names truncated do not matter, differing pixel fails: PASS.
   - `python3 -I tests/be/test_pngset_cmp.py`: 10 cases ok: equal sets with other names and other order (bytes and --pixels), differing pixel (both modes) -> rc 1 `CONTENT`, missing file / extra file -> `COUNT`, duplicate-content set, transparent pixels with different colour: bytes differ, --pixels equal.
   - Real Atari files: PNGs written on the Atari via fcopy to `output_one.png`, `output_two.png`; Linux set of the same content under other names: `EQUAL: 2 files`; Linux set with one different picture (different colour): `CONTENT: Linux file output_two.png has no equal on Atari ... DIFFERENT`, rc 1.
   - Observed: Hatari keeps the long host name when it is unique (host listing `output_one.png output_two.png`), so names cannot be relied on in either direction; content matching is right.
   - Limit: order is not compared (sorted multiset); duplicates are counted. Names are ignored by design.

4. Directory creation and 8.3 collisions detected, not merged silently: PASS.
   - `ok directory is created (mkdir ok)`, OUT exists on the host; second run `ok existing directory is reported (mkdir exists)`.
   - Real collision: fcopy writes IN1.PNG to `C:\OUT\image_0001.png` and `C:\OUT\image_0002.png`. Host view afterwards: only `image_0001.png` (GEMDOS merged both to IMAGE_00.PNG). pngset_cmp.py output: `COLLISION: image_0001.png, image_0002.png all become IMAGE_00.PNG on GEMDOS`, `COUNT: 2 PNG files on Linux, 1 on Atari`, `CONTENT: Linux file image_0002.png has no equal on Atari`, rc 1 -> `ok collision and lost file reported`.

5. SKIPPED when Hatari, EmuTOS image or cross compiler is missing: PASS.
   - `RSC2PNG_TOS=/nonexistent tests/be/run_selftest.sh` -> "no EmuTOS image: set RSC2PNG_TOS", rc 77.
   - PATH without hatari -> "hatari is missing", rc 77; PATH without m68k-atari-mint-gcc -> "m68k-atari-mint-gcc is missing", rc 77.
   - scripts/check.sh maps rc 77 to SKIPPED (existing `stage` function). be-cmp needs only python3 and PIL and runs always.

6. Mechanism fails when program absent or exits non-zero: PASS.
   - `ok non-zero exit fails (rc 1, exit 3)` (argsprobe `exit=3`).
   - `ok absent program fails (rc 1, pexec error -33)` (C:\NOPE.PRG; -33 = file not found).
   - atari_run.sh also exits 1 with "no result file: the starter did not run" if RESULT.TXT is missing (code inspection only, not run separately).

## scripts/check.sh (whole run, tree as above)
build, lint, selftest, be-env, be-cmp, be-run, cross, ... all PASS; `summary: 33 passed, 0 skipped, 0 failed`, rc 0.
be-run takes about 5 minutes (nine Hatari boots, ~30 s each).

## Not covered (belongs to the next ticket)
The product run itself (rsc2png on the Atari, libpng cross-link, byte comparison against Linux) is out of scope for T-0017.

## Verdict
All 6 criteria shown by real runs: PASS. The ticket has audit_required: the audit is pending, the ticket stays accepted.
