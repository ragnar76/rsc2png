# T-0006 test evidence (tester, verify)

State tested: HEAD 967155c, src/ unchanged since implementer commit 77dd9f1. Uncommitted at test
time: scripts/check.sh (two new stages, see below). tests/test_reader.py, tests/test_icon.py and
docs/mono-icon-export.md were already committed by other role commits (test_reader.py in a153843, docs file in 4868c90) when I looked.
Builds: build/rsc2png (gcc, -Werror) and build/rsc2png-san (ASan+UBSan) via scripts/build.sh.

## Changes by me in tests/ and scripts/
- tests/test_reader.py: RSC2PNG_LIST env replaced by the hidden option `--list-objects`
  (grep RSC2PNG_LIST tests src: no hit). Runs PASS on both binaries, including all 33 files of rsrc/ (count == oracle).
- tests/test_icon.py (new): 14 limit/EOF/wrap cases, 2048x1 at the limit, 21x3 with padding bits set,
  ignored fields (ob_width/ob_height, ib_char, xicon/yicon, ptext = 0xFFFFFFF0), and the symlink policy
  (link to a file, dangling link, link to a directory, existing regular file). 22 checks x 2 binaries, all PASS.
- scripts/check.sh: new stages `reader` and `icon` (test_reader.py was not run by check.sh before).
- Not edited: tests/rscgen_broken.py, tests/test_broken.py (T-0005 auditor).

## Criteria
1. Pixel-exact incl. alpha (AC-2, AC-4): run_tests.py "mono icon is pixel-exact incl. mask", "partly masked mono
   icon: pixel-exact incl. alpha" and test_icon.py 21x3 case: PASS on release and ASan/UBSan. PASS
   (The expected pixels come from tests/rscgen*.py, compared with tests/pngcmp.py.)
2. Extents checked before reading, w/h 0 or > limit give message and exit 1: test_icon.py width 0, height 0,
   2049, 65535, pdata/pmask beyond file, 0xFFFFFFFF, straddling EOF by 1, h=200 running past EOF, ICONBLK cut by EOF:
   all message + exit 1 + no PNG, no sanitizer report. 2048x1 (limit) exports exact. Code read: icon.c range_ok before reads. PASS
3. Object count == PNG count (AC-1): script over all 33 rsrc/*.rsc: PNG count == count_objects icon count in
   33/33 files (0 mismatches); mixed 3-object synthetic: both icons found. PASS for icons.
   Expected FAIL stages, not caused by this ticket: G_IMAGE / free image cases in run_tests.py (14 FAIL lines) and
   realfiles (G_IMAGE/colour icon files).
4. Endianness by inspection: icon.c reads only through rsc_be16/rsc_be32 and byte indexing (bit_at); no casts
   to wider types, no host-endian calls (grep). PASS (BE run itself belongs to the AC-5 ticket).
5. Warnings: gcc and clang `-std=c99 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -O2` on all src/*.c: no output;
   the Makefile builds with -Werror. lint stage PASS (cppcheck, gcc -fanalyzer, clang --analyze).
   ASan/UBSan: all T-0006 tests above run on build/rsc2png-san and PASS. scripts/check.sh: build, lint, selftest, be-env,
   pngout, reader, icon, brokenself PASS; `test` FAIL only on the 14 G_IMAGE/free-image lines, `realfiles` FAIL only
   on G_IMAGE/colour files, `broken`/`brokensan` SKIPPED (10 pending cases, T-0005 owner). The failing stages
   are the ones the brief names as expected (exports not yet built). PASS for this ticket's scope.
6. Security: icon.c read: ICONBLK range_ok(size, spec, 1, 34) before any field; width/height zero and > 2048 rejected
   before the size computation; stride in unsigned long, pdata and pmask each range_ok(size, off, stride*h, 1)
   (max 256*2048, no wrap on 32 bit); malloc w*h*4 <= 16 MiB; ib_ptext never read (test with ptext=0xFFFFFFF0 passes).
   Note: ICONBLK is checked as 34 bytes (RSC_ICONBLK_SIZE), the 36-byte variant is not required for any field read. PASS
7. Output policy: test_icon.py symlink cases PASS on both binaries: victim file unchanged ("precious"), link replaced by a
   regular, correct PNG; dangling link target not created; link to a directory leaves the directory empty; existing file
   overwritten. Code read: png_out.c open_output lstat+unlink of the link, open O_NOFOLLOW. Name derives from rsc name and index.
   RSC2PNG_LIST gone from src/ and tests/, replacement `--list-objects` is not in --help (main.c parse_flag).
   Documented in docs/mono-icon-export.md. PASS
   Residual (reported, not a criterion): a hard link at the target name is written through (open O_TRUNC on the same
   inode); not covered by the policy text and not tested.

## docs/mono-icon-export.md accuracy
Checked against icon.c, png_out.c, main.c: rules, limits (2048), stride, order of checks, symlink policy, the
`--list-objects` format ("objects: N", "<index> <type>") and "other types skipped with a note, exit stays 0" are accurate.
It says "34-byte ICONBLK (the 36-byte variant only adds an unused word)": consistent with RSC_ICONBLK_SIZE 34.
The file is committed (git log shows it in 4868c90); the tester has no write right on docs/ except docs/test-plan.md, so
I did not touch it.

## Verdict
All seven criteria PASS. Security review pending (security_required).
