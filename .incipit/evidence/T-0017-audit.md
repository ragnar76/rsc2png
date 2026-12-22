# T-0017 audit (auditor)

Limits: I ran nothing (no Hatari, no python3). Run results are taken from the tester evidence (.incipit/evidence/T-0017-test.md) and judged for plausibility against the code; those items are marked tester-claimed.

Commit: 5093ff5 (git log --grep=T-0017, git show --stat). 12 files: tests/be/{starter.c,argsprobe.c,fcopy.c,atari_run.sh,pngset_cmp.py,test_pngset_cmp.py,run_selftest.sh}, scripts/check.sh, docs/test-plan.md, ticket, evidence, decisions.

## Findings
1. Nothing weakened (read): `git diff 56b1646 5093ff5 -- scripts/check.sh docs/test-plan.md tests/be/run_hatari.sh tests/be/endian_probe.c src SPEC.md` shows only two added stage lines in check.sh and two added rows in test-plan.md. run_hatari.sh, endian_probe.c, src/ and SPEC.md are untouched. atari_run.sh calls run_hatari.sh.
2. Pexec command line (read, starter.c:51-56): length n = strlen(args), refused if n > 126, cmd[0]=(char)n, memcpy n+1 bytes into a 256-byte buffer (args is at most 255 chars, so no overflow). Correct Pascal style; 127 (ARGV marker) cannot occur. The argsprobe echo (argc 6 with [exit=0][in.rsc][-o][OUT][second]) is tester-claimed from a real Hatari run, and the code path matches it. Not re-run by me.
3. Comparison (read, pngset_cmp.py): names ignored; Counter (multiset) of sha256 of bytes, or of size plus RGBA with transparent pixels normalised; count check; 8.3 collision prediction on Linux names. A differing pixel changes the key, so it fails in both modes. Unit tests (test_pngset_cmp.py) cover flip, missing, extra, duplicate-content, collision, transparency. Cases assert both rc and text, so they can fail. Note: order is not compared (the ticket says "by content and order"; the criterion text says sorted sha256, so this is accepted, and the limit is stated in the evidence).
4. Criterion 4 (read, run_selftest.sh:36-39, 63-69): mkdir ok / exists is asserted, and the collision case asserts COLLISION plus "COUNT: 2 ... 1 on Atari" with rc != 0. The real Hatari collapse of image_0001/0002 is tester-claimed.
5. Criterion 5 (read): run_selftest.sh and atari_run.sh return 77 for a missing compiler, hatari or python3; run_hatari.sh returns 77 for a missing TOS image. The Schreibtisch/Desktop fallback in run_hatari.sh is from the initial commit 5d9ed4c (git log), not added by T-0017. It is used only if RSC2PNG_TOS is unset and the file exists; on other machines it is simply not found, so the stage SKIPs. Acceptable. Note: be-cmp needs python3 and PIL but has no skip path, so a machine without PIL FAILs, not SKIPs (note, not a violation; the other Python stages behave the same).
6. Criterion 6 (read): atari_run.sh returns 0 only if the last result line is "exit 0"; absent program gives "pexec error -33" and rc 1; non-zero exit gives rc 1. Tests assert rc 1 for both. The "no result file" path (atari_run.sh:25) is code-read only. Risk low: the branch is trivial, and the same case also occurs when Hatari times out (run_hatari.sh ignores timeout's rc, then RESULT.TXT is missing, so rc 1, which is a fail-closed result). Cannot give a false PASS since rm -f RESULT.TXT precedes each run.
7. Files (read, git ls-files tests/be): only .c, .sh, .py; no .img/.tos/.st or other binaries committed.
8. Runtime/flakiness: be-run is about 5 min (nine boots). run_hatari.sh has timeout 300 per boot, so a hang cannot block forever, but a flaky boot would show as FAIL, not a retry. No retry exists; this is a note (cost, not a violation). The fixed VBL count 1500 is a flakiness risk on slow hosts; ATARI_VBLS can raise it.
9. test-plan rows (read): accurate for what the stages do.
10. Honest evidence: no stubs or hard-coded expected results found; the expected args string is a fixed literal of the probe's own known output, which is fine since the input is also fixed.

## Verdict
PASS. All 6 criteria are met by the code; the emulator results are tester-claimed and not re-run by me. Notes: check.sh runtime, no PIL skip for be-cmp, order not compared.
