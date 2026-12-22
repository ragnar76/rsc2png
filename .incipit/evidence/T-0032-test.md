# T-0032 test evidence (tester, verify)

Tested state: HEAD a50ba38 (implementation commit 723db92), working tree clean apart from the
ticket file. Parent for comparisons: 723db92~1, extracted with git archive into a scratch dir
and built with the Makefile (old/new binaries). All scratch work in the session scratchpad; nothing
added to tests/ (T-0034 holds the permanent cases). rsrc/ is present (34 .rsc files, so no SKIPPED).

## Code review (criterion 2, 4 by reading)
- png_out_written() returns `png_written` only; png_out_refused() returns `refused` only (src/png_out.c).
- run_export: `if (!opt->list_only && rc == 0 && png_out_written() == 0)` message + rc = 1. The
  decision uses the written count, not the item count; rc == 0 guard prevents a second message
  after a defect or a limit refusal; the old `nitems == 0 && nimages == 0` message comes earlier
  (it returns before export) so it is printed once (shown below).
- export_all loop: `i < r->nitems && !png_out_refused()`. cicon_export entry loop already breaks on -1.
- export_one order: image_bind, make_path, png_out_reserve, build_lut, malloc (write_image).

## Criterion 1: F1 count-0 G_CICON. PASS
Case a_c0only (G_CICON, 16x8, entry count 0, only object): stderr exactly one line
`rsc2png: '<file>': no PNG written, nothing exportable`, exit 1, 0 PNG files. Old build: exit 0, silent.
-o with a bad directory and this file: only the directory message (unchanged, exit 1).

## Criterion 2: decision logic. PASS
- b_c0_mono (count-0 G_CICON + mono G_ICON): PNG `<stem>_2_icon.png` written, exit 0, no message.
  This matches SPEC section 5 (a count-0 G_CICON is not a defect; at least one PNG was written).
- c_c9only (only object a G_CICON with entry planes 9): one defect message, exit 1, no PNG, NO
  second 'nothing exportable' line (stderr lines = 1). c3_c0_c9 (count-0 + planes-9 objects): same.
  c2_c9_mono: defect message, mono PNG written, exit 1, no extra message.
- d_objectless (thgtxt-like) and d2_empty (nitems 0, nimages 0): old message
  `no exportable images or icons found`, exactly once, exit 1; byte-identical to old build.
- f_badicon (icon data outside the file), f2_badimage: one defect message, exit 1, no extra message.
- h3_freeimg (free image only): PNG, exit 0, unchanged.
- Read-only output dir: valid mono file: `cannot create ... Permission denied`, exit 1 (as old);
  count-0 file in the read-only dir: new exit 1 with the F1 message (old exit 0, silent).

## Criterion 3: no regression. PASS
- Own comparison harness old vs new, per run: exit code, stdout, stderr and sha256 of all
  output files, each in a fresh directory, normal and `--list-objects`:
  465 scratch files (cases list below, including all 200+ rscgen_broken cases) = 930 runs:
  1 difference only: a_c0only (exit 0 -> 1 plus the new message), the intended change.
- All 34 real files of rsrc/ (find -iname '*.rsc'), 68 runs (normal and --list-objects):
  0 differences (PNG lists, sha256, stderr, stdout, exit). Result distribution of the new binary:
  6 files exit 1 with 0 PNGs (the objectless ones, unchanged), 28 with exit 0 and 5 to 780 PNGs.
  (--help and --version byte-identical to the parent.)
- --list-objects on the F1 cases (a_c0only, d_objectless and every case in the 465): identical
  stdout/stderr/exit to the parent.
- scripts/check.sh: 23 passed, 0 skipped, 0 failed. Stages: build, lint, selftest, be-env, cross,
  pngout, test, reader, icon, iconmore, freeimage, broken, brokensan, brokenself, cicon, ciconsan,
  ciconself, cparse, cparsesan, cparsemut (new from T-0031, green), realfiles, realmut, realself:
  all PASS. (The ticket expected realfiles red for T-0015; T-0015 is closed, so green.)

## Criterion 4: L1 loop stop. PASS (with a note on the order)
- Scratch copies of old and new sources with a trace that prints when build_lut, make_path,
  cicon_export (object entry), export_item run while png_out_refused() is true, -DPNG_LIMIT=3
  on many.rsc (40 colour icons with 4+8 plane chains with _sel, plus 40 mono icons):
  old: 79 export_item + 39 cicon_export + 39 make_path + 39 build_lut calls after the refusal,
  stderr 197 lines of trace; new: 0 trace lines, exactly 1 stderr line (the limit message),
  exit 1, same 3 PNGs.
