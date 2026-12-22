# T-0024 audit (auditor)

Verdict: PASS.

Not run by me: python3, the binaries and the mutant builds are not available in my read-only shell.
All run results (32 pass release, 32 sanitizer, selftest, mutants 1-12 caught, check.sh 39 stages) are the tester's
(.incipit/evidence/T-0024-test.md). I read code and generators and judged whether the checks can fail.

## Scope and state
- read: `git log` shows HEAD = 4a53a8f (the tester's commit); no commit since. `git diff 4a53a8f HEAD --stat` is empty.
- read: `git show --stat 4a53a8f` touches only tests/limits_driver.c, tests/rscgen_limits.py, tests/test_limits.py,
  scripts/check.sh (+4 lines), the evidence and the ticket file. No file under src/ or SPEC.md changed. In scope.

## Judged points
1. Oracle and ability to fail. read: expected sets come from the generator (rscgen_limits.py patterns, free word k, per-byte
   expected_big, rscgen_cicon expected()), never from product output (test_limits.py lines 86-110, 131-142, 149-152).
   judge() (290-318) checks exit class, signal/sanitizer text, exactly one stderr line naming the limit or silent stderr,
   PNG file count, and the multiset of pixel digests; no file names. Selftest (549-613) runs 5 stub binaries and a hang stub
   against every case, and cross-checks the generator's counts with tests/count_objects.py. Mutant list (439-469) covers
   limit off by one, removed, early, cap removed, cap+1, exact table refused, pixel < / +1 / no accumulation, check after allocation.
   Each mutant patch is required to match exactly once (line 492), so a mutant cannot silently stay unapplied.
   Note (derived): the 10000-image cases use only 256 distinct patterns, so order is not checked there; the count and the
   multiset are, which catches the off-by-one in both directions. Order is checked by the free-image (4096 distinct) and cicon cases.
2. Generator bends. read: rscgen_limits.py docstring lines 17-32 names them: rsh_rssize = length & 0xFFFF; object table last
   (end beyond 64 KB, start 4136 below); 256 shared BITBLKs; many_free with no objects; many_big with image data last.
   read: the selftest checks offsets below 64 KB and rssize truncation (582-590). Derived: the product's reader does not read
   rsh_rssize (tester cites src/rsc.c check_table, 32-bit arithmetic); the bends cannot make a limit case pass for the wrong
   reason because the count oracle is the generator's n, cross-checked by an independent counter, and the cases also fail on
   mutants that change the limit only. Shared BITBLKs only repeat patterns; acceptable and stated. A5 is met.
3. Criterion 5c. read: case P4M1-one-2048x2048-refused-mem (208-209), memory bound ASAN max_allocation_size_mb=8 (sanitizer)
   and RLIMIT_DATA 8 MiB (release), lines 266-275. Mutants 10 and 11 (image.c, reserve moved behind malloc) are in the list
   (423-437, 462-468) and must be caught. A 16 MiB request exceeds both bounds, so this is a real proof for the G_IMAGE path.
   It does not cover icon.c:114 or cicon_export.c:154 (the tester says so; I confirm by grep that png_out_reserve is called
   there, but I did not verify it precedes allocation beyond the tester's reading). Criterion 5c speaks of "the refused image" with
   G_IMAGE objects; accepted as met, the gap is a note (below).
4. Criterion 5d overflow. read: mutant 12 patches `px` to `(unsigned)(w * h)` (464-466); through the binary equivalent because sides above 2048
   are refused earlier (tester). Killed by unit case 65536x65536 (test_limits.py 339, tests/limits_driver.c calls the real png_out.c
   png_out_reserve). read: src/png_out.c:154-160 allows w, h up to 0x7FFFFF, so the unit input is legal for the function and
   the 32-bit wrap would give 0 pixels and rc 0 against the expected -1. Meets 5d (the criterion asks for a kill, not a kill through the binary).
5. Criterion 6. read: lines 212-238: cicon chains, cut after normal of entry 2 (sel 2 cut) under L3 and P192, a cut between objects,
   and exact-3 exits 0 silent. Expected order from the generator; first 3 PNGs compared, one message, non-zero, no later PNGs
   (count would differ). Met for PNG_LIMIT and MAX_PIXELS.
6. Unchanged since the verdict: see Scope (no commits since 4a53a8f).
7. check.sh. read: scripts/check.sh lines 13-25: stage() runs the command, any rc other than 0, 3, 77 gives FAIL and bad=1,
   and 77 only skips on a missing binary or tool. The four new stages (limits, limitssan, limitsself, limitsmut) are lines 55-58.
   test_limits.py returns 1 on any failing case (647), selftest (613) and mutants (527). The tester showed the stage failing
   in a scratch copy with a mutated src.
8. docs/test-plan.md has no rows for the four stages; out of scope for this ticket (T-0019).

## Notes (not findings)
- Memory-bound proof covers only G_IMAGE; moved checks in icon.c / cicon_export.c are not killed by any test.
- Unit cases are not stub-tested in the selftest; they are shown to fail by mutant 12 only (enough for the claim made).
- Check stage 77 skip (PIL, compiler, binary missing) would hide the stage in check.sh; this is the project convention.

## Findings
None that break the spec or the evidence.
