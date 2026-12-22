# T-0029 test evidence

Tested: commit 0f47863 (HEAD, working tree clean except the ticket json). Scratch dir only; src/, SPEC.md, tests/ unchanged.

## AC-1 PASS
- `git show --stat 0f47863`: src/png_out.h (1 line) plus the decision log and the ticket file. No other src file.
- grep PNG_LIMIT src/: one `#define PNG_LIMIT 10000ul` (png_out.h:30) under `#ifndef PNG_LIMIT`; other hits are uses/comments.

## AC-2 PASS
- Synthetic .rsc (hand-made generator in the scratchpad; the 16-bit header offsets forbid 10000 objects via tests/rscgen_objs.py, so all objects share one BITBLK and the object table extends past 64 KB). The count_objects.py oracle counts 10001 images in the 10001 file.
- Default build (gcc and clang, -std=c99 -Wall -Wextra -Wpedantic -Werror):
  - 10000 objects: exit 0, 10000 PNGs, no message (both compilers).
  - 10001 objects: exit 1, exactly 10000 PNGs, one stderr line "output limit of 10000 PNG files reached, remaining objects skipped (first skipped: ...)" (both compilers).
- -DPNG_LIMIT=5: 5 objects exit 0, 5 PNGs, silent; 6 objects exit 1, 5 PNGs, one message naming 5; the 10000-object file gives 5 PNGs, exit 1.
- Default build, rsrc/thing/thingbw5.rsc: exit 0, 100 PNGs.
- scripts/check.sh: 14 passed, 0 skipped, 1 failed. Only stage realfiles fails (build, lint, selftest, be-env, cross, pngout, test, reader, icon, iconmore, freeimage, broken, brokensan, brokenself PASS).
- realfiles output (14 FAIL lines: icons big/small/colortos colour icons T-0011; thgtxt* x6 T-0015; thing0/1/2/5/14 got 96 vs 100) is identical on the parent commit 0f47863~1 built in a scratch dir (diff of both outputs empty).
- m68k-atari-mint-gcc -std=c99 -Wall -Wextra -c on all 7 src/*.c: rc 0 each.

## AC-3 PASS
- Value 10000ul equals SPEC.md section 5 as applied (59474cb). The diff touches one line; no getenv/argv path for the limit added.

## Real files (information for the owner)
- Current product: maximum PNG count over the 34 files in rsrc/ is 100 (thing*).
- Oracle count including colour icons not yet exported: maximum 388 (rsrc/icons/big/icons.rsc), 387 (small), 103 (colortos). All far below 10000, but the colour icon files still need the T-0015 count against 10000 once colour icons are exported (open point in SPEC section 11).

## Verdict
PASS. audit_required is true: the ticket stays accepted.
