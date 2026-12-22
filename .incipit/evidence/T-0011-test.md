# T-0011 test evidence (tester, verify)

Tested state: commit 37cb331 (T-0011 implementation), working tree clean apart from the ticket
file. Own scripts (not added to tests/) are in the scratchpad
/tmp/claude-1000/s/497726443441/scratchpad/: px.py (pixel checks, own PNG reader, own
palette-dump parser, own statement of the provisional pen rule), flt.py (fault cases),
rc.py (real-file count derivation), lim/ (limit scratch builds), stat.py, rel.py.

## 1. scripts/check.sh

build PASS, lint PASS (no output at all, so no "Limiting analysis of branches"), selftest PASS,
be-env PASS, cross PASS, pngout PASS, test PASS, reader PASS, icon PASS, iconmore PASS,
freeimage PASS, broken PASS, brokensan PASS, brokenself PASS, cicon PASS ("150 pass, 0 fail
(of 150 runs, 99 cases)"), ciconsan PASS (same counts under ASan/UBSan), ciconself PASS,
realfiles FAIL. Summary: 17 passed, 0 skipped, 1 failed.

### realfiles: cause (derived independently)
Method (rc.py): per file, expected PNGs = mono objects/images from tests/count_objects.py
(counts per type) + per G_CICON entry from the hidden `--list-objects` (1 + 1 if the entry
has a selected image, entries with "defect" excluded); compared with the PNG files the product
wrote (names containing `_cicon_` counted separately).

| file | oracle object count | cicon objs / entries / with sel | derived PNGs | product PNGs | exit |
|---|---|---|---|---|---|
| icons/big | 388 | 388 / 776 / 4 | 780 | 780 | 0 |
| icons/small | 387 | 387 / 774 / 4 | 778 | 778 | 0 |
| icons/colortos | 32 icon + 71 cicon = 103 | 71 / 72 / 14 | 32 + 86 = 118 | 118 | 0 |
| thing0/1/2/5/14 | 2 image + 94 icon + 4 cicon = 100 | 4 / 8 / 0 | 96 + 8 = 104 | 104 | 0 |

All 34 real files: product PNG count equals my derived count, no file name collision (the file
count equals the number of writes). Every real colour icon has two entries (4 and 8 planes)
except colortos (one 1-plane object, 71 x 4 planes + one extra entry). So the PRODUCT COUNT IS
CORRECT. tests/check_real.py compares with the number of OBJECTS (count_objects.total), one PNG
per G_CICON object; the spec says one PNG per chain entry plus _sel. The expectation is wrong
(T-0015 criterion 2 must count entries and sel images, not objects). thgtxt*: no object, product
prints "no exportable images or icons found" and exits 1 (SPEC section 5), check_real.py demands
exit 0: the defect is the check, T-0015 criterion 7. Caveat of the derivation: the entry list
comes from the product's own parser (cicon_parse, T-0010, closed); the PNG file names and counts
are measured, the entry count per object (2) is consistent with the two depths 4 and 8 seen in
every object.
Verdict on this stage: red for reasons that belong to T-0015, per T-0011 A8 (9) ("realfiles stays
red until T-0015"). Not held against T-0011.

PNG_LIMIT: the largest real file icons/big writes 780 PNGs (limit 10000).

## 2. Independent pixel checks (px.py)
Own PNG reader (zlib, all five filters), own parse of docs/research/palettes-8plane-dump.txt,
own pen rule (pixel 2^N-1 = pen 1; pixel < 15 through the inverse EmuTOS table
{0,15,1,2,4,6,3,5,7,8,9,10,12,14,11,13}; else pen = pixel); grids from the generator Entry objects.
Compared RGBA exactly (all pixels, including alpha 0 pixels: product writes RGB 0,0,0 there,
my expectation is (0,0,0,0)).
- planes 1..8 x {sel distinct mask, sel with sel_mask 0 (normal mask used), no sel}: 24 files, all
  PASS (names, count, pixels). 8 planes additionally with no option, `--pal gem`, `--pal nvdi`,
  `-p nvdi`: all PASS; planes 1..7 with default and `--pal nvdi`: PASS.
- chain 1/4/8 with sel (1 distinct, 4 samemask, 8 distinct): 6 PNGs, names
  `cic_1_cicon_<N>bit[_sel].png`, PASS for default/gem/nvdi/-p nvdi; chain 1/4/8 without sel:
  3 PNGs, no _sel file, no message, PASS for all four option variants.
- chain with a mono icon: the product also wrote cic_2_icon.png (my script did not list the mono
  object in its expectation; names and pixels of all colour icon PNGs matched).
- Default equals gem: identical results above for [] and `--pal gem`; file names identical for
  both palettes.
- Contested values (mask all 1, planes 5..8, every pixel value visible): product renders
  pixel 15 as RGB (255,128,255) = gem pen 15, pixel 2^N-1 (31/63/127/255) as (0,0,0) = pen 1.
  This equals the implementer's stated provisional rule. REPORTED ONLY, not asserted.

## 3. Fault cases (flt.py, build/rsc2png-san, ASan+UBSan, timeout 10 s)
No sanitizer report, no signal, no timeout in any case below.
- planes 0, 9, 10..15, 16, 24, 32 as the only entry (with and without sel data): message
  `rsc2png: colour icon object 1: entry 1 has <planes> planes (1 to 8 are supported), entry
  skipped`, exit 1, no PNG. In a chain 1, p, 4 plus a mono icon plus a second G_CICON: message
  names entry 2, exit 1, PNGs of entries 1 and 3 (with _sel), the mono icon and the second
  object all written, none for the faulty entry.
- Entry size outside the file (9, 16, 32 planes, body cut): "entry size lies outside the file,
  object skipped", exit 1, mono icons exported (SPEC: whole G_CICON skipped).
- Truncation at every length 0..395 of a 396 byte valid file (2 + 4 plane entries, mono icon):
  396 runs, all exit 1, none bad.
- Count 0x0 (exit 0, nothing for the object), 1, 3 (header outside, object skipped), 0x100,
  0x101 / 0xFFFFFFFF / 0x80000000 / 0x10000 ("entry count is too large"), count 3 with one entry
  present: message, exit 1, no hang.
- Width / height 0: "width or height is 0"; 2049, 65535 and 2048 (data would not fit): "mono data
  of the record lies outside the file"; all exit 1, mono icon exported. (Object w/h fields in the
  OBJECT record are ignored; the ICONBLK size counts.)
- Extension array / table: ext_table_off 0, huge, -1; rssize 0, huge; table end marker not -1;
  ob_spec 1, 2, 0x7FFFFFFF, 0xFFFFFFFF: each gives the object-level message, exit 1, mono icon
  exported. rlen 0 / huge: no effect (exit 0), as the parser does not use it.
- next_res 0, 1, 0xFFFFFFFF, 0x7FFFFFFF on a first entry of a 2-entry chain: ignored, 2 PNGs,
  exit 0.
- 2048 x 2048, 8 planes with _sel (ASan): 2 PNGs, exit 0, 0.9 s; 2048 x 2048 chain of two
  1-plane entries: exit 0.

## 4. Limits (scratch builds, gcc, scratchpad lim/), file: 2 objects, chain 4 + 8 planes both
with _sel (obj 1), 2 planes with _sel (obj 2); six 16x16 images of 256 pixels
Order: 4bit, 4bit_sel, 8bit, 8bit_sel, c_2 2bit, 2bit_sel.
- -DPNG_LIMIT=1..7: N=1 writes {4bit} (cut before 4bit_sel), N=2 {4bit, 4bit_sel}, N=3 adds 8bit
  (cut between 8bit and 8bit_sel), N=4 four PNGs, N=5 five (cut before 2bit_sel), each with
  exactly one limit message naming the first skipped file, exit 1, nothing later written. N=6 and
  N=7: all six PNGs, no message, exit 0 (boundary exactly N is no hit).
- -DMAX_PIXELS = 3, 4 and 6 images (256 pixels each) -/0/+1: 767 -> 2 PNGs (cut before 8bit);
  768 -> 3 PNGs, 769 -> 3, 1023 -> 3 (cut between 8bit and 8bit_sel, the 4th does not fit);
  1024 -> 4 PNGs, 1025 -> 4 (cut before c_2 2bit); 1535 -> 5 (cut between c_2 2bit and its _sel);
  1536 and 1537 -> all 6 PNGs, exit 0, no message (exactly the cap is no hit). Every refusal:
  one message, exit 1, nothing written after the cut; cuts between a normal and its _sel PNG
  at 768, 769, 1023 and 1535.
- Failed write not counted: PNG_LIMIT=2, directory in the place of c_1_cicon_4bit.png: message
  "cannot create ... Is a directory", exit 1, object 2 is still written completely (2 PNGs, no
  limit message). Directory in the place of c_1_cicon_4bit_sel.png: 4bit counted, sel failed
  (not counted), c_2 2bit counted, 2bit_sel refused by the limit: exact.
  (Observation: after a failed write the rest of that object is skipped, the next object goes on.)

## 5. Exit code and messages without PNG
- Only G_CICON objects, all entries fail (9 / 0 planes): messages per object, exit 1, no PNG.
- One valid and one all-fail G_CICON: valid one exported, exit 1.
- Entry count 0 (only object, or with a mono icon): no message, exit 0, no PNG for that object; with
  only that object the file gives exit 0 and zero PNGs. SPEC section 5: "0 only if no defect
  occurred and at least one PNG was written" and "a file without any exportable object gives a
  message and non-zero exit". main.c decides "no exportable object" from the item count, not from
  the PNG count (thgtxt gives exit 1), so a file whose only object is a count-0 G_CICON gives exit 0
  with no PNG and no message. Conflicts with SPEC section 5 read literally; A8 (1) says "no message
  needed" for n == 0 and A8 (7) says "0 only if at least one PNG". FINDING F1 for the architect;
  not covered by criteria 1 to 10, not a FAIL of this ticket.

## 6. Code review (src/cicon_export.c, cicon_pen.c, main.c diff)
- Every PNG through write_image: png_out_reserve (before malloc), then png_out_write; return
  -1 propagated to export_entry, cicon_export (rc = -1, loop break) and main (rc = 1). No fopen /
  libpng call in the file (grep). PASS.
- RGBA buffer `(size_t)w * h * 4u` from w,h <= 2048 (parser); no struct overlay, bytes through
  bit_at(); mask bit 1 = opaque; alpha 0 pixels written as RGB 0,0,0 (decode()). PASS.
- Reads: data index k*plane + y*row + x/8 < planes*plane <= d_len; mask y*row + x/8 < plane <= m_len;
  extents range-checked against the file size in image_bind before use. Palette failure in
  build_lut gives "no palette colour for a pixel value", -1 (object-level, exit 1).
- Observation F2 (minor): image_bind recomputes row/plane sizes from c->w, c->h (values the parser
  already limited to 1..2048) and only uses them to check the extents again; A8 (1) says "no own
  size arithmetic from file values". The values are capped, no overflow possible, redundant
  safety, but it is the arithmetic the clarification forbids.
- main.c: the "not exported yet" note is removed; no such text remains for colour icons.

## 7. Builds
gcc and clang with -std=c99 -Wall -Wextra -Wpedantic -Werror: both build. m68k-atari-mint-gcc
-std=c99 -Wall -Wextra -Werror -I/usr/m68k-atari-mint/include -c on all src/*.c: no output, no
failure. scripts/lint.sh: exit 0, no output (no "Limiting analysis of branches"). PASS.

## 8. Earlier output unchanged
Parent commit 37cb331~1 built from `git archive` into the scratchpad: rsrc/thing/thingbw5.rsc,
thing.rsc, thgicn/thgicn.rsc, icons/b&w/icons.rsc, thgfnd/thgfnd.rsc: `diff -r` of the output
directories empty, same exit code 0; a mono generator file (tests/rscgen.py mono_icon_rsc):
identical. `--help` and `--version` output byte-identical (cmp), exit 0 both. PASS.

## 9. Findings
- F1: count-0 G_CICON as only object: exit 0, no PNG, no message (section 5 above). Needs a decision
  (SPEC "no exportable object" rule vs A8 (1)).
- F2: image_bind own size arithmetic (section 6).
- F3: two entries of one chain with the same plane count give the same file name
  (cicon_<N>bit.png): the second overwrites the first silently, exit 0, the limit counters count both
  (shown with a 2048x2048 chain of two 1-plane entries: one file). No real file has this. SPEC
  does not name the case.
- F4: the over-8-planes check in tests/test_cicon.py uses only a loose regex hint
  (`\b(1|N)\b`, `\b(2|N|1)\b`). Product text is fixed:
  `rsc2png: colour icon object <idx>: entry <n> has <planes> planes (1 to 8 are supported), entry
  skipped`; observed identical for 0, 9..15, 16, 24, 32 in all positions, so it can be tightened
  to that text (later tester ticket; tests/ not changed here). The size-outside variant has
  another text ("entry <n>: entry size lies outside the file, object skipped").
- F5: a truncated body of an entry skips the whole object including earlier valid entries (parser
  behaviour of T-0010, SPEC "otherwise the whole G_CICON object").
- Real files and the open questions of SPEC section 11 (statistics only, no assertion): in icons/big
  and icons/small every object has a 4 and an 8 plane entry (388 / 387 objects); all 8-plane
  PNGs of icons/big: 200 distinct colours overall, 2 to 73 per PNG, 400075 opaque pixels of which
  227920 are grey (R=G=B), top colours white, (153,204,204), (85,85,85), (170,170,170),
  (153,153,102), (0,102,153); small: 200 distinct, 2 to 83 per PNG. Colours of the 6x6x6 cube
  steps (0,51,102,153,204,255) dominate; this looks like an ordinary palette-based set rather than
  noise, but it does not tell gem from nvdi, or one pixel-to-pen mapping from another.
  Relation of 4-plane and 8-plane pixel values of the same object (contiguous layout, rel.py):
  4-plane value 0 -> 8-plane 0 (117392 of about 130000 pixels), 8 -> 8 (34871), 11 -> 11,
  but 7 -> 152 (45982) and 15 -> 30 (11468); with the interleaved reading the 8-plane value is
  spread over almost all 256 values for each 4-plane value (no structure). So the contiguous
  layout gives a structured relation, the interleaved one none (weak evidence for the layout);
  the pen mapping is not settled by it because the 4 and 8 plane artwork is not the same image.
  The real files can only settle the mapping if the owner judges the rendered icons; T-0016 stays
  open for this.

## Criteria
1. PASS (builds on the listed tickets; no ref/ code, grep 0; no struct overlay; byte accessors).
2. PASS (stage cicon/ciconsan 150/150, own pixel checks planes 1..8, alpha included).
3. PASS (chain 1/4/8, names, _sel only where present, counts).
4. PASS (distinct selected mask and sel_mask 0 case, both pixel exact with alpha).
5. PASS as replaced by A5/A7 (pens follow the selected built-in palette for 1..8 planes; no grey ramp).
6. PASS (truncation at every byte, count 0xFFFFFFFF/257, size faults under ASan/UBSan).
7. PASS (planes 0, 9..15, 16, 24, 32: message, exit 1, no PNG for the entry, others exported).
8. PASS (gcc, clang, m68k, lint, check.sh with only realfiles red for T-0015 reasons, per A8 (9)).
9. PASS (cut between normal and _sel by PNG_LIMIT and MAX_PIXELS, one message, exit 1, boundary
   exactly N is no hit).
10. PASS (8 planes: gem, nvdi, default, -p; same file names; palette failure handled in build_lut;
    the failure branch itself cannot be provoked with the built-in tables).

Not checked: the palette_lookup failure branch (unreachable with valid pens); the real pixel-to-pen
mapping (provisional by design, SPEC section 11).

Verdict: PASS.
