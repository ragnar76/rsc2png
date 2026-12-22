# T-0025 test evidence (tester, verify)

Tested: commit 1bdba6b (src/ clean; only the ticket files of T-0012 and T-0025 modified in the working tree).
All builds and runs in scratch dirs under the session scratchpad; the repository tree was not changed.
Synthetic file mix.rsc (tests/rscgen_objs.py `build`, driven from a scratch script): free image 16x4=64, icon 16x8=128, image 20->32 x5=160, icon 20x6=120; total 472 px, 4 PNGs (the free image is exported last but is named mix_0_freeimage).

## scripts/check.sh
14 stages PASS (build, lint, selftest, be-env, cross, pngout, test, reader, icon, iconmore, freeimage, broken, brokensan, brokenself). FAIL: realfiles only.
realfiles failures: icons/* (colour icons, T-0011), thgtxt* (T-0015), thing0/1/2/14/5 got 96 vs 100 (colour icons). Proof: parent commit 1bdba6b~1 built in a scratch dir, tests/check_real.py run there: output byte-identical to the output on 1bdba6b (diff empty, 14 FAIL lines each). Known, not caused by T-0025.

## Criteria
1. PASS. SPEC.md section 5 contains MAX_PIXELS (P-0008 applied, commit 40bd836); the implementation is in the ticket's commit.
2. PASS. Call order read in src/icon.c (l.114 png_out_reserve, l.117 malloc, l.120 icon_decode, l.121 png_out_write) and src/image.c (l.91 reserve, l.94 malloc, l.97 decode, l.98 write); image.c export_source covers free images. png_out.c over_budget: px = (ull)w*h, compared with MAX_PIXELS - pixels_written (ull; pixels_written <= MAX_PIXELS is invariant because it grows only after a write that passed over_budget, so no underflow; w,h <= 0x7FFFFF so the product fits ull). Run: -DMAX_PIXELS=4096 plain and ASan/UBSan on rsrc/thing/thingbw5.rsc: 92 PNGs, refusal at thingbw5_224_icon (240x112), no ASan/UBSan report.
3. PASS. Same run: exactly one message naming MAX_PIXELS and the path of the object, exit code 1 (observed rc=1), 92 PNGs stay, none after, no non-PNG leftover file. -DMAX_PIXELS=471 on mix.rsc: 3 PNGs, one message, rc=1. Symlink: a symlink mix_0_freeimage.png -> victim file pre-created in the output dir, run with MAX_PIXELS=471 (that object is refused): link still present afterwards, victim content intact. PNG_LIMIT: -DPNG_LIMIT=3 on mix.rsc: 3 PNGs, one message "output limit of 3 PNG files reached", rc=1; -DPNG_LIMIT=5 plain and ASan on thingbw5: 5 PNGs, one message, rc=1, clean. The PNG_LIMIT check sits in over_budget, called by png_out_reserve before malloc/decode (call order as in 2; stated by reading, no allocation-failure injection).
4. PASS. -DMAX_PIXELS=472 on mix.rsc (exact total): 4 PNGs, no message, rc=0; 471: refusal (above). -DPNG_LIMIT=4 (exact count): 4 PNGs, no message, rc=0; 3: refusal (above).
5. PASS. Default build, single 2048x2048 image (scratch file, header size words masked to 16 bit): exit 0, PNG IHDR 2048x2048 (4194304 px). Image 2056x8: still rejected "width or height exceeds the limit of 2048 pixels", rc=1, no PNG.
6. PASS. Failed write: directory pre-created at mix_1_icon.png. With -DMAX_PIXELS=344 (= 472 - 128, the failing icon): the other three (64+160+120=344) are all written, only the "Is a directory" message, rc=1, no limit message, so the failed write used no budget. Control without the directory: refusal at the 20x6 icon (408 > 344). With -DPNG_LIMIT=3 and the same directory: 3 PNGs written, no limit message (failure not counted). Overflow: reviewed above (ull, w,h <= 0x7FFFFF, subtraction safe by invariant); png_written is only incremented after a successful write and stays below PNG_LIMIT.
7. PASS. grep getenv src/*.c: none; MAX_PIXELS 8388608ull and PNG_LIMIT 100000ul under #ifndef in src/png_out.h; -D overrides worked in all builds above.
8. PASS for what exists. grep: icon.c and image.c are the only PNG callers; each calls png_out_reserve then png_out_write; -1 reaches the exit code (rc=1 observed). The colour icon entries (CICON incl. _sel) do not exist yet (T-0011): NOT TESTABLE now; T-0011 must call png_out_reserve before allocating and then png_out_write.
9. PASS. gcc and clang builds with the Makefile flags (-std=c99 -Wall -Wextra -Wpedantic -Werror) OK; m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror -pedantic -c on all 7 src/*.c OK (that old gcc rejects the -Wpedantic spelling; -pedantic is the same warning set). check.sh build, lint, cross stages PASS. Default build: thingbw5 with the clang binary 100 PNGs rc=0; mix.rsc 4 PNGs rc=0.

## Finding for the owner (git)
Commit 1bdba6b also added pal/gem.pal and pal/nvdi.pal (1540 bytes each; untracked files swept in by the implementer's task_commit; `git show --stat 1bdba6b` lists them; `git log -- pal` shows only this commit). Not pushed: `git branch -r --contains 1bdba6b` is empty; `git log origin/main..` lists 14 local-only commits (origin/main is at 17698a1). Not removed. The owner decides whether they belong in the repository.

## Verdict
All criteria PASS; the colour icon part of criterion 8 is not testable until T-0011. Dedicated regression tests belong to T-0024 (not written here).
