# T-0030 test evidence (tester, build order)

State tested: HEAD bb2311a plus working-tree additions tests/test_palette.py, tests/palette_driver.c, scripts/check.sh (stage palette). src/ unchanged (not touched by me).

Run: `python3 -I tests/test_palette.py` -> exit 0, "all palette checks passed". `scripts/check.sh` -> "summary: 28 passed, 0 skipped, 0 failed", line `palette   PASS`.

## Contradiction note (not blocking)
AC-4 lists pal ids 0 and 1 among the ids to be refused, but adds "as the valid ids are defined by src/palette.h". palette.h defines PAL_GEM=0 and PAL_NVDI=1 as valid. I followed the parenthetical: 0 and 1 are tested as valid (pen 0 and 255 succeed); 2, -1, 0x7FFFFFFF are tested as refused. Owner/architect may want to correct the ticket text.
Also AC-7(2): "shifted-gem values" for pen 248 is not defined by the rule nvdi[p]=gem[p+1] (rule covers 16..229); mutant M2 uses gem[61] for pen 60 and gem[249] for pen 248.

## Per criterion
1. PASS. Own parser of the dump (checks pen order, 2 x 256 lines). Per palette 768 values compared against the [r255,g255,b255] column, and against integer round-half-up of raw*255/1000; and the two oracles compared with each other. All equal, for plain and ASan/UBSan driver builds.
2. PASS. Exactly 9 raw-500 values in gem found in the dump; all 128 in the table.
3. PASS. Cube pens 16..231 index 16+36r+6g+b with levels 0,51,..255; pens 240..255 r=g=b, 255-17k; nvdi[p]==gem[p+1] for p 16..229 except 60 (and nvdi[60] != gem[61] checked); nvdi[60]=(0,0,192), nvdi[248]=(51,51,153) equal to dump (as T-0027 evidence states).
4. PASS (with the note above). Sentinel rgb A5,5A,C3: gem/nvdi pen 0 and 255 return 0 with table value; pen 256 and 0xFFFFFFFF for both ids, and ids 2, -1, 0x7FFFFFFF at pen 0 and 255, return non-zero with sentinel untouched.
5. PASS. Driver built with gcc -std=c99 -Wall -Wextra -Wpedantic -Werror, plain and with -fsanitize=address,undefined -fno-sanitize-recover=all -g; all checks run on both, no finding. (clang not used; not required by the ticket.)
6. PASS. scripts/check.sh has `stage palette 1 python3 -I tests/test_palette.py` after pngout; output line `palette   PASS`, summary 28/0/0.
7. PASS. Mutants in a mkdtemp scratch copy of palette.c (src/ untouched, tree has no change to src/); each builds and is detected by the same checks the test runs (the test prints the first failing check):
   - M1 gem pen 0 blue 255->254: detected by AC1 column check.
   - M2 nvdi pens 60/248 set to gem[61]/gem[249]: detected (AC1 nvdi).
   - M2b nvdi pen 60 only: detected.
   - M3 id check changed (every non-gem id selects nvdi): detected by "pal id 0x2 pen 0 fails".
   - M3b id 2 also accepted as gem: detected.
   - M4 extra: pen >= 256 changed to > 256: detected ("pal 0 pen 0x100 fails").
   The mutant anchors are asserted unique, so a failed mutation aborts the test instead of passing silently.
8. PASS. The test opens only the dump, src/palette.c, its driver; no pal/*.pal, no rsrc/ (grep of the file). Clean-checkout run: scratch dir containing only src/palette.{c,h}, docs/research/palettes-8plane-dump.txt, tests/test_palette.py, tests/palette_driver.c -> passes, exit 0.

Audit required (audit_required: true): pending.
