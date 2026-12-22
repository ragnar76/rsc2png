# T-0034 audit (auditor)

Verdict: PASS. Read only; nothing was built or run. Labels: read = seen in file/git, derived = concluded.

## Commits and scope
- read: `git log --grep=T-0034`: work commit 0b99ace, verdict commit ba45df4 (only the ticket json).
- read: `git diff --stat 04607cc HEAD -- src SPEC.md` is empty: src/ and SPEC.md untouched.
- read: `git show 0b99ace -- scripts/check.sh docs/test-plan.md`: check.sh gets four added lines
  (chain, chainsan, chainself, chainmut), no line removed or changed; test-plan.md gets one added row.
  Other files: tests/test_chain.py (new), count_objects.py, test_cicon.py, cicon_model.py: all in scope (A1, criterion 3).

## (1) F1 text
- read: src/main.c:319-321 prints `rsc2png: '%s': no PNG written, nothing exportable` only when `rc == 0 && png_out_written() == 0`.
  tests/test_chain.py:63 F1 has the same text, `{F}` replaced by the real input path (judge, line 309). Match.
- read: cases f1-count0-alone/twice (exit 1, one line, 0 PNG), f1-count0-with-mono and f1-mono-then-count0 (exit 0, empty stderr, PNG pixel-exact),
  defect-only cases (9 planes, defective icon/image) expect exactly the defect line and no F1 line. Object-less/empty keep old texts.

## (2) F3 and circularity
- read: oracle() (test_chain.py:102-122) derives the PNG set from generator objects only (Entry.valid, planes, expected grids), applying
  the spec rule (first valid entry of a plane count exported, repeat skipped, invalid does not reserve, set per object). It never reads
  product output or count_png. It encodes the spec rule, as an oracle must; it does not use the product's logic or code.
- read: independent guard against the oracle and the cases sharing one mistake: each case carries literal message tuples (spec_lines), literal PNG count n
  and literal exit code; the selftest (lines 515-527) requires oracle lines == literal lines and len(png) == n, and checks the exit-code rule separately.
  Message texts are checked against a literal string (546-548). Verdict on circularity: no circularity with the product; only residual same-author
  risk between spec reading and oracle, reduced by the literals. count_png is used only as cross-check (539-544).
- read: mk_entry gives a repeat other grids than the first; selftest (529-535) proves for planes 1..8 that normal and _sel differ, so an overwrite
  is pixel-visible. Entry numbers 1-based (enumerate(...,1) and k+1 in product). [17,1] and [33,1,1] present (lines 201-202); two objects [4],[4]
  (rc 0, no message) present; [4,4] with sel in both (f3-4-4-sel: 2 PNGs, no second _sel) present; [9,4]; [4,8,4,8] with messages for entries 3 and 4.
- read: twins compare [4,4]/[4], [4,8,4,8]/[4,8], [9,4,4]/[9,4] (A2a reading, same chain depth). Twin check requires readable PNGs with oracle names.

## (3) Over-8 text
- read: src/cicon.c:260 `colour icon object %u: entry %lu has %u planes (1 to 8 are supported), ` equals OVER8_MSG; test_cicon.py now compares the stderr
  line list exactly (judge, lines 322-326 of the diff). size-outside cases stay loose: read, their message differs (not within criterion 3). Model prints
  the same text with entry j+1.

## (4) A1 count_png
- read diff: repeats are `continue`d before valid/sel are incremented, so repeated entry and its _sel are not counted; dup still reported; invalid does not reserve.
- derived (by hand, generator layout): [4sel,4,8] -> valid entries 4 and 8 = 3 PNG (4, 4_sel, 8): total 3 ok. [4,4sel] -> 1 ok. [8sel x3] -> 2 ok.
  [9,4,4] -> 1 ok. [17,1] -> 1 ok. two objects [4],[4] -> 2 ok. cyclic next_res case total 1 ok.
- read: CountError rule unchanged (diff shows only the _chain counting). check_real.py:126 and 193 use count_png: realfiles expects count equal on real files;
  derived: no change unless a real file has a repeated plane count; the tester cites T-0033 evidence that none has. Not run by me (unverified).

## (5) L1
- read: limit builds go to tempfile.mkdtemp, removed in finally (lines 587-601); mutants also in mkdtemp with rmtree. Tree not touched.
- read: product message text (src/png_out.c:126) fits the regex used; `export_all` loop condition `!png_out_refused()` (main.c:295) is what mutant 8 removes.
- 50 objects instead of a 50-entry chain: acceptable, a chain has max 8 distinct plane counts and a repeat is skipped (derived); plus l1-8-depths-limit2.

## (6) Mutants
- read: anchors checked in src: cicon_export.c:181, 198-199, 211-212, 214-215 and main.c:295, 319-320 match once each (the harness fails with PATCH-NOT-APPLIED
  otherwise, line 441-442). Control run on unmutated copy required to pass. Scratch dir deleted in finally.
- Mutant 4 reading (png_out_written()==0 -> r.nitems==0) is reasonable: the item-count variant would stay silent for a lone count-0 icon, caught by 2 cases.
- Thin coverage (mutant 2: 2 cases, 4: 2, 8: 1) is adequate: each is a single-point bug with a dedicated case; derived, not run.

## (7) Stubs, scope
- read: STUBS (lines 492-500) incl. png-then-fail; twin judge requires readable PNGs with expected names (327-341); timeout 10 s (line 58, 271).
- read: sanitizer mode missing binary returns 77 (line 580-582), chain stage via check.sh with `$b` guard; no silent fallback. No path to rsrc/ or pal/ in the file.
- read: evidence gives one-line differences to T-0024, T-0031, T-0015.

## (8) Runtime
- Tester states 27 stages, about 4 min; derived: test_chain itself 0.5 s plus mutants (compiles); acceptable. Not run by me.

## (9) Follow-ups
- read: check_real.py:200-206 a PNG count differing from the oracle with exit 0 is only `INFO ... (not a failure)`, "differ (info only)" line 244: weakness (a) is real.
- read: check_real.py:385-391 main_selftest returns 0 with "e2e stub proofs skipped" when the sanitizer binary is missing, no exit 77: weakness (b) is real.
- View: one small ticket for tests/check_real.py (both items), priority P3 (after T-0035); (a) is the more useful as it would have caught a miscount on real files.
  Note when doing (a): the A1 rule 'CountError means no expectation' must stay.

## Not verifiable without running
Test results (42/38 pass, mutant catch numbers, stub 42/42, 27 stages), count_objects selftest 30 cases, realfiles still green, test_cicon.py 150 pass,
and timing. Polarity-dependent golden images are not part of this ticket (the generator grids are the oracle).

## Notes (not findings)
- test_chain.py `cases()` has an empty comment "twins (byte compare)" before return (cosmetic); `tw = [(n,a,b) ...]` in mutants() is a no-op copy.
