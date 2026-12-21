# T-0001 audit

Verdict: PASS

## Checked
- read: `git show --stat 206eb64` changes only src/main.c (192 lines) and the ticket file. Makefile and scripts/ date from 5d9ed4c (project setup), not from this ticket. No scope creep: no .rsc parsing, no PNG or libpng code.
- read: `git diff --stat 206eb64 e5ae92a` lists only .incipit/evidence/T-0001-test.md and .incipit/tasks/T-0001.json. `git diff --stat e5ae92a HEAD` is empty. Code is unchanged since the tester's verdict.
- read: src/main.c matches SPEC section 5 and the ticket. `--help`/`-h` and `--version` go to stdout with rc 0 (l.100-107). Unknown options (including --noswap, --debug, --log) give rc 2 (l.108-109). `-o` without a value (l.87-88, 110-111), no input (l.120), a second input (l.143-144) and a missing file (l.151-158, rc 1) all print to stderr and exit non-zero. `-o` creates nested directories (make_dirs, l.42-64) and reports failure with rc 1 (l.168-171). Without `-o` nothing is created.
- read: no code copied from ref/ or legacy/. legacy/main.c (read l.1-80) is a different style: its own opt_swap/opt_debug/opt_log globals, German output, no option parsing. src/main.c shares nothing with it. No ref/ content appears in src/main.c.
- read: the tester's evidence (.incipit/evidence/T-0001-test.md) covers all 6 criteria with concrete observed return codes. The failing stages `test` and `realfiles` are honestly reported as belonging to later tickets. The binary returns rc 1 with "export not implemented yet", not a fake success. These checks can fail: an rc-0 stub would have been caught by the test stage.

## Notes (not findings)
- derived: `strncmp(a, "-o", 2)` accepts any option starting with `-o` (for example `-output` is read as `-o utput`). This is harmless, and the attached form `-oDIR` is conventional. A later cleanup could tighten it.
- derived: AC 6 "check.sh runs clean" is read by the tester as build, lint, selftest and be-env. The test stage fails until later tickets exist. I accept this because the criteria and the ticket scope exclude parsing and PNG writing.
- Not re-run: I did not build or run anything (read-only role). The build and run claims rest on the tester's evidence.
- Bit polarity and golden images are not part of this ticket.
