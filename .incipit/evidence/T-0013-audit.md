# T-0013 audit (auditor)

Verdict: PASS. Audited: commits 2d8ebfd (implementer) and 0087d96 (tester). Claims marked read = seen in file or git output; derived = concluded.

## Code tested = code audited
- read: `git diff 0087d96 HEAD --stat -- src tests scripts` is empty; `git diff 2d8ebfd HEAD --stat -- src` is empty. No change to src/ since the implementer commit; tests/scripts unchanged since the tester commit.
- read: 0087d96 touches only evidence, ticket, scripts/check.sh (+1 line), tests/test_freeimage.py. Product source not touched by the tester.

## Spec conformance (SPEC 5, AC-1, section 10)
- read: SPEC.md line 54: free images exported "for now", named `<rsc-name>_<k>_freeimage.png`, k from 0; line 53 puts free images under object-level defects, table under file-level, size cap 2048 includes free images. freeimage.c/image.c do this: table checked in rsc_open (rsc.c:123, check_table), pointer checked in export_entry (freeimage.c:54), BITBLK/data/size checks shared with G_IMAGE via image_locate (2048 cap, wb*8 overflow-safe, range check).
- read: main.c: "no exportable" message now only if nitems==0 and nimages==0; export_all result OR-ed with freeimage_export_all, so free images are additional and independent (criterion 3). A file whose only free image is defective: exit 1 (defect), consistent with SPEC "0 only if no defect and at least one PNG".
- read: no `ref/` text in src (grep over src: none). Only rsc.h helpers used. Section 10 adoption: nothing adopted from legacy.
- Isolation: read freeimage.c header comment and main.c diff: feature = freeimage.c/.h, one include and one call in main.c, plus `image_export_free` (10 lines) and the generalisation `struct source` in image.c. Deleting freeimage.c/.h and the call would leave image_export_free unused but compiling (derived); removal is cheap. Note, not a finding: the main.c condition `nitems == 0 && nimages == 0` is a second touch point; it must be reverted on removal.
- Scope: image.c refactor is needed for sharing the exporter; G_IMAGE behaviour unchanged (messages identical text for object case). No scope creep found.

## Evidence honesty
- read: tests/test_freeimage.py (299 lines) compares pixels against expected values from rscgen_objs.py, runs release and ASan/UBSan binaries, has a --selftest against stub binaries. Tester's mutants (no dedup, k renumbering, cap change) are killed per evidence; I did not rerun (no build allowed) - derived from the evidence file.
- Surviving mutant (drop `off < RSC_HDR_SIZE`): judged. freeimage.c:54 `off < RSC_HDR_SIZE` rejects pointers into the header with the message "pointer outside file"; without it the BITBLK would be read from header bytes and most likely fail later checks, but a header-resident BITBLK with plausible values could be exported as garbage. The tester states the later data-bounds checks catch it; that is only true for typical values (derived). Finding class: note. Recommend an extra test with header bytes crafted to form a valid BITBLK (pointer 0 or 10 with data offset in range) which would make the mutant fail; not a FAIL since the guard is present and tested at the message/exit level.
- scripts/check.sh edit by tester: read, one stage line added after iconmore, same `stage` form as the others. Harmless; it is the check the ticket needs. No other check weakened (diff is 1 line).

## Criterion 6 and the m68k build
- read: png_out.c:99 calls `lstat` (T-0004/T-0006 code, not changed by T-0013). Makefile uses -std=c99 -Wpedantic -Werror (read, Makefile:5); tests/be/selftest.sh builds only endian_probe.c with m68k-atari-mint-gcc, not the product. SPEC line 77 says "the source must therefore compile with that compiler" and AC-5 is marked proven by an earlier cross build, so either png_out.c changed since or the proof used other flags (derived; unverified, I cannot run builds).
- Judgement: not a T-0013 defect (freeimage.c, image.c, main.c, rsc.c compile clean per the tester). It is a finding to report to the architect/owner: SPEC line 77 constraint is currently not met by png_out.c, and no check in scripts/check.sh compiles the product with the cross compiler, so the regression went unseen. Recommended fix: a new ticket (implementer, scope png_out.c: make the symlink handling Atari-portable, e.g. declare feature macros or guard `lstat` with a fallback to `stat`/no symlink check where MiNT lacks it, keeping the symlink-refusal behaviour on Linux), plus a tester ticket that adds a cross-compile stage of src/*.c to check.sh (skipped with an explicit message when the toolchain is absent). Criterion 6 for T-0013 is met as far as T-0013's own files go; the whole-check.sh "clean" holds only after T-0011/T-0015 (realfiles failures verified pre-existing by the tester's parent-commit comparison). I accept the tester's reading with that open item recorded; this is the architect's call.

## Implementer decisions not in SPEC (recommend a spec proposal; not decided here)
1. k with skipped entries: k = table position, gaps remain (stable names that match the table). Suggested wording: "k is the position of the entry in the free-image table, counted from 0; an entry that is skipped leaves a gap in the numbering."  (SPEC line 54 now says "counting free images from 0", which is ambiguous.)
2. Duplicates: "Several table entries pointing to the same BITBLK, and entries pointing to a BITBLK that a G_IMAGE object uses, are exported once, at the first position (an object PNG counts as first)." This also fixes the AC-1 count test.
3. FREEIMAGE_MAX = 4096: "At most 4096 table entries are processed; more is an object-level defect (message, the rest skipped)." Alternative: drop the cap, since rsc_open already bounds the table by file size; owner decides.
4. Error class split: "A table that is outside the file or inconsistent is file-level (SPEC 5 already says so); a pointer outside the file or a damaged BITBLK is object-level." SPEC line 53 mostly states this; only the pointer case is new.

## Result
PASS. No read finding breaks the spec or the evidence. Notes: surviving mutant test gap, m68k/lstat issue to route to architect, spec proposals above.
