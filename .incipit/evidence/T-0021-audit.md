# T-0021 audit (auditor)

Verdict: PASS.

## Scope (read)
- `git show --stat 365b908`: src/png_out.c, .incipit/decisions.json, .incipit/tasks/T-0021.json. Nothing in SPEC.md, tests/, scripts/.
- `git diff 365b908 HEAD --stat -- src SPEC.md tests scripts`: empty. `git log --oneline -3 -- src`: 365b908 is the newest src commit. So nothing in src changed since the tester's verdict (301ce16 only adds evidence).
- Diff of png_out.c: the macro line `_POSIX_C_SOURCE 200809L` -> `_XOPEN_SOURCE 700`, and comments. open_output code unchanged (read).

## Feature macros in other files (read)
`git grep` of _XOPEN_SOURCE/_POSIX_C_SOURCE/_GNU_SOURCE/_DEFAULT_SOURCE/CFLAGS in src and Makefile: only main.c:6 (`_POSIX_C_SOURCE 200809L`) and png_out.c:8 (`_XOPEN_SOURCE 700`). The Makefile has no -D flags (line 5: -std=c99 -Wall -Wextra -Wpedantic -Werror plus libpng cflags). Each source is its own translation unit, so the macros do not collide and no redefinition warning arises. The macro affects only the headers seen by png_out.c, no other file. Tester ran native gcc and clang with -Wpedantic: clean (tester evidence, accepted as stated; I ran nothing). derived: _XOPEN_SOURCE 700 on glibc is a superset of POSIX 2008, so visible symbols only grow (XSI), behaviour of the code is not changed.

## Criteria
1-2: tester shows the parent fails only in png_out.c on lstat, HEAD compiles all sources clean with m68k-atari-mint-gcc. Consistent with the diff (read). Not re-run by me.
3: code path unchanged (read); symlink tests named by tester. 4: `#ifndef O_NOFOLLOW` feature test, no compiler-name check (read). 5: no SPEC/tests/scripts change (read).
Tester noted realfiles fails identically on the parent; not part of this ticket.

## Comment accuracy (read, png_out.c ~89-92)
"mintlib has none" is imprecise: per tester, mintlib defines O_NOFOLLOW only under __USE_GNU, so it is undefined for the feature set used here. Not a FAIL (wording only). Recommend the implementer corrects it in a small follow-up (or with T-0008), e.g. "mintlib declares O_NOFOLLOW only under _GNU_SOURCE, so with this feature set the flag is 0". Whether the MiNT kernel honours the flag is unverified (derived/unknown).

## Symlink policy on the Atari target
SPEC.md has no sentence on symlinks, unlink or output-file policy (git grep of symlink/NOFOLLOW/lstat in SPEC.md: no hit). So nothing is violated. The weaker policy: a link planted between unlink and open could be followed; it needs another process writing into the output directory, and plain TOS has no symlinks. derived: acceptable as residual risk, but it should be stated. Recommended wording for the owner to decide (not decided by me), for SPEC section 7: "Output files: an existing symlink at an output name is removed and never followed where the C library defines O_NOFOLLOW (Linux). On the Atari target (mintlib, plain TOS has no symlinks) the flag is not available; a link created by another process between the removal and the open is not detected."

## m68k protection
`git grep -i m68k/mint/cross -- scripts`: no hit. No check.sh stage compiles with m68k-atari-mint-gcc today (the be-env stage uses tests/be/, not src). So this fix is unprotected until T-0008 adds the stage; T-0008 must not be closed before T-0021 is closed, and its stage should compile every src/*.c with the AC-1 command so a regression fails.

## Notes
- The tester's `realfiles` failure is pre-existing and out of scope.
