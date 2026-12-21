# T-0006 independent audit (recheck), auditor

Not relying on the earlier audit PASS (23:04:41). Everything below was read or run by me.

## Which code, which tests
- read: `git log -- src tests docs` : src/ was touched for this ticket only by 77dd9f1 (icon.c/h, main.c, png_out.c, rsc.c/h). `git diff 77dd9f1 HEAD --stat -- src` is empty: src/ at HEAD is the implementer's code, and the tester (HEAD 967155c per evidence) tested that same code. Tested code == audited code.
- read: tests/ commits since 77dd9f1: 985aae6 (tester: test_icon.py new version), 7c1b7d1 (restore 201-line test_icon.py after a mistaken overwrite). HEAD test_icon.py is the 201-line version (22 checks x 2 binaries as in the test evidence). The restore commit message says the 985aae6 content was overwritten by mistake; the file I read (limits + symlinks, 201 lines) matches the evidence description. No test weakened that I can see: expected values come from tests/rscgen.py (independent), compared via pngcmp.
- read: no reference to `ref/` in src/ or Makefile; `git log -- ref` is empty (ref/ not part of history). No code taken from ref/.
- read (finding, minor): untracked `tests/test_icon_more.py` exists (not committed, not in the tester's evidence, not run by check.sh as far as the evidence says). It is not part of the evidence for this ticket and I did not rely on it.

## Spec conformance (SPEC section 5, P-0004/P-0005, applied in dfde558)
- read icon.c: put_pixel: mask 0 -> (255,255,255,0); mask 1 data 1 -> (0,0,0,255); mask 1 data 0 -> (255,255,255,255). MSB first (bit_at). w = ib_wicon, h = ib_hicon (icon_size), stride ((w+15)/16)*2; ob_width/ob_height/xicon/yicon/ib_char/ptext never read (only IB_PMASK, IB_PDATA, IB_WICON, IB_HICON offsets). Matches both spec paragraphs, padding bits not output (loop x < w).
- read: w/h 0 or > 2048 -> message, -1 -> main sets exit 1; other objects still exported (export_all continues). Matches spec "message and non-zero exit".
- read: range_ok(size, spec, 1, 34) before any field read; pdata and pmask each range_ok(size, off, stride*h, 1), stride*h <= 256*2048, unsigned long; malloc w*h*4 <= 16 MiB after the limit check. Criterion 6 met (34 vs 36: the research note value 34 is what is checked; a 36-byte record needs no extra field).
- read: no host-endian dependence: rsc_be16/rsc_be32 and byte indexing only (criterion 4 by inspection).
- Criterion 3 (count): not re-run by me (no shell for running). Tester evidence: 33/33 rsrc files. Accepted as the tester's evidence, `derived` for me.
- Polarity: applied in SPEC lines 54/55; tests use the SPEC rule, no golden images from real software are used in this ticket's tests. Residual: ticket A1 said "pending owner confirmation"; the spec is now applied, so no objection.

## Skip of G_IMAGE / G_CICON with exit 0
- read main.c export_item: other types print "type N is not exported yet, skipped" on stderr and return 0, so the exit code is 0 for a file with G_IMAGE only. Ticket scope says Out: G_IMAGE, colour icons, free images. SPEC says unsupported content must not silently succeed? I did not find such a rule for the interim state; this is a deliberate interim behaviour with a visible note, and the later tickets (T-0007 etc.) replace it. Judgement: acceptable for this ticket, but it is a state in which a file with only G_IMAGE exits 0 without output (a note, not a FAIL); the stages `test`/`realfiles` fail on those files by design, so the skip cannot hide missing output in check.sh.

## Symlink / O_NOFOLLOW policy (criterion 7)
- read png_out.c open_output: lstat; if symlink then unlink (the link only); open O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW; fdopen. O_NOFOLLOW defaults to 0 if undefined (fallback leaves only the unlink step, which then has a race; derived, platform is Linux). The criterion allows "remove-then-create". Criterion literal: "a pre-existing symlink is not followed": met. Tests (test_icon.py symlinks()): link to existing file, dangling link, link to directory, existing regular file; victim unchanged, ghost not created. The tests can fail: they check the victim bytes, absence of ghost, islink false.
- Weak assertion (note): case 3 accepts exit 0 or 1 for the link-to-directory case; it checks only that the directory stays empty. Acceptable because the unlink removes the link, so exit 0 is the actual behaviour; a tighter check would be better.
- Hard link: read open_output: a hard link at the target name is opened with O_TRUNC on the same inode, so the other name's content is overwritten. The earlier audit called this a note. My judgement: criterion 7 names symlinks only, the policy text in docs/mono-icon-export.md says "symlink" only and "An existing regular file is overwritten"; a hard link is an existing regular file, so write-through is the documented overwrite behaviour. It is not a defect against the criterion. It is, however, untested and not mentioned in the docs (test_icon.py line 182 has a comment `hard link ... documented only: no check`, but the docs do not document it: read, docs/mono-icon-export.md lines 19-24). Recommendation, not FAIL: add one sentence to the docs, or write to a temporary name and rename (which would also make partial output atomic).
- Also derived: drop_partial() after a failed write removes a regular file at the path (intended for partial output).

## RSC2PNG_LIST removal
- read: `grep RSC2PNG_LIST` over the tree: no hit in src/; docs/mono-icon-export.md line 29 mentions it only as removed; tests/test_reader.py no hit (switched to `--list-objects` in a153843). The only other hit is the untracked tests/test_icon_more.py (a check that the env var no longer has an effect, which is correct use). Hidden option `--list-objects` is not in usage() (main.c lines 22-29): read. Criterion 7 second sentence met.

## docs/mono-icon-export.md
- read: committed in 4868c90 (an architect commit "Amend T-0007" that carried the file), not uncommitted. Content accurate against icon.c, png_out.c, main.c (limits, stride, order of checks, policy, hidden option, skip note). Scope note: docs paths are not the implementer's; it arrived under another ticket's commit message (process note, not a code finding).

## Scope
- 77dd9f1 stat: icon.c/h new, main.c (icon dispatch, --list-objects, hook removal), png_out.c (open_output), rsc.c (6 lines), rsc.h (4 lines). All serve mono G_ICON, symlink policy or hook replacement. rsc.c/rsc.h changes: not diffed in detail by me beyond the stat (derived: RSC_ICONBLK_SIZE and range_ok exposure, as used by icon.c).

## Other checks
- Test honesty: limit cases check exit 1, stderr non-empty, no sanitizer text, no PNG: they can fail. The 2048x1 boundary case, padding-bit case (bits set to 1 in padding) and ignored-fields case exercise non-trivial behaviour. No stubs, skips or disabled checks found in test_icon.py.
- Build/lint/sanitizer runs and the 33-file count are the tester's results; I did not run anything.

## Verdict
PASS. No finding breaks the spec or the criteria. Notes: hard link write-through untested and undocumented; link-to-directory test accepts exit 0 or 1; untracked tests/test_icon_more.py; O_NOFOLLOW fallback to 0 on platforms without it.
