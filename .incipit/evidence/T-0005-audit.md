# T-0005 audit (auditor)

Spec: SPEC.md AC-6 (damaged or truncated .rsc: message, non-zero exit, no crash or endless loop; corrupted files, timeout, sanitizers). Not run by me; read-only audit.

## Commits (read, git log -- tests/rscgen_broken.py tests/test_broken.py)
- 8a950a3 (T-0002 commit, swept-in early rscgen_broken.py), 91af1ba (T-0002, swept-in early test_broken.py), 1b6bb94 (T-0005, final). Only these three touch the two files; scripts/check.sh stages added only in 1b6bb94.
- `git diff 1b6bb94 -- tests/rscgen_broken.py tests/test_broken.py scripts/check.sh` is empty: the audited files are exactly the tester's final version. Tester verdict (23:00:57Z) predates no later change to them.
- Product changed afterwards (77dd9f1 touched src/); noted, not audited here. Evidence numbers (440 pass / 10 pending) belong to the product state at that time, derived: not re-run by me.

## Findings
1. read: Expected results are independent of product code. rscgen_broken.py builds the valid base from struct.pack with its own layout constants (lines 16-50); it imports only struct/random. test_broken.py imports count_objects only for a base-file sanity assert (line 145). Verdicts come from judge() (lines 105-140) on exit code, stderr, PNG presence only.
2. read: Cases can fail. judge() fails on timeout, rc<0 or >=128, sanitizer text, empty stderr with non-zero exit, PNG with non-zero exit, rc 0 on a reject case. --selftest (lines 207-262) runs 9 stubs (exit0, segv, silent-fail, png-then-fail, exit-139, sanitizer-text, hang, always-fail, skips-everything) and requires FAIL (not merely pending) for 7 of them; also checks determinism, uniqueness, damage differs from base, and docstring coverage in both directions. Checks are real, not hard-coded passes. Note (derived, minor): the selftest samples every 7th case (cs[::7]) for stubs, not all.
3. read: One case per field class (AC 1): every RSHDR offset (hdr-off-*-past-end, lines 85-92), counts (107-112), ob_spec icon and image (115-125), icon width/height/data/mask (128-149), bitblk wb/hl/data (152-166), truncation at every length 0..183 (169-170), odd size, empty file, 200 fuzz cases. Fixed seed FUZZ_SEED=0x52534332, documented in both docstrings; everything else is fixed bytes.
4. read: Option for sanitizer binary: --san and --binary (test_broken.py 265-287); check.sh stage brokensan (line 32). Stub failure shown in evidence file lines 40-70.
5. read: Docstring lists cases with aspects (test_broken.py 27-66), machine-checked by selftest.
6. PENDING / exit 77: read: control and reject cases become PENDING only when stderr contains "not implemented" / "not exported yet" (lines 85, 114-139). A PENDING never counts as PASS; runner exits 77 only if nothing failed. check.sh maps 77 to SKIPPED and sets bad=1 (check.sh lines 17-19), so the overall check exits non-zero: a skipped stage cannot make check.sh green. Hiding risk is limited: real failures (signal, hang, sanitizer, empty stderr, PNG on error, exit 0 without the pending text) are judged before the pending branch and FAIL regardless. Residual risk (derived): a product that wrongly prints "not exported yet" for a case it should reject keeps those cases PENDING; this is bounded by check.sh staying non-green and by the ticket for G_IMAGE export. Acceptable now; the 10 pending cases must become PASS before the final gate (the owner/architect should note this on the G_IMAGE ticket).
7. Scope deviation: read: ticket said "extend tests/rscgen.py"; tester built separate tests/rscgen_broken.py and tests/test_broken.py plus check.sh stages. Ticket also said "add run_tests.py cases"; a separate runner was built instead. Derived: functionally equivalent and arguably cleaner, nothing outside tests/ and check.sh changed; recorded as a note, not a FAIL. Sweeping into T-0002 commits was an artefact of the shared commit tool, content intact.
8. Notes (not FAIL): "safe" modes (overlap, odd widths, fuzz) only require no crash, which is the AC-6 floor. Reject classification of some cases (e.g. bitblk-wb-0 must be refused) is a tester judgement on the spec; it goes with the G_IMAGE ticket.
9. Polarity note: no golden images or bit polarity involved; not applicable.

## Verdict
PASS. No read finding breaks the spec or the evidence.
