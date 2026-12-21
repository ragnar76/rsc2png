# T-0003 audit (auditor)

Verdict: PASS.

## History (read)
- `git log --stat --grep=T-0003`: implementer 7205d67 (src/png_out.c, png_out.h, outname.c, one-line snprintf in rsc.c, decisions.json note), tester 2b5cb11 (tests/png_out_driver.c, tests/test_png_out.py, scripts/check.sh stage `pngout`, evidence).
- `git diff 2b5cb11 --stat -- src tests scripts` is empty: code and tests unchanged since the tester's verdict.
- The rsc.c change is only sprintf -> snprintf (git show 7205d67), the follow-up asked in decision D-0017. In scope as a hardening of T-0004 code; no behaviour change.

## Spec / ticket conformance
- read: png_out.c:29-42 matches the legacy save_png (legacy/main.c:32-45): RGBA, 8 bit, no interlace, init_io, IHDR, write_info, write_image, write_end. Extended with checked create calls (52-57), setjmp error handler (58, png_err 17-21), fflush/fclose check (100-103), partial file removal (107). Legacy `printf` output and VLA were not adopted. Adoption limited to the PNG writer, as SPEC 10 allows.
- read: drop_partial (76-82) removes only regular files, so /dev/full is never deleted. Good.
- read: outname.c:24-48 builds `<stem>_<index>_<type>.png`; stem after last / or \, before last dot; rejects with message when it does not fit; buf emptied. Handles `a.b.rsc`, `ICONS.RSC`. No type special-casing, so all five families and cicon_32bit_sel pass.
- read: `git grep png_ -- src/main.c src/rsc.c src/outname.c` finds only the project's own `png_out_name` and the include in outname.c: no libpng call outside png_out.c (AC5). Code is a derivative of the owner's legacy code; I found no ref/ content (derived from reading; no ref/ text appears).

## Deviation: name builder in outname.c
Acceptable. The criterion (AC5) asks for libpng only in png_out.c, which holds; the function is declared in png_out.h as the ticket intends; the cause (cppcheck branch limit counted as lint failure) is a project constraint. Note for architect: the scope text and later tickets should say `outname.c`.

## Evidence honesty
- read: tests/test_png_out.py compares byte-exact via PIL tobytes and pngcmp.diff, with a negative control (changed byte must differ), builds under gcc, ASan/UBSan gcc and clang with -Werror -Wpedantic, tests nonexistent dir, read-only dir, /dev/full (large and tiny), and mid-write failure on a regular file via RLIMIT_FSIZE. The buffer test loops over every size 0..need-1 and the exact fit. Exact names for all families and cicon N=1..8,16,24,32 incl. _sel. The tester reports mutation checks (removal of drop_partial, `>=` to `>`) that make tests fail, so the checks can fail.
- The read-only-dir check is skipped as root (prints SKIP); other failure paths still cover cleanup.
- I did not run anything (read-only shell); I rely on the tester's run for execution results (derived).

## Notes (not findings)
- fopen follows symlinks and overwrites existing files; the T-0004 security note about symlink policy remains for the export tickets.
- `-Wpedantic` not applied to m68k (compiler does not support it); AC4 does not require it.
- The `test`/`realfiles` stages of check.sh fail for lack of export in main.c (later tickets), not for this ticket.
