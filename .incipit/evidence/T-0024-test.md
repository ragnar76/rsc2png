# T-0024 test evidence (tester, order build)

State tested: HEAD ea5de69 plus the uncommitted new files tests/test_limits.py, tests/rscgen_limits.py,
tests/limits_driver.c and the four new stages in scripts/check.sh (committed with this evidence).
src/ and SPEC.md unchanged (git status shows only tests/ and scripts/check.sh).
Python3 is needed to run all of this: the auditor and security cannot run it, so these run results are mine.

## What was built
- tests/test_limits.py: 32 checks (27 binary cases + 5 unit cases), modes: release, --san, --selftest, --mutants.
  Scratch builds of src/ with -DPNG_LIMIT=3, -DMAX_PIXELS=192 / 4194303 / 4194304 are made in a temp dir
  (release and, with --san, sanitizer builds) and removed afterwards (checked: no /tmp/lim* left).
- tests/rscgen_limits.py (own generator per A5, not the scratchpad script): many_images(n), many_free(n), many_big(count).
- tests/limits_driver.c: calls png_out_reserve with w*h values the binary cannot reach (sides above 2048 are refused earlier).
- scripts/check.sh stages: limits, limitssan, limitsself, limitsmut.
- Judging: PNGs are counted and compared as a multiset of pixel digests (no file names). One limit message = exactly one
  non-blank stderr line naming the limit; a run within the limit needs exit 0 and an empty stderr. Timeout 120 s per run.
  Oracle: generator's own object count and pixel patterns (never product output); cross-checked in the selftest with
  tests/count_objects.py (counts agree for 3, 4, 10001 objects, 4096 and 4097 free images).

## Generator: header rules it bends (A5)
Derived from docs/research/core-format.md and the reader (src/rsc.c: check_table uses 32-bit arithmetic against the file size,
rsh_rssize is not read at all; ob_spec, bi_pdata and the frimg entries are 32-bit).
- rsh_rssize is 16 bit and cannot hold the file length for files above 65535 bytes: written as (length & 0xFFFF), i.e.
  truncated and inconsistent with the file size. Applies to all three generators (10001 objects: 244184 bytes, rssize 47576;
  4097 free images: 81976 bytes; 2048x2048 files ~ 0.5 MB). Not avoidable.
- many_images: section order is header, trindex, BITBLKs (256, shared by the objects), image rows, object table LAST.
  rsh_object = 4136 and every other 16-bit offset (bitblk 40, imdata 3624, trindex 36) are below 64 KB; only the table END
  (10002 x 24 bytes) lies beyond 64 KB. nobs 10002 fits 16 bit; ob_next/head/tail < 65535. Usual order (objects first) differs.
- many_free: free-image table first; all header offsets below 64 KB (frimg 36, imdata 16424, bitblk 24618); no objects.
- many_big: object table before the image data (rsh_object 54), the 512 KB image data (32-bit bi_pdata) is last; all objects share one BITBLK.
No other rule is bent (checked by the selftest: offsets below 64 KB, sizes as stated).

## Criteria
1. PASS. L3 (-DPNG_LIMIT=3): 2, 3 images exit 0 silent, 3 PNGs; 4 and 7 images: exactly 3 PNGs (the FIRST three, content
   compared), exit 1, one line "output limit of 3 PNG files reached". Also 2 images + 2 free images (limit counts all kinds) and 3/4 free images.
   A4 default build: 10000 objects: exit 0, 10000 PNGs, silent; 10001 objects: exit 1, exactly 10000 PNGs, one message naming 10000.
2. PASS. free-4095/4096: exit 0, silent, all PNGs (content of image k = word k). free-4097 and free-4200: exactly 4096 PNGs,
   entries 0..4095 (content), exit 1, one line "free image 4096: too many free images, the rest is skipped".
3. PASS. All cases run on the release binary (stage limits) and on the ASan/UBSan binary and sanitizer scratch builds
   (stage limitssan); each product call under a timeout. Mutants (stage limitsmut, release scratch copies of src/, removed afterwards):
   1 PNG_LIMIT off by one (<=): caught by 7 cases; 2 limit removed: 7; 3 one file too early: 11; 4 FREEIMAGE cap removed: free-4097 (4097 PNGs);
   5 cap 4097: free-4097; 6 exact table refused (>=): free-4096; control (unmutated copy): 32 pass.
