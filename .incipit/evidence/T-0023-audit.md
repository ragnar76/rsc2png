# T-0023 audit (auditor)

Not run by me: python3, the binaries, the mutant build. Run results are the tester's (.incipit/evidence/T-0023-test.md). I read code and git only.

## Findings
1. read: crafted file valid. src/rsc.c:99-129 validate_header only checks tables with count != 0; the case patches w1..w3 (object, tedinfo, iconblk) to 36, 2, 1 while nobs/nted/nib stay 0, so those checks pass (rsc.c:102-107, count 0 returns ok). Table at frimg is untouched. Bytes at offset 0 as BITBLK (image.c:45-47): pdata = w0:w1 = 0:36, wb = w2 = 2, hl = w3 = 1. image_locate (image.c:42-55) would accept it: 14 bytes in file, 36 + 2 <= size. So without the guard the product exports it. The test also asserts this layout itself (test_freeimage.py generator check).
2. read: pointer 10 is unusable as the tester says. Bytes 10..23 give pdata = w5:w6, wb = w7 (rsh_imdata), hl = w8 (rsh_frimg); these are real offsets, so wb*8 > 2048 or the data lies outside the file (image.c:50-55). Offset 0 is the workable choice. Criterion 1 allows "0 or 10".
3. read: expected results come from the generator (g.build exp[0], exp[2], pixel compare via pngcmp.diff), not from product output. The case can fail: it demands exit 1, non-empty stderr, the exact PNG set [t_0, t_2] (no PNG for k=1, gap in k), and pixel equality. Note (not a FAIL): stderr is only checked non-empty, not that it names free image 1.
4. read: guard under test is src/freeimage.c:54 `off < RSC_HDR_SIZE`. Without it, offset 0 passes rsc_range_ok (off 0, 14 <= size) and the image exports. The tester's mutant run shows exactly this (3 PNGs, exit 0). That is the intended kill.
5. Criterion 3 judgement: the criterion asks for a scratch-copy mutation proof, not for one per binary. The mutation is a source change, so the sanitizer build would differ only in instrumentation. The proof on the release-flag build with gcc -O1 meets it. derived: a sanitizer mutant would add nothing for killing the mutant. Scratch copy removal is the tester's claim (not verifiable by me; scratchpad).
6. read (git): HEAD is 2a12710. `git log --stat 2a12710~3..HEAD` shows that commit changed only tests/test_freeimage.py, T-0023 evidence and the ticket file. Later commits: none. src/, SPEC.md, docs/ unchanged. Working tree has only .incipit/tasks/T-0023.json modified.
7. read: scripts/check.sh:44 runs `stage freeimage "$b" python3 -I tests/test_freeimage.py`; stage() (check.sh:13-25) maps any exit other than 0/3/77 to FAIL and sets bad=1. Check failures give exit 1 (test file header; tester's mutant run gave exit 1). So the stage fails when the case fails. The tester ran the script directly, not via check.sh; that is equivalent given the stage definition. The new case runs inside suite(binary), for both binaries in BINS.
8. read: the case uses fixed names t_0/t_2_freeimage.png only, the k gap rule; no 8.3 reliance beyond that (file already declares host-Linux only).
9. Scope: only a test case plus evidence; no src/SPEC change. No skipped or weakened assertions seen in the diff.

## Verdict
PASS. No criterion unmet. Polarity not involved (the expected images come from the oracle shared with older tests; only structure and gap are new).