- Observable consequence (stop.rsc, PNG_LIMIT=1: valid chain, then a planes-9 object, then a
  mono icon): old prints the limit message AND the later object's defect message; new prints only
  the limit message (1 line), exit 1. This is what criterion 4 asks ("no further message for later
  entries"), but it is a behaviour change: defects of objects after the cut are no longer reported
  (the run is already exit 1 with the limit message).
- Order deviation: png_out_reserve now runs after image_bind and make_path, before build_lut
  and the malloc/decode. make_path is a snprintf plus path join into a stack buffer: no allocation,
  no per-pixel work; the message needs the path. The intent (no per-entry CPU work or allocation
  after a refusal; budget check before the palette and the pixel buffer) is met. The criterion's
  literal wording "before make_path" is not, which the implementer reported. PASS on intent.
  png_out_reserve is a pure check (does not count), so a later build_lut failure does not consume
  the budget. Judgement: acceptable, owner/architect may note the wording.

## Criterion 5: L1 outputs unchanged. PASS
Scratch builds old and new for each flag; files ch.rsc (chain 4+8 planes with _sel, second object 2
planes with _sel; as in T-0011), many.rsc, monos.rsc (8 mono icons), monofree.rsc (3 icons +
3 free images). Flags: PNG_LIMIT=1..7, 45; MAX_PIXELS=255, 256, 300, 301, 767, 768, 1023, 1025, 1535.
68 combinations: PNG file lists, sha256, stdout, stderr and exit identical to old in every case
(0 diffs), except that stop.rsc case above (extra later defect message, intended). Examples (ch.rsc):
PNG_LIMIT=1 -> 4bit only, 1 message, exit 1; =2 -> 4bit, 4bit_sel; =3 -> plus 8bit; MAX_PIXELS=300 ->
4bit only, one message at 4bit_sel, exit 1; MAX_PIXELS=255 -> 0 PNGs, ONE message (the limit one;
no 'nothing exportable' added), exit 1. Cuts inside a mono-icon file and a free-image file:
unchanged. cicon and ciconsan stages green. (T-0024 not closed, not applicable.)

## Criterion 6: builds. PASS
gcc and clang (-std=c99 -Wall -Wextra -Wpedantic -Werror): ok. m68k-atari-mint-gcc
(-std=c99 -Wall -Wextra -Werror -I/usr/m68k-atari-mint/include -c on all 15 src/*.c): no errors.
scripts/lint.sh: no output, 0 'Limiting analysis of branches'. ASan/UBSan stages green.

## Mutants (own checks can fail), scratch copies of new
Own check script (cases a, b, c, d, f2 exit/PNG/stderr-lines/message counts, plus the stop check):
- unmodified new: 0 failures.
- F1 check removed (`if (0)`): a_c0only fails (exit 0, no message).
- condition inverted (`written != 0`): a_c0only and b_c0_mono fail.
- `rc = 1` dropped in the F1 block: a_c0only fails (exit 0).
- `rc == 0 &&` guard dropped: c_c9only and f2_badimage fail (second message).
- item count instead of png_out_written: a_c0only fails.
- object-loop stop removed (`&& !png_out_refused()` deleted): stop.rsc with PNG_LIMIT=1 gives 2
  stderr lines instead of 1 (and trace counters show per-object work after the refusal): the stop
  check fails. (The plain many.rsc outputs stay identical, so the stop is only visible via the later
  defect message or a trace counter; T-0034 should use stop.rsc.)

## Case list for T-0034 (generator code: rscgen_cicon.py, rscgen_objs.py)
- a_c0only: rc.build([("cicon", rc.CIcon(16, 8, []))]) : exit 1, 1 line F1 message, 0 PNG.
- b_c0_mono: count-0 G_CICON + rc.mono_icon(): exit 0, 1 PNG, no message.
- c_c9only: rc.CIcon(16, 8, [rc.Entry(9, planes_field=9)]) alone: exit 1, 1 defect line, no F1 line.
- c2_c9_mono, c3_c0_c9: as above, mixed with mono icon / count-0 object.
- d_objectless: ob.object_less(); d2_empty: ob.build([])[0]: old message once, exit 1.
- f_badicon: ob.build of one icon with iconblk data pointer patched to 0xFFFF00 (offset 36+2*24+4);
  f2_badimage: bitblk data pointer patched likewise: 1 defect line, exit 1, no F1 line.
- ch.rsc: [chain([(4,"distinct"),(8,"distinct")]), chain([(2,"distinct")])] with PNG_LIMIT=1/2/3
  and MAX_PIXELS=300/255 scratch builds; stop.rsc: [chain 4 distinct, CIcon with bad 9-plane entry,
  mono_icon()] with PNG_LIMIT=1: exactly 1 stderr line, exit 1, 1 PNG.
- Counter trace (printing when build_lut/make_path/export_item run after png_out_refused()) on a
  40 cicon + 40 mono object file with PNG_LIMIT=3: expected 0 trace lines.
- Read-only output directory with a count-0 file: F1 message, exit 1.

## Verdict: PASS (all six criteria).
Findings (non-blocking): (1) the order deviation of png_out_reserve after make_path (judged as met in
intent); (2) later defect messages after a limit refusal are no longer printed (intended by criterion
4); (3) the ticket says 34 files and rsrc has 34 .rsc (33 lowercase + ICONS.RSC), all covered.
