# T-0011 audit (auditor)

Basis: commit 37cb331 (implementer), tester evidence 7117d5b. Nothing was built or run; all
statements are from reading and read-only git.

## Scope (read)
- `git show --stat 37cb331`: touches only src/cicon_export.c/.h, src/cicon_pen.c/.h, src/main.c,
  .incipit/tasks/T-0011.json, .incipit/decisions.json. No tests/, scripts/, SPEC.md, docs/ change.
- `git diff 7117d5b HEAD --stat -- src tests scripts SPEC.md docs`: empty, so src/ is unchanged since
  the tester's verdict.
- grep of src/ for "not exported yet", TODO, FIXME, stub: no hit. main.c diff removes the skip note;
  G_CICON is routed to cicon_export (src/main.c export_item).

## Criteria 1-10 (read of code, tester evidence cross-read)
1. Byte accessors only (bit_at, rsc_be*), no struct overlay, no ref/legacy code. OK.
2-4. Decode in src/cicon_export.c decode/pixel_at; mask bit 1 = opaque, alpha 0 else. Selected image:
   export_one picks sel_* extents. OK by reading; pixel exactness rests on the tester's runs
   (not re-run by me).
5/10. build_lut uses palette_lookup(pal, cicon_pen_for(v, planes)); failure -> fail(), -1.
   Pal id comes from opt->pal in main. OK.
6. Reads are bounded by the parser extents plus a second check in image_bind (d_len >= plane*planes,
   m_len >= plane, rsc_range_ok). OK.
7. Entries with valid==0 are skipped (cicon_export loop), message is the parser's; defects give rc -1. OK.
8. See (8) below.
9. Order in export_one/write_image: png_out_reserve before malloc, then png_out_write; every -1 is
   returned through export_entry (normal fails -> no _sel attempted) to cicon_export (break) to main
   (rc 1). _sel is its own reserve/write, so it counts as its own PNG and pixels. This matches SPEC
   section 5 limits. The cut cases rest on the implementer's comment and the tester's boundary
   runs (PNG_LIMIT 1..7, MAX_PIXELS 767..1537); consistent with the spec text (exactly the limit is
   no hit, failed write not counted). Not re-run by me.

## Mask rule D-0074 / P-0013 (read)
src/cicon.c lines 101-110: sel_mask_off = mask_off when the sel_mask long is 0; has_sel is the
sel_data long != 0. The exporter has no mask logic of its own: it takes sel_mask_off/len from the
extents. Conforms to SPEC section 5. One note: the tester's "sel_mask 0" case works because of this
parser line, not because of the exporter.

## Provisional mapping (read)
- One function cicon_pen_for() plus one table reg_to_pen and one constant CICON_PLANE_LAYOUT, all in
  src/cicon_pen.c/.h. The header says PROVISIONAL, SPEC section 11 open point, T-0016 confirms,
  and flags "contested and unconfirmed: pixel 15 at 5..8 planes, pixel 2^N-1 at 5..7 planes".
- Defaults match tests/cicon_map.py: PEN_MAPPING "emutos", PLANE_LAYOUT "contiguous" (lines 31-32).
  The table reg_to_pen is the inverse of the EmuTOS table and equals the 4-plane list in SPEC
  section 11 line 128 (pens 0,2,3,6,4,7,5,8,9,10,11,14,12,15,13,1).
- SPEC section 11 lines 128-129 still list the mapping as open and say synthetic references are valid
  only for the generator's mapping. Nothing in src/ or SPEC presents it as final. Ticket comment of the
  implementer states the unconfirmed rule. OK.
- Minor note (derived): the mapping function is called per pixel value through build_lut once per
  image, not per pixel: fine.

## Findings on the tester's F1-F5
### F1 (count 0 G_CICON as only object: exit 0, no PNG, no message)
- Read: src/main.c line 309 decides "no exportable images or icons" from `r.nitems == 0 && r.nimages == 0`,
  not from the number of PNGs written.
- SPEC section 5 text (lines 54-55): "exit 0 only if no defect occurred and at least one PNG was written"
  and "a file without any exportable object gives a message and non-zero exit (also when every object was
  skipped as defective)". A8 (7) repeats "0 only if ... at least one PNG". A8 (1) says that for n == 0
  "no message needed" for that object, and calls it "not an error of the program".
- Judgement: the two texts do not contradict at object level (no message for the object is fine) but
  A8 (1) cannot override the exit-code sentence of the spec, which is the governing text (SPEC is the
  source of truth, tickets are subordinate). Result today: exit 0 with zero PNGs violates the
  literal spec sentence. This is a product behaviour that does not match the spec, with the ticket
  wording (A8 (1)) being the cause of the omission; not a defect of the implementer against the ticket.
  Does not fail T-0011: no criterion 1-10 covers it.
