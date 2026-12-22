# T-0027 test evidence (tester, verify)

Tested: commit 91aca92 (src/palette.c, src/palette.h); working tree differs only by the ticket file. Scratch dir: /tmp/claude-1000/s/497726443441/scratchpad/T27 (own program cmp27.c; the implementer's cmp.c not used).

## Method
cmp27.c `#include`s src/palette.c, parses docs/research/palettes-8plane-dump.txt with its own sscanf parser ("pen rawR rawG rawB [R, G, B]"), reads pal/gem.pal and pal/nvdi.pal (PA01 + 256 x 3 big-endian 16-bit words) itself. Built with gcc -std=c99 -Wall -Wextra -fsanitize=address,undefined.

## AC-1 (start condition)
Accepted per A1 (d) (note findings 1 and 4 count as the confirmation); the values were additionally verified against three sources (AC-2). PASS.

## AC-2 (two static const [256][3] tables, no file access/malloc, all entries equal)
- Output: `entries 256+256 values 1536; dump mismatches 0; raw half-up mismatches 0; binary mismatches 0`.
  - embedded == dump column [r255,g255,b255]: 0 of 1536 differ.
  - embedded == round-half-up(raw*255/1000) of the dump raw columns: 0 differ.
  - dump raw == binary .pal words, and embedded == round-half-up(binary word): 0 differ (third independent check of the dump).
- Rounding ties: 9 values with raw*255 mod 1000 == 500 (gem, raw 500, 127.5; e.g. gem pen 10 g and b, pen 11 r). The dump has 128 in all 9 (dump==half-up 9, dump==half-down 0); embedded = 128. The architect's clause "no tie case occurs" (A1 b) was WRONG. For the owner: the choice is 128 vs 127, a one-level difference in 9 channel values; the owner chose no rounding variant; half-up follows the dump and keeps "table == dump".
- Structure: gem pens 16..231 = 6x6x6 cube 16+36r+6g+b with levels 0,200..1000 scaled: 0 bad. gem pens 240..255 grey ramp 1000*(15-k)/15 scaled: 0 bad. nvdi[p]==gem[p+1] for p 16..229 with exactly one exception, p=60. nvdi 60 = (0,0,192), nvdi 248 = (51,51,153) exactly as in the file (not corrected).
- grep fopen/open/malloc/calloc/realloc in src/palette.c: none; only `#include "palette.h"`. Tables are `static const unsigned char [256][3]`. nm -S: pal_gem and pal_nvdi are `r` (rodata), 0x300 bytes each; size: data 0, bss 0. PASS.

## AC-3 (lookup contract)
cmp27 under ASan/UBSan: pens {0,255,256,0xFFFFFFFF} x ids {0,1,2,-1,0x7FFFFFFF} (cast), rgb pre-filled 0xAB,0xCD,0xEF: 0 contract failures (valid pens with ids 0,1 return 0 and write; all others non-zero with rgb untouched). No sanitizer report. By reading: byte indexing of the arrays, no struct overlay. PASS.

## AC-4 (provenance)
Header comment names the owner-supplied files gem.pal and nvdi.pal as source, says origin and licence undetermined (SPEC.md section 11), marks the FreeMiNT/XaAES assumption "unverified", records the nvdi 60/248 open question. `git ls-files | grep -ci '\.pal$'` = 0; `git ls-files ref legacy` empty. No obviously copied identifiers (own names pal_gem, pal_nvdi, pal_table, take_pal; checked by reading, no similarity tool). PASS.

## AC-5 (builds, lint, check)
- gcc and clang `-std=c99 -Wall -Wextra -Wpedantic -Werror -c src/palette.c`: ok both.
- m68k-atari-mint-gcc -std=c99 -Wall -Wextra -pedantic -Werror -c on all 8 src/*.c: ok (this old cross gcc rejects -Wpedantic; -pedantic is the equivalent).
- `make -B`: binary builds, palette.c linked through the wildcard; nm: pal_gem/pal_nvdi `r`. m68k object: text 1708, data 0, bss 0: no startup cost.
- cppcheck --enable=all over src/: 0 'Limiting analysis of branches'; only style note unusedFunction for palette_lookup (no caller yet, expected).
- scripts/check.sh: 14 passed, 1 failed: realfiles only. Its 14 FAIL lines (colour icons big/colortos/small; thgtxt*; thing0/1/2/5/14 96 of 100) are identical (diff of non-PASS lines) to the parent commit 1d00f1b run in a scratch copy (git archive, rsrc symlinked): known T-0011 / T-0015 causes, nothing new from this ticket. PASS for this ticket.

## Permanent test
Nothing added here. Recommendation: a new small tester ticket (not T-0009, which is about generators with distinct pens): a tests/ check comparing all 2 x 256 x 3 values with the dump (a doc file in git, so it runs without rsrc/ or pal/), plus the lookup contract with sentinel. T-0009's known-pixel icons would cover use of some pens only, not every entry.

## Verdict: PASS (all five criteria). Audit and security review pending (both required).
