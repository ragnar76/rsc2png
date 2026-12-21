# T-0003 independent re-audit (auditor), on tree at 428618d

Verdict: PASS. The existing T-0003-audit.md is left untouched (its hash is in the closed receipt).

## Commits since implementer 7205d67 (read: git log --stat 7205d67^..HEAD)
- 7205d67 implementer: src/png_out.c, png_out.h, outname.c, rsc.c (sprintf -> snprintf), decisions.json.
- 2b5cb11 tester: tests/png_out_driver.c, tests/test_png_out.py, scripts/check.sh (+1 line), evidence.
- 2364dcc tester: test evidence rewritten, ticket file.
- aa5f2b7 tester: evidence restored (only T-0003-test.md changed).
- 7b52b35 auditor evidence + ticket; 428618d close receipt.
All commits carry the same local git author; roles are marked by Incipit-Role trailers. The earlier audit PASS (22:48:48) therefore is the previous auditor run of the same flow, not a foreign write; its commit 7b52b35 contains only the audit evidence and ticket file.

## Evidence consistency (read)
- sha256sum of .incipit/evidence/T-0003-test.md now = 7ff49051...0220 = the hash in the verdict (receipt). 2364dcc changed the file, aa5f2b7 restored the hashed version; no later change. Tester verdict refers to the final evidence.
- sha256sum of T-0003-audit.md now = 6bf600e0...3a43 hash in receipt. Matches.
- `git diff 7205d67 HEAD -- src` is empty: tested code unchanged since the implementer commit; tester and earlier audit refer to the final src state.

## check.sh stage pngout (read: git show 2b5cb11 -- scripts/check.sh)
One added line: `stage pngout 1 python3 -I tests/test_png_out.py`. It only runs the T-0003 tests in the standard check; stage is not gated on build, changes no other stage. Tester area per T-0008 (scripts/); in the spirit of T-0003 evidence "check runs in standard command". Not harmful. Note: the ticket did not name it explicitly (derived, minor scope note, not a finding).

## Spec / criteria (read)
- png_out.c:29-42 is the legacy save_png sequence (RGBA 8 bit, no interlace) with checked create calls, setjmp handler, fflush/fclose check, drop_partial limited to regular files (so /dev/full survives). SPEC 10 adopt-only-the-writer respected; no VLA/printf from legacy.
- outname.c:24-48: stem after last / or \, before last dot; stem must fit; overlong -> message, empty buffer, -1; no type special-casing. Name builder in outname.c instead of png_out.c: acceptable deviation (declared in png_out.h).
- libpng: grep -rl for png.h/png_write/png_create in src lists only src/png_out.c (AC5). grep "ref/" in src and the test files: no hits. No ref code taken.
- Tests (tests/test_png_out.py, read): byte-exact round trip with control, asan/ubsan gcc+clang, nonexistent dir, read-only dir (SKIP as root), /dev/full large+tiny, RLIMIT_FSIZE mid-write partial file, all buffer sizes 0..need-1, all five type families incl. cicon N=1..8,16,24,32 and _sel. Checks can fail (negative control, tester's mutation results). I did not run anything (derived: execution results come from the tester).

## Notes
- fopen follows symlinks and overwrites; export tickets own the policy.
- Project note on bit polarity does not apply: T-0003 handles RGBA only, no golden images.
