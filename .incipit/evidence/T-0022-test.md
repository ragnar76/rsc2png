# T-0022 test evidence (tester, verify)

Tested: commit 17698a1 (working tree clean for src/, tests/, SPEC.md; only .incipit/tasks/T-0022.json modified).
Scratch builds in the session scratchpad only (copy of src/ at 17698a1, parent copy from `git archive 17698a1~1 src`); repository tree unchanged.
Flags used for scratch builds: `-std=c99 -Wall -Wextra -Wpedantic -Werror`, libpng.

## AC-1 precondition, single named constant: PASS
- SPEC.md line 55: PNG_LIMIT = 100000, FREEIMAGE_MAX = 4096 (P-0007 applied). Comment of the implementer records it.
- `grep define src/`: `PNG_LIMIT 100000ul` once, in src/png_out.h under `#ifndef PNG_LIMIT`; `FREEIMAGE_MAX 4096u` in freeimage.h.

## AC-2 lowered limit and default: PASS
- Built `-DPNG_LIMIT=5` (plain and ASan/UBSan).
- Synthetic mixed file (tests/rscgen_objs.py build, 3 icons + 3 images + 1 free image = 7 PNGs in the parent): exit 1, exactly 5 PNGs, one stderr line:
  `rsc2png: output limit of 5 PNG files reached, remaining objects skipped (first skipped: 'o/mixed8_6_image.png')`. Sanitizer build identical, no sanitizer output.
- Real file rsrc/thing/thingbw5.rsc (100 PNGs in the parent, exit 0): limit-5 build exit 1, 5 PNGs (thingbw5_129..133_icon.png), one message naming the limit.
- rsrc/thing/thing0.rsc, rsrc/icons/colortos/icons.rsc: limit-5 build 5 PNGs, exit 1; the unrelated "not exported yet" messages (colour icons, T-0011) are the same as in the parent.
- Default build, normal files: thingbw5.rsc 100 PNGs exit 0 (check_real PASS line), all other normal-file stages PASS.

## AC-3 count covers all exporters, earlier PNGs stay, none after: PASS
- All PNG output goes through png_out_write (grep: callers icon.c:119, image.c:96, the only libpng use is png_out.c). Counter is there.
- two_free.rsc (1 icon, 1 image, 4 free images, 6 PNGs in the parent): limit 5 gives two_free_0,1,2_freeimage, _1_icon, _2_image: icon, image and free images counted together; first skipped is `two_free_3_freeimage.png`, which does not exist.
- Colour icon `_sel`/chain entries: no object of that kind is exported at this commit (colour icons are T-0011, "not exported yet"), so the count of such entries cannot be shown here; by construction they use png_out_write. NOT directly shown, noted for T-0024.
- Failed write: pre-created directory `o/mixed8_1_icon.png`; limit-5 build: one "cannot create ... Is a directory" message, the failed write is not counted, 5 real PNGs written afterwards (2..6), then the limit message. No partial file left (existing drop_partial path, unchanged).

## AC-4 FREEIMAGE_MAX: PASS
- `python3 -I tests/test_freeimage.py` (stage freeimage PASS) includes "nimages 4100 distinct: exactly 4096 PNG, one message, exit 1", "exactly 4096: all exported, exit 0", pointer outside file and damaged BITBLK cases (object-level). freeimage.c:74-76 unchanged by the commit (diff of 17698a1 touches only png_out.c/.h).
- stage broken and brokensan PASS (object-level defects).

## AC-5 counter safety, no changes elsewhere: PASS (one remark)
- Counter is `unsigned long`, incremented only after a successful write and only when `png_written < PNG_LIMIT`, so it never exceeds the limit: no overflow. No allocation uses it (code review of png_out.c diff). Message printed once (limit_told flag).
- `git show 17698a1 --stat`: src/png_out.c, src/png_out.h, decisions.json, ticket only. No change to SPEC.md, tests/, scripts/.
- Remark (not a criterion): `-DPNG_LIMIT=0` fails to compile with -Werror (type-limits: `png_written < 0`). Value 0 is not meaningful; no action required, mention for T-0024.

## scripts/check.sh at 17698a1
build, lint, selftest, be-env, pngout, test, reader, icon, iconmore, freeimage, broken, brokensan, brokenself: PASS.
realfiles: FAIL (exit 1 of check.sh). Failing lines (14): rsrc/icons/{big,colortos,small}/icons.rsc (colour icons, T-0011), rsrc/thgtxt/thgtxt*.rsc x6 (T-0015), rsrc/thing/thing{0,1,2,5,14}.rsc expected 100 got 96 (colour icons, T-0011).
Parent comparison: scratch build of 17698a1~1 with the same tests copied to a scratch tree: the list of non-PASS lines of tests/check_real.py is byte-identical (diff empty). The realfiles failure is therefore pre-existing and not caused by T-0022. rsrc/thing/thingbw5.rsc passes (100 png, exit 0).
Since realfiles fails by design of the open tickets, check.sh exit is non-zero both before and after; "existing stages still pass" interpreted as no stage that passed before fails now: confirmed.

## Cross-compile
`m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror -I/usr/m68k-atari-mint/include -c` on all 7 src/*.c: ok, no warnings.

## Verdict: PASS
