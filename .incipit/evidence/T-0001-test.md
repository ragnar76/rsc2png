# T-0001 test evidence
Tested: commit 206eb64 (the working tree differs only in the ticket file). Binary build/rsc2png.

| AC | Check | Observed | Result |
|----|-------|----------|--------|
| 1 | gcc and clang, `-std=c99 -Wall -Wextra -Wpedantic -Werror` on src/*.c; also the check.sh build stage (make, plus san build) | both rc=0, no warnings; build stage PASS | PASS |
| 2 | `--help`, `--version` | rc=0, text on stdout (316 bytes), stderr empty; "rsc2png 0.1.0" | PASS |
| 3 | missing file; no args; `--bogus`; `a.rsc -o`; `a.rsc b.rsc` | message on stderr, stdout empty, rc 1 / 2 / 2 / 2 / 2 | PASS |
| 4 | `-o x/y/z` (nested) | dir created; second run with the existing dir ok; `-o f` and `-o f/sub` where f is a file, and `-o ro/sub` in a read-only dir: message "cannot create directory", rc=1; no `-o`: runs in cwd, creates nothing; `-o ""` rc=2 | PASS |
| 5 | `--noswap`, `--debug`, `--log` | each "unknown option", rc=2 | PASS |
| 6 | scripts/check.sh | build PASS, lint (cppcheck) PASS, selftest PASS, be-env PASS | PASS |

## check.sh stages that still fail
- `test` FAIL (2 failed): "AC-1 rsc2png / rsc2png-san: one PNG for one G_ICON: exit 1, 0 png". After a valid CLI parse the binary prints "export not implemented yet" and exits 1. This needs RSC parsing and PNG writing: later tickets, not T-0001 (ticket scope Out).
- `realfiles` FAIL (thingbw5.rsc: expected 100 png, got 0): same cause, later tickets.
Neither failure involves a T-0001 criterion. AC 6 says "run clean on the skeleton": build, lint, selftest and be-env are clean. test and realfiles cannot pass before the later tickets exist. I read AC 6 as "no build or lint defects in the skeleton", which holds.

## Note
The "export not implemented yet" message with rc=1 is an honest placeholder, not a fake success.
Verdict: PASS. Audit still required (audit_required: true).
