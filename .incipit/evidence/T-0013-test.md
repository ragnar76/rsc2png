# T-0013 test evidence (tester, verify)

Tested: commit 2d8ebfd (implementer) plus working tree with my additions (tests/test_freeimage.py, one new stage `freeimage` in scripts/check.sh). Product source unchanged by me.

## Tests written
`tests/test_freeimage.py` (77 checks per run on both binaries, build/rsc2png and build/rsc2png-san with ASan/UBSan halt_on_error; no sanitizer text allowed in stderr). Expected pixels from tests/rscgen_objs.py. `--selftest`: the suite fails against two stub binaries (exit 0 stub, exit 1 stub): PASS.
Mutants (copy of src in scratchpad, rebuilt): no-dedup -> 2 checks FAIL (dup pointers, G_IMAGE pointer); k not the table position -> 22 FAIL; cap FREEIMAGE_MAX*4 -> 2 FAIL. Mutant "drop the `off < 36` test" survives: pointers below the header are still rejected by the later BITBLK data bounds checks (not a defect, the extra test is redundant in effect).

## Criteria
1. Builds on T-0003/4/7 and core-format; no code from ref/. Inspection of src/freeimage.c, image.c diff, main.c diff: only rsc.h helpers (rsc_be32, rsc_range_ok) and shared exporter; no ref/ text. PASS.
2. `python3 -I tests/test_freeimage.py`: three free images -> exactly t_0/1/2_freeimage.png, pixel-exact (16x4, 32x3, 16x2). Plus the 4 T-0002 free-image cases in tests/run_tests.py (test stage PASS). PASS.
3. 3 objects + 1 free image -> 4 PNG, free one pixel-exact, exit 0; free image only -> exit 0, one PNG; object-less file without free images -> message, exit 1, no PNG; object image + 2 free images -> 3 PNG. All PASS.
4. Bad pointer in the middle (beyond file, 0xFFFFFFFF, straddles EOF, 0, 35, 10): k=1 skipped, k=0 and k=2 exported pixel-exact, message, exit 1. BITBLK of one free image damaged (wb 0, h 0, wb>256, h 2049, wb/h 0xFFFF, data offset 0xFFFFFFFF/past end/into header): that image skipped, others exported, exit 1, message. 2048 wide and 2048 high exported pixel-exact; 2049 wide skipped with message, other exported, exit 1. Corrupt table (frimg past end, straddles EOF, in header, 0, nimages 0xFFFF/0x7FFF/one too many): message, exit 1, no PNG, no sanitizer text. nimages 4100 distinct BITBLKs: exactly 4096 PNG (k 0..4095), one message line, exit 1; exactly 4096: exit 0. All also on the sanitizer binary. PASS.
5. Free table entry pointing at the BITBLK of a G_IMAGE object: no second PNG (object PNG plus k=1 only). Duplicate pointers A,A,B: A once at k=0, B at k=2. PASS (see spec gaps).
6. `scripts/check.sh`: build, lint, selftest, be-env, pngout, test, reader, icon, iconmore, freeimage (new), broken (450 pass, 0 pending), brokensan (450 pass), brokenself all PASS. `realfiles` FAIL. I compared all 33 files under rsrc/ between the binary of the parent commit (HEAD~1, built from git archive) and the current build: PNG count and exit status are identical for every file, no file yields a freeimage PNG. So every realfiles failure existed before T-0013 and none belongs to it: icons/{big,small,colortos}/icons.rsc and thing{0,1,2,5,14}.rsc are colour icons (T-0011), thgtxt*.rsc expected 0 PNG vs exit 1 is the check_real.py expectation (T-0015). gcc and clang `-std=c99 -Wall -Wextra -Wpedantic -Werror` over src/*.c: clean. m68k-atari-mint-gcc `-std=c99 -Wall -Wextra -Werror`: freeimage.c, image.c, main.c, rsc.c clean; png_out.c fails with implicit declaration of lstat (T-0004 code, not touched by T-0013; `-Wpedantic` is not known to that compiler version). Judgement: T-0013 part PASS; check.sh as a whole is not exit 0 because of the other tickets (stated openly: a strict reading of "check.sh runs clean" is not met until T-0011/T-0015 land).
7. hdr-off-frimg-past-end: test_broken.py 450 pass, 0 pending on release and san builds, listed as reject case: message, exit 1, no PNG. No "not exported yet"/"not implemented" text in freeimage.c/h/image.c (main.c has it for colour-icon objects, T-0011, not for free images). PASS.

## Spec gaps for the owner (not decided by me)
- What k means when an entry is skipped: gap (implementer: k = table position) or renumbering. SPEC is silent.
- Duplicate pointers to one BITBLK (and pointers to a BITBLK that a G_IMAGE uses): implementer exports once at first position. SPEC is silent.
- FREEIMAGE_MAX = 4096 and "corrupt table is file-level, bad entry is object-level" are implementer decisions, not in SPEC.
- main.c still prints "not exported yet" for object types other than icon and image; criterion 7 is limited to free images.

## Verdict
PASS for T-0013 (audit and security review pending, required by the ticket).
