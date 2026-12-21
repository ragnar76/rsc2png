# T-0005 audit (auditor)

Verdict: PASS.

## Commits (read)
- `git log --grep=T-0005`: one commit, 1b6bb94 (2026-12-22 00:00:55 +0100 = 23:00:55Z), touching evidence, scripts/check.sh, tests/rscgen_broken.py, tests/test_broken.py. The tester verdict is at 23:00:57Z, after it.
- `git log --follow -- tests/test_broken.py`: 91af1ba (T-0002, carried the half-finished file) and 1b6bb94 (final).
- `git diff 1b6bb94 --stat -- tests scripts`: empty. Working tree equals the committed state; nothing changed after the tester's verdict. The tester evidence (line 4) discloses the sweep into 91af1ba.
- No product code (src/) touched by T-0005 (read, commit stat).

## Honesty of the checks (read)
- tests/test_broken.py `judge()` (l.105-140): timeout, signal (rc<0 or >=128), sanitizer text, empty stderr on non-zero exit, PNG with non-zero exit, exit 0 for a reject case are all FAIL. The check can fail.
- Selftest (l.194-262) runs 9 stub binaries (exit0, SIGSEGV, exit 139, silent fail, PNG then fail, hang, sanitizer text, ...) and demands failures. AC-4 shown. Docstring coverage is checked both ways by the selftest (AC-5).
- Deterministic: fixed FUZZ_SEED 0x52534332 in rscgen_broken.py l.17, named in the docstring; the selftest compares two generations (AC-1).
- Every field class of AC-1 has a reject case in rscgen_broken.py (all 9 RSHDR offsets, counts, ob_spec, icon w/h/data/mask, bitblk wb/hl/data).
- `--san` and `--binary` options exist (l.272-286) (AC-3).

## Notes (not failures)
- 10 cases (control plus 9 bitblk cases) are PENDING against the product because G_IMAGE export is missing; the runner exits 77 and check.sh treats that as SKIPPED. PENDING is not PASS, which is honest. The ticket's AC-2 is fully proven only once the image export exists; the pending cases should be re-run after it (derived).
- Some cases are mode "safe" (overlaps, odd sizes, fuzz): they only demand no crash, and non-empty stderr on non-zero exit. This is a deliberate relaxation for arguably readable files and is documented; AC-1 classes all also have reject cases.
- I did not run anything; the pass counts are the tester's output (derived from the evidence file).
