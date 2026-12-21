# T-0021 test evidence (tester)

Tested: commit 365b908 (HEAD, tree clean apart from the ticket file). Parent 365b908~1 taken with `git archive` into a scratch dir; repository tree not changed.

## AC-1 reproduce: PASS
`m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror -I/usr/m68k-atari-mint/include -c <file> -o /dev/null` for every src/*.c on the PARENT:
- freeimage.c, icon.c, image.c, main.c, outname.c, rsc.c: compile clean.
- png_out.c: `png_out.c:99:5: error: implicit declaration of function 'lstat' [-Werror=implicit-function-declaration]` (in open_output). Only failing file and symbol, as expected.

## AC-2 HEAD cross build: PASS
Same command on HEAD, all seven sources (freeimage, icon, image, main, outname, png_out, rsc): no output, no error.

## AC-3 Linux behaviour: PASS
`scripts/check.sh` on HEAD: build, lint, selftest, be-env, pngout, test, reader, icon, iconmore, freeimage, broken, brokensan, brokenself all PASS.
tests/test_icon.py symlinks(): symlink at output name -> target untouched, replaced by regular PNG, exit 0; dangling symlink -> target not created; symlink to directory -> untouched, no crash. test_icon_more.py (~line 236) also plants a symlink. All pass.
O_NOFOLLOW: glibc defines it with _XOPEN_SOURCE 700 (native build uses it); the code path is unchanged (the src/ diff of 365b908 is the macro line and comments only).

Failing stage: **realfiles** only (exit 1), 14 files: icons/big, icons/colortos, icons/small (colour icons, T-0011); thgtxt/thgtxt{,0,1,14,2,5}.rsc (T-0015); thing/thing{0,1,14,2,5}.rsc (96 of 100 png, colour icons). Not caused by T-0021.
Proof it failed identically before: scratch build of parent 365b908~1 (`make all`, rsrc/ symlinked in), `python3 -I tests/check_real.py`; its output diffed against the HEAD output: IDENTICAL, both rc=1.
Because of realfiles the full check.sh is not green; the T-0021 criteria name only pngout, icon, iconmore.

## AC-4 fallback by feature test, documented: PASS with notes
- `#ifndef O_NOFOLLOW / #define O_NOFOLLOW 0` is a feature test, no compiler-name check. lstat is used unconditionally (declared via _XOPEN_SOURCE 700 on glibc and mintlib).
- The comment documents the weaker policy: a link planted between unlink and open can be followed.
- Note (comment accuracy): the comment says "mintlib has none". Measured: mintlib bits/fcntl.h defines O_NOFOLLOW (0x20000) but only under __USE_GNU; with -std=c99 and either _XOPEN_SOURCE=700 or _POSIX_C_SOURCE=200809L it is undefined (an #ifdef probe hit #error). So it is true for the feature set used but imprecise: "not declared by mintlib unless _GNU_SOURCE". Whether the MiNT kernel honours the bit is not verified. Not a FAIL: only wording.
- Note for owner (not decided): on the Atari target the race "link planted between unlink and open is followed" exists. It needs another process creating a symlink in the output directory during the run; symlinks exist only under MiNT on a suitable filesystem (plain TOS has none). The lstat and unlink of an existing link still happen. Owner decides whether acceptable; an option is _GNU_SOURCE on mint if the kernel honours the flag.

## AC-5 native pedantic, no other changes: PASS
`gcc -std=c99 -Wall -Wextra -Wpedantic -Werror $(pkg-config --cflags libpng) src/*.c -o ... $(pkg-config --libs libpng)`: rc 0. Same with clang: rc 0. The check.sh build stage (make, same flags) PASS.
`git show 365b908 --stat`: src/png_out.c, the decision log, the ticket file. No SPEC.md, tests/ or scripts/ change.
