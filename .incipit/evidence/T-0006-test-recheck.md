# T-0006 test evidence, second run by a second tester session (recheck; the first file is T-0006-test.md)

State tested: HEAD 7c1b7d1 (src/ unchanged since implementer commit 77dd9f1) plus uncommitted tests/test_icon_more.py and
a one-line change in scripts/check.sh (stage `iconmore`), both committed with this evidence. Binaries: build/rsc2png (gcc,
-Werror) and build/rsc2png-san (ASan+UBSan, UBSAN halt_on_error). rsrc/ is present (34 files).
Note: a parallel tester run had already written tests/test_icon.py (limits, ignored fields, symlink policy) and an earlier
version of this file; I overwrote tests/test_icon.py by mistake, restored it from git (7c1b7d1), then re-ran everything below
myself.

## Tests I ran or wrote
- tests/test_icon.py (restored): 22 checks x 2 binaries: PASS.
- tests/test_icon_more.py (new, 56 checks x 2 binaries, all PASS): icons 16x8, 1x1, 17x3, 20x6, 32x2, 64x64, 15x5 pixel-exact
  incl. alpha; all four data/mask combinations; 4 icons in one file under object indexes 1..4; ob_width/ob_height, ib_char,
  ib_xicon/yicon differing and ib_ptext = 0xFFFFFFF0; 2048x16, 2048x1, 1x2048, 16x2048 exact; COMPLETE 2049x1, 1x2049, 2049x2
  icons (only the limit can reject them) -> message naming 2048, exit 1, no PNG; width/height 0, 0xFFFF; ib_pdata/ib_pmask at
  EOF, EOF-1 short, 0xFFFFFFFF, 0xFFFFFFF0, 0x80000000; ICONBLK straddling EOF; data ending exactly at EOF accepted; broken
  first icon -> exit 1 but second icon exported; symlink (to file, dangling, to directory) at the output name; overwrite of a
  regular file; name from stem and index only; env RSC2PNG_LIST=1/yes/empty has no effect; `--list-objects` prints
  "objects: 1 / 1 31" and writes no PNG and is not in --help; mixed file (icon, image, icon): 2 PNG, note "skipped", exit 0;
  all 1275 G_ICON of the 34 real files: PNG named by object index and size equal to ib_wicon x ib_hicon read independently.
- tests/test_reader.py: already uses `--list-objects` (committed in a153843); `grep RSC2PNG_LIST src tests scripts` finds only the
  negative tests. PASS on both binaries.
- Mutation proof (copy of the tree in the scratchpad): flipping data polarity, limit 2048 -> 4096 and removing O_NOFOLLOW/unlink
  each made the new tests FAIL (polarity: 14+ failures; limit: the three "one past" cases; symlink: 4 cases). The limit mutant
  was NOT caught by the first draft of the tests (2049 with a short file is rejected by the extent check anyway), hence the
  complete-data cases.
- Compiler: gcc and clang `-std=c99 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -O2` on all src/*.c: no output.

## Criteria
1. Pixel-exact incl. alpha, mask rule (P-0004), size from ib_wicon/ib_hicon (P-0005): PASS (above, both binaries).
2. Extents checked before reading; 0 or > 2048 give message + exit 1; no PNG: PASS (above; icon.c range_ok before any read).
3. Icon count == PNG count: PASS: synthetic (4 icons -> 4 PNG), mixed file, and 34/34 real files (1275 icon PNG, indexes and
   sizes match). Other types are not part of this ticket.
4. No host-endian dependence by inspection: icon.c uses only rsc_be16/rsc_be32 and byte indexing (bit_at); no casts to wider
   types. PASS (BE run is the AC-5 ticket).
5. gcc and clang warning-free: PASS. ASan/UBSan on all cases above: clean. scripts/check.sh: build, lint, selftest, be-env,
   pngout, reader, icon, iconmore, brokenself PASS. Failing/skipped stages, none caused by T-0006:
   - `test` FAIL, 14 lines: all are G_IMAGE (20 px image), 3-mixed (the G_IMAGE), free image only, image object plus free image,
     each on both binaries. No icon line fails.
   - `realfiles` FAIL: checked per file, PNG count == icon count in every file; the missing PNGs are exactly the G_IMAGE (thgfnd,
     thgicn, thing*) and G_CICON (icons/*, thing0..5, colortos) objects. thgtxt*.rsc (0 objects) fail only because check_real.py
     expects exit 0 while the owner rule gives exit 1: a check_real.py issue, not T-0006.
   - `broken`/`brokensan` SKIPPED: 10 pending, all G_IMAGE (bitblk-*) plus control-valid-file (the base has a G_IMAGE). The 440
     other cases, all icon cases included, PASS. Pending belong to T-0007.
   PASS for this ticket's scope.
6. Security: icon.c read: ICONBLK range_ok(size, spec, 1, 34) first; w/h 0 and > 2048 rejected before the size computation;
   stride in unsigned long; pdata and pmask each range_ok(size, off, stride*h, 1); malloc w*h*4 <= 16 MiB; ib_ptext never read
   (test with 0xFFFFFFF0). The 36-byte variant needs no read of bytes 34..35. PASS.
7. Output policy: link removed (never its target), open with O_NOFOLLOW; tests for file link, dangling link, directory link,
   overwrite: PASS, victim files untouched. RSC2PNG_LIST gone and shown inert; replacement `--list-objects` hidden. Policy is
   described in docs/mono-icon-export.md (committed in 4868c90). PASS.
   Residual, not a criterion: a hard link at the target name is written through (open O_TRUNC on the same inode).

## Judgement: skipped G_IMAGE/G_CICON give a note and exit 0
Acceptable as an interim state: stderr names the object, the harness (test_broken.py) classifies it as PENDING and not PASS,
so it cannot hide a gap. Recommendation: the owner/architect should make sure the tickets for G_IMAGE (T-0007) and colour
icons remove the "not exported yet" path, because in the final tool a silently dropped object with exit 0 would be wrong.

## docs/mono-icon-export.md
Accurate against icon.c, png_out.c and main.c (rules, 2048, stride, check order, symlink policy, `--list-objects` format).
Tester has no write right on docs/ except docs/test-plan.md; the file is already in git (4868c90), nothing for me to commit.

## Verdict
All seven criteria PASS. Audit and security review pending; do not close yet.