4. PASS. Count and content, no names. Wired into scripts/check.sh. Stage failure shown: in a scratch copy of the repo with
   `png_written <= PNG_LIMIT` in src/png_out.c, test_limits.py exits 1 (7 FAIL lines release, 7 sanitizer) and the stage() wrapper of
   check.sh prints `limits FAIL (limits: 25 pass, 7 fail)`, bad=1. Selftest: 5 stub binaries (exit 0, SIGSEGV, silent fail,
   message fail, sanitizer text) fail every case, a hanging stub is failed by the timeout. src/ and SPEC.md untouched.
5. PASS.
   (a) default build, three 2048x2048 G_IMAGE objects (one shared BITBLK): exactly 2 PNGs (content = per-byte computed expected image), exit 1,
       one line "output limit MAX_PIXELS of 8388608 pixels would be exceeded by 2048x2048"; two objects: exit 0, 2 PNGs, silent.
   (b) P192 (-DMAX_PIXELS=192, 16 px images): 11 and 12 images exit 0 silent (12 = exactly 192 px); 13 images: 12 PNGs, exit 1, message naming MAX_PIXELS 192.
       P4M (4194304): one 2048x2048 image exact: exit 0. P4M1 (4194303): one pixel too many: 0 PNGs, exit 1, message.
   (c) case P4M1-...-mem: the single refused 2048x2048 image (16 MiB as RGBA) runs with a memory bound: sanitizer binary with
       ASAN_OPTIONS max_allocation_size_mb=8 (a 16 MiB request is a fatal report), release binary with RLIMIT_DATA 8 MiB (malloc fails).
       The product passes both (no allocation for the refused image). Mutant 10 (reserve moved behind the malloc in image.c) is killed on the
       release binary (no limit message, out of memory) and mutant 11 (same patch, sanitizer build) on ASan ("requested allocation size exceeds maximum").
       Not covered by the memory bound: G_ICON and G_CICON refusals (their reserve call also precedes allocation, by reading src/icon.c:114 and
       src/cicon_export.c:154, but no test kills a moved check there); the refused image of cases other than P4M1 (two-image cases allocate 16 MiB legitimately).
   (d) mutants: 7 exact fit refused (<): caught by 9 cases; 8 one pixel too many (+1): caught by P4M1 cases; 9 pixel sum never accumulated: caught by 4 cases
       (default 3x2048x2048 exits 0); 10 check after allocation: caught; 12 overflow in w*h (32-bit product): caught by unit case
       "65536x65536 would wrap 32-bit product" in tests/limits_driver (the binary itself cannot reach this: it refuses sides above 2048 first, so through the
       binary the mutant is equivalent; the driver case is the only check, stated here).
6. PASS. Colour icon chains (entries 1 and 2 planes, each with a _sel image, then a second identical object and a mono icon): L3 and P192 both give exactly the
   first 3 PNGs (normal 1, sel 1, normal 2; sel 2 cut, content compared), exit 1, one message, no PNG of later entries/objects. A second cut
   between objects (normal then _sel of the second object) likewise for L3 and P192. Exactly 3 images in one chain: exit 0, silent, for L3 and P192.
   Not repeated: entry with more than 8 planes (T-0009).

## Runs (this machine, HEAD ea5de69 + working tree)
- python3 -I tests/test_limits.py: limits: 32 pass, 0 fail (about 2.5 s)
- python3 -I tests/test_limits.py --san: 32 pass, 0 fail (about 3 s)
- python3 -I tests/test_limits.py --selftest: selftest passed (about 4 s)
- python3 -I tests/test_limits.py --mutants: control 32 pass, mutants 1-12 all caught, "mutants passed" (about 15 s)
- scripts/check.sh (full, in the background, 11 min 13 s): all 39 stages PASS, "summary: 39 passed, 0 skipped, 0 failed", rsrc stages not skipped.
Which binary ran which case: all 27 cases on both release and sanitizer builds; the mutants run on release scratch builds except mutant 11 (sanitizer).
The new stages add about 25 s to check.sh.

## Result
All criteria 1-6 pass. No product defect found. Audit required (audit_required true): ticket stays accepted until the auditor passes.
Note for docs: docs/test-plan.md is not in the tester's write paths and was not updated (stages limits, limitssan, limitsself, limitsmut for T-0024).
