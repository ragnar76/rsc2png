# T-0027 audit (auditor)

Verdict: PASS. Nothing was run; judged by reading and read-only git.

## Scope (read)
- `git show --stat 91aca92`: only src/palette.c (+179), src/palette.h (+4), .incipit/tasks/T-0027.json. No SPEC/tests/scripts.
- `git diff 91aca92 -- src/palette.c src/palette.h`: empty, so src is unchanged since the tester's verdict. The tester's evidence was committed after (d286409).
- `git ls-files` for *.pal: empty. No file from ref/ or legacy/ is touched by the commit.

## Criteria
1. Start condition (read): P-0009 text is in SPEC section 5 ("Palette for colour icons") and section 11. The note has no label "CONFIRMED" on the Tables section; findings 1 and 4 carry [confirmed] (note lines 13, 16, 36-41). The architect accepted this in A1(d). I agree it is not a weakening: the condition exists to stop values from being taken unchecked, and the tester checked all 1536 values against three independent sources (dump column, round-half-up of raw, binary .pal) with 0 mismatches (evidence lines 12-15). Note line 41 itself says only "spot-checked", so the full-column confirmation rests on the tester's run (derived from the evidence, not re-run by me).
2. Tables (read): `static const unsigned char pal_gem[256][3]`, `pal_nvdi` (palette.c:20 ff.); no fopen/malloc (the file has only `#include "palette.h"`). Comparison: tester ran an own program, command and result given in the evidence (0 mismatches). Not independently reproduced by me.
3. Lookup (read, palette.c:166-179): `pen >= 256u` returns 1 first; `pal_table(id)` compares the enum against PAL_GEM and PAL_NVDI and returns 0 otherwise, so there is no index by enum and no cast; rgb written only after both checks; returns 0. Byte indexing, no struct overlay. Matches the contract. The tester's sentinel run (evidence line 21) supports it.
4. Provenance (read, palette.c:1-17): owner-supplied gem.pal/nvdi.pal, origin and licence undetermined per SPEC section 11, the FreeMiNT/XaAES assumption marked unverified, nvdi 60/248 open question recorded, pixel-to-pen mapping "not decided here (open in SPEC.md section 11)". Consistent with SPEC lines 126, 128, 129. The header does not mention "owner confirm before public release", which is in SPEC only; a note, not a finding.
5. Function sizes: pal_table 8 lines, palette_lookup 14 lines; no branch explosion. Tester reports cppcheck 0 'Limiting analysis of branches', gcc/clang/m68k clean (not re-run by me).

## Questions of the handover
- Ties (derived from evidence lines 16): 9 values with raw 500 (127.5) are embedded as 128, equal to the dump. A1(b) "no tie case occurs" is a false statement in the ticket text. It does not matter for criteria 1-5: criterion 2 and A1(b)/(c) say the table and the dump win, and the embedded values equal both. The clause is harmless but wrong; recommend an architect comment or amendment so nobody "fixes" the 9 values.
- Rounding rule naming (read): SPEC.md has no mention of rounding (grep "round" in SPEC.md: 0 hits). The note names "round(v x 255 / 1000)" (line 41) without the tie direction; only palette.c line 6-7 says "half up". So the rule with the tie direction is in the code comment only, not in SPEC section 11 or the note. Not a FAIL (the criteria require equality with the table; SPEC section 5 says values come from the note/dump), but recommended: add to the research note (or SPEC section 11) the wording "values are round-half-up of v*255/1000; the 9 tie values (raw 500 in gem) are 128, as in the dump".
- Permanent comparison test: none exists (read: task_list). T-0009 is generators for colour icons, T-0028 is the palette option CLI test; neither covers a table-vs-dump comparison. Recommend a new tester ticket (as the tester suggested): tests/ check of all 2 x 256 x 3 values vs. docs/research/palettes-8plane-dump.txt plus the lookup contract. A1(b) "the tester compares" is met once-off only by the tester's evidence, which is not reproducible from the repository (scratch program in /tmp).
- Unused function: cppcheck unusedFunction is a style note; the tester reports it is not a lint failure (check.sh result unchanged vs parent). Unused until T-0011. Not verified by me.

## Findings
None blocking. Notes: (1) A1(b) tie statement false; (2) rounding tie rule documented only in palette.c; (3) no repository test for the tables; (4) the criteria-1 label question is a process note, accepted.

## Could not verify without running
Compile/lint results, check.sh result, the 0-mismatch comparison, and the sentinel run: taken from the tester's evidence. I read the code structure myself but did not re-compare the 1536 values.
