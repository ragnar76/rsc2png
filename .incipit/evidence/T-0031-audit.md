# T-0031 audit (auditor)

Verdict: PASS. Nothing was run (read-only shell); claims below are marked read or derived.

## Commits and scope
- read: `git log --stat --grep=T-0031`: 9437503 touches only .incipit/evidence/T-0031-test.md, .incipit/tasks/T-0031.json, scripts/check.sh (+3 lines), tests/test_cparse.py (new). a50ba38 only the ticket file. src/ and SPEC.md are not touched.
- read: `git show --stat 723db92` (T-0032) touches main.c, png_out.*, cicon_export.c, tickets, decisions.json; not src/cicon.c.
- read: `git diff 161576a HEAD -- scripts/check.sh` shows only added lines: cparse, cparsesan, cparsemut (plus realmut/realself from other tickets, not T-0031). No stage removed or weakened.

## Stage name consistency (cparsemut)
- read: scripts/check.sh lines 46-48: `stage cparse "$b" python3 -I tests/test_cparse.py`, `stage cparsesan "$b" ... --san`, `stage cparsemut 1 python3 -I tests/test_cparse.py --selftest`. Same format as ciconself/ciconsan; name is 9 chars, fits the %-9s column.
- read: grep for "cparse" in the whole tree (excl. .git, tasks): no `cparseself` remains in check.sh, tests/ or scripts/. The only mention of the old name is the tester's own evidence line 34 (history of the rename). The test's flag is `--selftest` (test_cparse.py lines 5, 488, 502), and check.sh passes exactly that: the command is unchanged by the rename, so the stage runs. No typo found.
- read: docs/test-plan.md has no cparse entry (grep). Not a criterion; note: the plan should list the stage.
- derived: the rename changes only the label, so the earlier full run (23 passed) still holds for the command; not re-run by me.

## Criteria
1. read: driver (228 lines) vs test: all 111 driver cases are present with identical names/parameters (valid-*, chain-*, size-*, defect-alone/chain-*, cut-entry, planes-field, truncation x2, cap-*, table-/rssize-/spec-/size-WxH, count-*, count-0-safe, cycle-*). 111 + 8 new = 119. Expected listing is computed in `expect()` from rscgen_cicon entry_off and mono_len: data = entry_off+22, len planes*m, mask follows, selected data+mask after it (22-byte entry header, as in the research layout); never from product output. 10 s timeout on every call (line 52); timeout gives rc None, san_bad true, FAIL.
   Small differences from the driver: cap-257/300 and cycle-consistent are stronger/weaker in places (cap now also asserts "object 1/skipped/nothing listed"; cycle-consistent asserts safe + entries only, as the criterion says). Fine.
2. read: plain and `--san` use build/rsc2png or build/rsc2png-san (line 506), same path as test_cicon.py:589; the Makefile builds the san binary (grep). Missing binary: prints and exits 77, which check.sh shows as SKIPPED (explicit, no silent fallback). Detection: rc<0, rc>127, "Sanitizer", "runtime error" in stderr. Selftest mutant builds add -fno-sanitize-recover=all.
3. read: L2 short files (keep 0,24,50,70, count 0xFFFFFFFF), count-larger-than-data-3-of-1, count-above-256 (257 entries, message "too large"/"skipped", object skipped), last-entry-one-byte-short, last-entry-whole-file-valid are present. Cycles with consistent count asserted only as safe plus correct entries.
4. read: stages as above; test imports only tests/rscgen_cicon.py and src/; no rsrc/ or pal/ (grep of the file shows none).
5. read: 9 mutants, each applied to a copy of src/ in tempfile.mkdtemp (line 446), removed in finally (rmtree, line 482); the tree is never edited. A mutation text that is not found exactly once fails the selftest (line 422), so a stale anchor cannot silently pass. I compared the anchors with src/cicon.c lines 97, 99, 109, 125-128, 145, 149-151: they match. A mutant that is not caught fails the selftest, so the selftest can fail. The unmutated build must pass 119/119.
   Coverage judgement (derived): the bounds mutants are caught by 2 cases and the count-bound mutant by 1. That is adequate for the criterion (4 required, 9 shown), because the mutant binaries are ASan/UBSan builds: an out-of-bounds read at the truncation positions surfaces as sanitizer text and fails. Only the truncation cases reach those branches, so a few more targeted short-file cases would make it sturdier. Note, not a FAIL.
6. read: the stubs (exit 0, SIGSEGV, sanitizer text, sleep with 1 s timeout) must each fail at least 100 cases and all 33 valid-* cases (line 467). The one case that passes with an exit-0 stub, truncation-all-no-crash, asserts only no crash; it is by design (the sibling case truncation-in-record-nonzero-with-message does catch the stub). Acceptable.
7. read: the one-line scope differences are in the test docstring (lines 21-25) and in the evidence section 7. Depends only on the generator (T-0009) and --list-objects (T-0010).
8. read: no absolute paths in the test (the driver's hard-coded path was not carried over); temp dirs via TemporaryDirectory/mkdtemp and cleaned; the test is deterministic (fixed generator inputs); threads only parallelise independent runs.

## Not verifiable without running
- the 119/119 plain and san results, the mutant failing-case counts (64, 64, 2, 2, 5, 1, 21, 4, 20), the 72 s selftest runtime and the 23-stage total; I rely on the tester's evidence for these (derived trust, not checked).
- that the renamed stage actually passes inside check.sh (command identical, so expected).

## Notes (not FAIL)
- docs/test-plan.md does not mention cparse/cparsesan/cparsemut.
- Weak bounds mutant coverage as above.
