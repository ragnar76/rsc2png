# T-0003 test evidence (tester, verify)

Tested: HEAD 2b5cb11 (T-0003 sources from 7205d67) plus working tree with the new tests `tests/png_out_driver.c` and `tests/test_png_out.py`. scripts/check.sh already contains a `pngout` stage that runs `tests/test_png_out.py` (found in the working tree, not written by me; it is in the tester write area).

Driver: `tests/test_png_out.py` builds `tests/png_out_driver.c` + src/png_out.c + src/outname.c three times (gcc, gcc ASan+UBSan, clang ASan+UBSan; all `-std=c99 -Wall -Wextra -Wpedantic -Werror`, abort on any sanitizer report) and runs 93 checks. Result: `all passed`.

## Criteria

1. PASS. Round trip of random RGBA buffers (1x1, 16x4, 33x17, 200x3, 3x200) in all three builds: PNG is mode RGBA, right size, non-interlaced, `Image.tobytes()` equals the input byte for byte (including colour of alpha-0 pixels), and `pngcmp.diff` is None. Control: a buffer with one changed byte gives a different PNG, so the comparison can fail.
2. PASS. Nonexistent directory: exit 1, message names the file, no directory created. Read-only directory (non-root): exit 1, message, directory empty. `/dev/full` with a 300x300 image and with a 1x1 image: exit 1, message names `/dev/full`, no ASan/UBSan report, `/dev/full` still a device. Mid-write failure on a regular file (RLIMIT_FSIZE 512 B, SIGXFSZ ignored): exit 1, message, directory empty (partial file removed). All in the three builds.
   Mutation check on a copy: with the removal of the partial file disabled the regular-file test FAILS in all three builds.
3. PASS. `dir/icons.rsc`,12,`cicon_8bit` gives `icons_12_cicon_8bit.png`; `ICONS.RSC` gives `ICONS_12_cicon_8bit.png`; `a.b.rsc`,0,icon gives `a.b_0_icon.png`; also backslash path, path without extension, index 4294967295. Buffer test for two names (longest type `cicon_32bit_sel`, and `a.b_0_icon.png`): exact size fits; every smaller size 0..need-1 returns -1 with message "too long", buffer empty, guard bytes after the buffer untouched, no truncated name. Empty path, directory-only path, empty type rejected; 100000-char stem rejected without crash. Mutation check: `>=` changed to `>` in outname.c is caught by the buffer test (2 failures).
   Note: a name that is only an extension (`.rsc`) is treated as stem `.rsc` (leading dot is no extension, as documented in the source); not in the criteria, test records this behaviour.
4. PASS. Compiled each of png_out.c, outname.c (also rsc.c, main.c for m68k) with `-std=c99 -Wall -Wextra -Werror`: gcc OK, clang OK, m68k-atari-mint-gcc OK (with -I/usr/m68k-atari-mint/include). `-Wpedantic` is not supported by m68k-atari-mint-gcc (the Makefile uses it only for the host compilers; the criterion does not name it). scripts/check.sh: build PASS, lint PASS (cppcheck, gcc -fanalyzer, clang --analyze), selftest PASS, be-env PASS, pngout PASS.
5. PASS. `grep png_ src/main.c src/rsc.c` and the same for src/outname.c: no libpng call outside png_out.c (outname.c only includes png_out.h; the name `png_out_name` is the project's own). No reference to ref/ in src/. Deviation (name builder in outname.c, declared in png_out.h) judged acceptable: it satisfies the criterion as worded and keeps libpng in one file. Code was not diffed against ref/ content beyond this grep.
6. PASS. Exact names checked: icons_12_cicon_8bit_sel.png, icons_12_cicon_32bit.png, icons_3_freeimage.png, icons_0_icon.png, icons_1_image.png, icons_12_cicon_32bit_sel.png, and cicon_<N>bit and cicon_<N>bit_sel for N = 1..8, 16, 24, 32 (22 names).

## check.sh failures not belonging to T-0003

`test` FAIL (2): `AC-1 rsc2png[-san]: one PNG for one G_ICON: exit 1, 0 png`. `realfiles` FAIL: every real file reports `got 0 png (exit 1)`. Both are the missing export in main.c (later tickets); the PNG writer has no caller yet. Nothing in these failures points at png_out.c or outname.c. `tests/test_reader.py` still passes.

## Not checked

Big-endian (Hatari) run of the writer: not part of T-0003; AC-5 of the SPEC belongs to the product run. rsrc/ not needed here.

Verdict: PASS (audit pending).
