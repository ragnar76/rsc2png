# T-0004 audit (auditor)

Verdict: PASS. Spec: SPEC.md#3. Tester evidence: .incipit/evidence/T-0004-test.md.

## Commits (read: git log, git show --stat, git diff 0eedc21 d3e1647 -- src tests scripts)
- 0eedc21 implementer: src/main.c, src/rsc.c, src/rsc.h (only these).
- d3e1647 tester: tests/test_reader.py + evidence.
- Since the implementer commit, src/ and scripts/ are unchanged; only tests/test_reader.py was added. The tester tested the same src as audited.

## Findings
1. read: Spec conformance. src/rsc.c:71-97 header word order matches docs/research/core-format.md (confirmed there against gemlib and byte probes): nstring is word 15, nimages word 16. The legacy swap is NOT repeated (rsc.c:94 comment "gemlib order").
2. read: Overflow-safe ranges. range_ok (rsc.c:28-40) tests count > ULONG_MAX/unit before multiplying and compares against size - off. validate_header (rsc.c:116-129) covers object, tedinfo, iconblk, bitblk, trindex, frimg (offset+count*unit), frstr, string, imdata (offset <= size) and the file size (>= 36, rsc_open). Messages name the field. ob_spec of G_ICON/G_IMAGE is range-checked (rsc.c:151-158).
3. read: Byte accessors only (rsc.h:21-30); buffer is unsigned char *. grep for "legacy" in src/ gives nothing. No ref/ code: the code is independent and only cites format facts from the researcher's note.
4. read: Allocations bounded and commented (rsc.c:13-15, 59, 131-133). nobs <= size/24 follows from the object table check, since the table must start at or after byte 36 and lie in the file.
5. read: Scope. No pixel decoding, no CICON chain parsing, no PNG output. main.c adds only open, list, the zero-object error and the RSC2PNG_LIST debug hook (the hook is documented as a test aid; harmless).
6. read: Tests can fail. The tester showed 16 FAIL with the range check disabled (test evidence, "Test proves it can fail"). Assertions in test_reader.py exercise exit code, stderr field names and sanitizer output; I saw no skipped checks or hard-coded pass.
7. derived: ICONBLK size is taken as 34 (rsc.h:17), a lenient bound; the research left 34 vs 36 open. This only makes the check slightly looser by 2 bytes at the end of the file. It is a note for the decoding tickets, not a violation.
8. derived: CICON ob_spec is not range-checked here (it is an index into the CICON block); this belongs to the CICON ticket and is outside T-0004's scope.

## tests/test_reader.py not wired into scripts/check.sh
read: grep for "test_reader" in scripts/check.sh and docs/test-plan.md finds nothing. For T-0004 this does not change the verdict: the criteria are acceptance checks that the tester ran and recorded, and the existing run_tests.py truncation cases (named in AC 4) are in check.sh. It is a regression gap: later tickets could break the reader without check.sh noticing. Recommendation: architect/implementer add a stage to check.sh and a line in docs/test-plan.md (outside tester and auditor write paths). Note, not a FAIL.

## Not judged
Golden images and bit polarity: not relevant, no pixel output in this ticket. check.sh failures (AC-1 PNG, realfiles) belong to later tickets, as the tester states.
