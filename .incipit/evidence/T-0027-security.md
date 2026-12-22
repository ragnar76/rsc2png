# T-0027 security review

Scope: src/palette.c, src/palette.h (commit 91aca92). Method: read the files; grep for non-numeric lines in palette.c; git ls-tree / merge-base.

## Data flow
Hostile inputs: `pen` (derived from the untrusted .rsc pixel data) and `id` (from the CLI). Both reach palette_lookup only.

## Findings
1. [read, none] pen check: `if (pen >= 256u) return 1;` (palette.c:170) runs before any index. pen is unsigned, so every value is covered. Index max is 255; pen*3 is never computed (2-D array indexing).
2. [read, none] id check: pal_table() (palette.c:155-162) compares id against the enumerators PAL_GEM and PAL_NVDI and returns 0 otherwise; lookup returns 1 on a null table (173). In C (no -fstrict-enums, which is C++ only) gcc/clang do not assume an enum object stays inside its enumerators, so the final `return 0` is not removed at -O2. An enum with an out-of-range value, including a negative value cast to it, falls to the null return. Low hardening note (derived): an `int` or `unsigned` parameter would remove any doubt; not required.
3. [read, none] No write on failure: both returns of 1 happen before the first write to rgb. On success exactly rgb[0..2] is written. A null rgb is not checked; callers pass local arrays (documented in the interface by the type `unsigned char rgb[3]`). Low note: say "rgb must not be NULL" in palette.h.
4. [read, none] Tables are `static const unsigned char [256][3]` (rodata). No file access, allocation, environment or string handling. Grep for lines not shaped like numeric rows shows only the header comment, the declarations, the closing braces and the two functions: the tables hold numbers only. The header comment holds no secrets.
5. [read, none] Dependencies: none new beyond palette.h.
6. [read, note, not a code defect] Licensing: palette data is of undetermined origin and licence (owner assumes, unverified, that FreeMiNT/XaAES ship both files); the header comment says so. Owner decision before release.
7. [read, owner note] `git ls-tree -r HEAD`: no pal/*.pal file is tracked. `git merge-base --is-ancestor 1bdba6b refs/remotes/origin/main` returned success, so the old commit that contains the two files is in the pushed history (the local remote-tracking ref; I could not run `git branch -r --contains`, refused as non read-only). The files therefore remain retrievable from the public history; if the licence turns out to be incompatible, a history rewrite is the owner's decision.

## Verdict
No high or medium finding. PASS.
