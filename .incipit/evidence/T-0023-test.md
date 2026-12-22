# T-0023 test evidence (tester, build order)

State tested: HEAD 866de22 plus working-tree change of tests/test_freeimage.py (committed with this evidence). src/, SPEC.md, docs/ untouched.
Run results are the tester's: auditor and security cannot run python3.

## AC-1 crafted file, documented layout - PASS
Case added to tests/test_freeimage.py (comment block "T-0023" documents the byte layout). Generator: g.build([], 3 free images), then header words w1..w3 patched to 36, 2, 1 (they are 0 and unused in a file without objects, TEDINFO, ICONBLK; counts stay 0), table entry 1 set to pointer 0. The 14 bytes at offset 0 decode as BITBLK pdata=36 (inside the file), wb=2, hl=1. A generator check asserts exactly this (pdata 36, wb 2, hl 1, pdata+wb*hl <= file size, entry == 0) and passes. The file passes the header checks (rsc_open accepted it: k=0 and k=2 exported).
Pointer 10 was considered and rejected: its 14 bytes include rsh_imdata and rsh_frimg (real offsets), so wb*hl would lie beyond the file; documented in the test comment. Offset 0 is the only workable one.

## AC-2 expected result, release and sanitizer - PASS
Command: python3 -I tests/test_freeimage.py (runs build/rsc2png and build/rsc2png-san).
Expected and observed on both binaries: exit 1, a message on stderr, exactly t_0_freeimage.png and t_2_freeimage.png (no PNG for k=1, gap in k), both pixel-exact against the oracle. Names are not 8.3-dependent beyond the k gap rule (the test is host-Linux only, as the suite states).
Whole script: exit 0, 81 PASS lines, "all passed". Both new case lines PASS on rsc2png and on rsc2png-san. python3 -I tests/test_freeimage.py --selftest: suite fails against both stub binaries (PASS).

## AC-3 mutation proof - PASS
Scratch copy of src/ in the session scratchpad; freeimage.c:54 changed from `if (off < RSC_HDR_SIZE || !rsc_range_ok(...` to `if (!rsc_range_ok(...`; built with gcc -std=c99 -O1 plus libpng flags; run: python3 -I tests/test_freeimage.py --binary <mutant>.
Result: generator check PASS, case FAIL: "exit 0 ['t_0_freeimage.png', 't_1_freeimage.png', 't_2_freeimage.png'] b''" (a PNG for k=1 appears, no message); script exit 1, "1 failed". Unmutated binaries: PASS. Scratch copy deleted (verified missing).

## AC-4 no src/SPEC change, runs in check.sh freeimage stage - PASS
git status: only tests/test_freeimage.py (and the ticket file) changed. check.sh line `stage freeimage "$b" python3 -I tests/test_freeimage.py` runs this script; a failing case gives exit 1 (shown by the mutant run), which check.sh reports as FAIL. The case uses content (pixel compare) and exact name sets under the k gap rule only. The freeimage stage command itself was run directly: exit 0. The full scripts/check.sh (about 11 min) was not run; no other stage depends on this change.

Verdict: PASS. Audit is required (audit_required), so the ticket stays accepted.
