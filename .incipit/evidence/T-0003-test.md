# T-0003 test evidence (tester, verify)

Tested: commit 7205d67 (HEAD) plus working tree with new tests/test_png_out.py, tests/png_out_driver.c and a new stage `pngout` in scripts/check.sh.

## Criteria
| AC | Check | Result |
|----|-------|--------|
| 1 | `python3 -I tests/test_png_out.py`: random RGBA 1x1, 16x4, 33x17, 200x3, 3x200 written via driver (gcc, gcc+ASan/UBSan, clang+ASan/UBSan); PNG decoded with Pillow must equal the raw buffer byte for byte (incl. colour of alpha 0 pixels), mode RGBA, not interlaced, and pass tests/pngcmp.diff. Control: a changed byte is detected. | PASS |
| 2 | Same script: non-existent dir, read-only dir, /dev/full (300x300 and 1x1, error only at flush/close), regular file with RLIMIT_FSIZE (mid-write failure). Each returns 1, message names the path, no file left, /dev/full not removed; no ASan/UBSan report (-fno-sanitize-recover). | PASS |
| 3 | Name builder: dir/icons.rsc,12,cicon_8bit -> icons_12_cicon_8bit.png; ICONS.RSC -> ICONS_12_...; a.b.rsc -> a.b_0_icon.png; backslash path, no extension, index 4294967295, ".rsc". Every buffer size 0..need-1 rejected with "too long", buffer empty, guard bytes untouched; exact size fits; 100000-char stem rejected; empty name/type rejected. | PASS |
| 4 | gcc, clang, m68k-atari-mint-gcc: `-std=c99 -Wall -Wextra -Werror -c` on png_out.c and outname.c: all exit 0. The driver also builds with -Wpedantic under gcc and clang. (m68k gcc does not know -Wpedantic, so it was not used there.) check.sh: build, lint, selftest, be-env, pngout PASS. `test` and `realfiles` FAIL because export is not built (expected, not this ticket). | PASS |
| 5 | grep: `png_`/`<png.h>` only in src/png_out.c (outname.c has only the name png_out_name and the header); no `ref/` reference in src/. | PASS |
| 6 | All 13 type names checked: icon, image, cicon_{1..8,16,24,32}bit and _sel, freeimage, with the exact names from A1 (icons_12_cicon_8bit_sel.png, icons_12_cicon_32bit.png, icons_3_freeimage.png, icons_0_icon.png, icons_1_image.png) plus cicon_32bit_sel. | PASS |

Result: 94 PASS lines, 0 FAIL ("all passed").

## Checks prove they can fail (mutations in a scratch copy)
- Truncating silently in outname.c: 3 FAIL (buffer size 1, 100000-char stem).
- Not removing the partial file: 3 FAIL (mid-write regular file, three builds).
- RGB instead of RGBA colour type: 15 FAIL.

## Deviation judged
Name builder in outname.c instead of png_out.c (cppcheck "Limiting analysis of branches"), declaration in png_out.h: accepted. It meets AC 3, 5 and the scope (one header, libpng only in png_out.c), and the lint stage is clean. Note for the auditor: the ticket scope named png_out.c.

## Notes
- check.sh gained stage `pngout` (tester file) so the check runs in the standard command.
- Audit is required (audit_required: true); ticket stays `accepted` until then.
