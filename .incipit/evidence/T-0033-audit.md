# T-0033 audit (auditor)

Basis: commit 57d0037 (git show 57d0037 -- src/cicon_export.c: read). `git diff 57d0037 --stat -- src SPEC.md tests scripts` is empty: read, nothing changed since the tester's verdict. I built and ran nothing.

## Findings

1. Criteria 1-6 against the code (read, src/cicon_export.c:174-224).
   - Message text equals the ticket text and the P-0014 wording in SPEC.md section 5 line 54 (SPEC names object index and entry number; the ticket fixes the exact text). Entry number is `k + 1`, 1-based like the existing 9-planes message. Object index is `x->it->index`. Plane count printed decimal. read.
   - Skipped entry: `continue` before export_entry, so no PNG (normal or _sel) and no png_out_reserve; rc = -1 gives non-zero exit. read.
   - Invalid entries (`!valid`) are skipped before plane_repeat, so they reserve nothing. read.
   - `seen` is a local `unsigned` in cicon_export: per object, fixed storage, no allocation, no arithmetic on file values. read.
   - File names unchanged (export_entry untouched). read (diff shows no change there).
2. Spec conformance, including the unnamed cases: SPEC says "second and every later entry ... earlier VALID entry", invalid entries do not reserve, other entries and objects still exported. All matched. read.
3. Guard order: cicon.c:125 `e->valid = planes >= 1 && planes <= CICON_MAX_PLANES`, cicon.c:257 uses valid. So valid==1 implies planes 1..8 when plane_repeat runs. read. The 17/33 bit collision is therefore unreachable in the product. derived (from the guard order).
4. Refusal behaviour: `if (export_entry(...) != 0) { rc = -1; break; }` is unchanged (diff context). A skipped duplicate does not call export_entry, so a later limit refusal still produces its single message and ends the loop. read (code); the tester's PNG_LIMIT=2 / MAX_PIXELS traces agree (tester evidence, not re-run by me).
5. T-0032 F1 interplay: the `c.defects` rc assignment is untouched; a chain such as [4,4] gives one repeat message and rc -1 and no 'nothing exportable' message (tester's observation; I did not run it). By code, plane_repeat writes exactly one line per skipped entry and nothing else.
6. Hygiene: function is 14 lines, no TODO/stub, no ref/ or legacy/ code in the diff, no new dependency (only cicon_export.c changed). read.
7. Scope: only src/cicon_export.c plus ticket/decision files. read (git show --stat style check via diff above).

## Question 2: "content of its PNG equals the single-entry case"
Literal wording is not met for [4,8,4,8] versus single(4): the tester found a size difference (16x16 vs 16x4). I judge the intent met. The generator (tests/rscgen_cicon.py) sizes the chain by its deepest entry, so the entry data are different input; the product output for the 4-bit entry is byte-identical to the chain [4,8] without the duplicate and [4,4] equals single(4) (tester evidence; not re-run by me). In the format all entries of a chain share the CICONBLK width/height (derived from the format as the ticket states; SPEC.md says nothing about a per-entry image size). So it is a generator property, not a product defect. Recommendation: the architect should reword criterion 2 to "the PNG of the first entry equals the PNG of the same chain without the repeated entries". Note only, not a FAIL.

## Question 3: `1u << (planes & 15u)`
Correct (shift count < 16, no UB) and harmless since planes is 1..8. Style: the mask is slightly misleading, because it suggests planes can exceed 15 and it does make 17/33 alias 1 if the guard is ever removed. A plain `1u << planes` under the guard, or an explicit `planes - 1`, with the comment, would state the contract better. Note only.

## Notes
- Docs: docs/ has research notes on colour icons and a test-plan, but no user doc for colour icon export (mono-icon-export.md covers mono only). A colour icon export doc is due at some point (note only). docs/test-plan.md: I did not check that a row for the repeat criterion exists; T-0034 should add it.
- Test coverage: no permanent test exists yet; the evidence rests on scratch tests of the tester (non-reproducible for me). T-0034 must contain: [4,8,4,8] with sel (set 4,8; messages entry 3 and 4; rc 1); [4,4], [4,4,4], [1..8,1..8]; [4 nosel, 4 sel] (no _sel PNG); [9,4,4], [0 planes,4,4], [4,9,4]; and mandatory [17 planes,1] and [33 planes,1,1] (the only cases that catch the "record invalid entries" mutant; 9-plane cases do not); two objects [4],[4] (rc 0, no message); [4,4] alone (one stderr line); byte compare first entry with the chain without the duplicate; limit cases (PNG_LIMIT/MAX_PIXELS) as scratch builds if the harness allows.
- Not verifiable without running: build warnings (gcc, clang, m68k), scripts/check.sh 23/23, ASan/UBSan stages, mutant results, byte comparisons. These rest on the tester's evidence.

## Verdict
PASS. No read finding breaks the spec or the evidence.