- Recommendation: a small implementer ticket: main counts PNGs written (the png_out layer already
  counts for PNG_LIMIT) and, when no defect occurred and zero PNGs were written, prints one message
  ("no PNG written: nothing exportable") and exits non-zero. This also covers an all-count-0 file and
  any other zero-PNG case (e.g. only free images that are all skipped without defect), so it is the
  general fix. No spec change is needed; add a sentence to the ticket text only. The architect may
  add a one-line spec clarification ("a G_CICON with entry count 0 yields no PNG and counts as nothing
  exportable").

### F3 (two chain entries with the same plane count: same file name, silent overwrite, exit 0)
- Read: make_path builds "cicon_%ubit[_sel]" from planes only (src/cicon_export.c line 135); two
  entries with equal planes give the same path. png_out_write replaces the file.
- SPEC section 5 covers duplicates only for free images and BITBLK offsets ("exported once, at the
  first position"). It says nothing about equal plane counts in one chain. Naming rule says "named with
  its depth". So the case is not specified. The limit counters count both writes, so the counted PNGs
  exceed the files on disk (derived).
- A real file is not affected (tester: no real file has this; I did not check).
- Silent loss of an image with exit 0 conflicts with the intent of AC-1 (one PNG per chain entry) and
  with "no silent failures". Recommendation (owner decision, spec amendment first): treat the second
  and later entry of the same plane count in one chain as an object-level defect of that entry: one
  message naming entry and depth, no PNG for it (neither normal nor _sel), exit non-zero, others
  exported. This keeps the names fixed (no numbered suffix, no change of AC-1 name patterns) and is the
  smallest change. A numbered suffix would be the alternative if the owner wants all data; it changes
  the file name contract and I do not recommend it. Needs a small implementer ticket plus a tester
  case after the spec sentence exists. Not a FAIL of T-0011 (spec silent).

### F2 (image_bind recomputes row/plane from capped w/h)
- Read: image_bind lines 96-102. Inputs c->w, c->h are parser-capped (1..2048) so row <= 256 and
  plane <= 524288 and plane*planes <= 4 MiB in unsigned long: no overflow, even at 32-bit long.
  It is used only as a redundant length check against the extents, not to locate data.
- A8 (1) "no own size arithmetic from file values" speaks of file values; these are capped parser
  values and the result is only compared, never trusted for sizing beyond the cap. Judgement: not a
  violation in effect; wording in the letter is not met (it still does arithmetic). Note only. The
  duplicate check is defence in depth and harmless; it should be commented as such (it is, partly).

### F4 (message texts)
- Read: the over-8-planes text is the parser's; the size-outside text is another (parser line 128,
  "entry size lies outside the file"). The spec (line 54) distinguishes the two cases, so two texts are
  consistent. A8 (10) says the text is fixed "here"; it is fixed by the parser, acceptable. Note.

### F5 (truncated body skips the whole object)
- Read: cicon.c lines 126-128: entry_scan returns a reason when the entry size lies outside the file.
  SPEC line 54: "if the size lies outside the file the whole G_CICON is skipped". Conforms. Not a finding.

## realfiles count differences (6)
- Agree from the spec text: AC-1 and SPEC line 54/55 define one PNG per chain entry plus one per
  entry with a selected image. check_real.py (T-0015) counts one PNG per G_CICON object, so its
  expectation is wrong, not the product. I confirm the tester's numbers only as far as they
  were derived; I did not re-run them.
- Circularity: the tester's per-entry counts come from the product's own parser (`--list-objects`), so
  they are not independent of the code under test; the PNG file counts are measured, the entry counts
  are not. Recommendation for T-0015: compute the expectation per file as
  (mono objects and images from tests/count_objects.py) + sum over G_CICON objects of
  (entries + entries with sel_data != 0), where the entries and the sel flag come from an independent
  reader written in tests/ (Python, own walk of the RSHDR, the extension array/colour icon table,
  the CICONBLK entry count, and per entry the planes and the sel_data long), extending
  tests/count_objects.py. For synthetic files the generator's Entry list is the oracle. Cross-check:
  the independent reader and the product's `--list-objects` must agree; a difference is a test
  failure, not a quiet adjustment.

## (8) criterion 8 "check.sh clean"
Reading: "no stage red because of this ticket". realfiles red only for T-0015 reasons (check_real.py
object-count expectation, thgtxt exit code expectation) matches A8 (9). Agree. I did not run
check.sh. Gcc/clang/m68k builds and lint rest on the tester's report.

## Hygiene (7) (read)
Functions are short (largest ~25 lines), no struct overlay, no ref/ or legacy/ code seen, no TODO or
stub text, no README exists; docs/ mentions of the mapping are the research note and the test plan, not
claims of finality. The file src/cicon_export.h not read line by line (18 lines, interface only).

## Could not verify without running
- Pixel exactness, the 150 cicon stage runs, ASan/UBSan cleanliness, the PNG_LIMIT/MAX_PIXELS cut
  results, the three compilers and lint, the real-file counts.
- Whether tests/ checks can fail: not in scope (tests untouched). The tester's px.py is an independent
  oracle with its own palette parser, which I read about but did not read in the scratchpad.

## Verdict
PASS. No read finding breaks a criterion or the spec within T-0011. Open points for the architect:
F1 (new ticket, spec-conforming product fix) and F3 (spec amendment first, then ticket).
