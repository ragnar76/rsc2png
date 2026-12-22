# T-0011 security review

Reviewed (all `read` with the Read tool): src/cicon_export.c, src/cicon_pen.c/.h, src/cicon.h,
src/palette.c (palette_lookup 155-179), src/png_out.c (reserve/write/open_output 72-193),
src/png_out.h limits, main.c export_item/export_all (273-299), cicon.c entry_extents/entry_scan
(lines 82-126 via grep). Commit 37cb331. Baselines: T-0010-security.md items 8, 9. Tester/auditor
results not relied on. No code run (read-only shell).

Verdict: PASS. No high or medium finding.

## Checklist

1. Reads inside extents (`read`)
   - image_bind (cicon_export.c:90-107) recomputes row = ((w+15)/16)*2 <= 256, plane = row*h
     <= 524288, from c->w, c->h (1..2048, parser). Parser m is the same formula from the same w,h
     (cicon.c:98-100), so data_len = planes*plane, mask_len = plane. A mismatch is not possible
     for valid entries; if it happened, line 101 (`d_len < plane*planes || m_len < plane`) returns
     -1 -> message "image data lies outside the file", no decode. Also rsc_range_ok on both
     extents (102). All products are unsigned long, <= 8*524288 = 4 MiB, no overflow even at 32 bit.
   - Contiguous: max index = 7*plane + (h-1)*row + (x>>3) <= 8*plane - 1 < d_len. Mask:
     (h-1)*row + row-1 = plane-1 < m_len. Interleaved (dead variant): ((h-1)*planes+planes-1)*row
     + row-1 = planes*plane-1 < d_len. Both variants stay inside; the bound is the same only
     because plane*planes is what image_bind checks. x < w so x>>3 < row (row*8 >= w+... : row*8
     = 16*ceil(w/16) >= w).
   - The sel image uses sel_* extents with the same checks; has_sel gates it.
2. RGBA buffer (`read`): malloc((size_t)w*h*4u) (118), w,h <= 2048 so <= 16 MiB; the cast to
   size_t is before the multiplication, no unsigned overflow even at 32 bit (2^24). NULL checked
   (119-122). Freed once after png_out_write regardless of rc (125). If png_out_reserve fails
   (115) nothing is allocated. build_lut failure and image_bind failure return before malloc.
   cicon_export frees c via cicon_free on both loop exits (199); cicon_parse failure returns
   before (parser frees itself, T-0010 item 3). No leak, no double free found.
3. Order (`read`): bind (extent check) -> build_lut -> make_path -> png_out_reserve -> malloc
   -> decode -> png_out_write. Nothing is allocated before the budget check. normal and _sel
   each call write_image, so each reserved/counted separately. Refusal is sticky
   (png_out.c:120, 144, 150): later reserve/write return -1; export_entry returns -1,
   cicon_export returns -1 (rc=-1 -> export_all sets rc=1). No PNG after refusal. Exit non-zero.
   Later objects still parse and build a lut (bounded, see 9) but never allocate or write.
4. Pens (`read`): pixel v < 2^planes <= 256 in build_lut (50), lut[256] fits. cicon_pen_for:
   v == 2^N-1 -> pen 1; v < 15 -> reg_to_pen[v] (16 entries, index <= 14, values <= 15);
   else pen = v, with v <= 254 (255 only if N=8 and that is 2^8-1 -> pen 1; for N<8 v < 2^N-1 <
   255). So pen <= 255 always. palette_lookup also checks pen >= 256 and the pal id (unknown
   -> 1), so a table overrun is impossible even if the mapping were changed; failure is
   handled (-1, message). Pal enum comes from parse_args (main.c, default PAL_GEM).
   Unopaque pixels use lut[0], always set (v=0 is in the loop).
5. Layout constant (`read`): cicon_plane_row both variants read; indices unsigned long from
   values bounded as in item 1; no signed arithmetic; the dead variant is safe as shown. Flipping
   the constant needs no extra check (image_bind already demands planes*plane bytes).
6. File names (`read`): make_path uses png_out_name(rsc_path, index, "cicon_%ubit[_sel]") with
   planes 1..8 and the object index; no file-derived bytes. The rsc name comes from argv. Two
   entries with equal plane count produce the same name; the second overwrites the first
   (tester F3). Security: none beyond data loss of one's own output; open_output
   (png_out.c:101-115) unlinks a symlink at the name and opens with O_NOFOLLOW (T-0006 handling).
   Both writes are counted against the budget, so no budget bypass by duplicates.
7. Messages (`read`): fail() prints index, entry number, fixed text; make/out-of-memory print
   numbers; png_out messages print the path (argv-derived name + numbers). No file bytes.
8. Integer types (`read`): shifts: `7u - (x&7u)` on int-promoted uchar, range 0..7; `<< k` with k
   <= 7 on unsigned; `1u << planes` planes <= 8; `(1u<<planes)-1u` in cicon_pen_for planes >= 1
   (parser guarantees 1..8; planes 0 would give pixel==0 -> pen 1, harmless, no UB). No signed
   overflow; no negative conversions. (size_t)y*w + x then *4 computed in size_t.
9. Worst case (`read`/`derived`): per object the parser costs <= 256 entry scans; 65535 objects
   -> <= 16.7M scans (T-0010 item 2). Decode runs only after png_out_reserve passed, so total
   decoded pixels <= MAX_PIXELS = 8,388,608 (x up to 8 plane reads each, ~70M simple ops, well
   under a few seconds). Per image build_lut = <= 256 lookups: <= 10000 written images (the
   reserve fails after that) plus refused ones: after a refusal every remaining entry still
   costs a build_lut and a path, at most 16.7M entries x 256 = ~4G lookups in the absolute
   worst case (file with 65535 objects x 256 valid entries, all refused). Not exploitable beyond
   CPU time (derived, low, see L1). Memory: file <= 64 MiB + <= 16 MiB rgba + small structs.
   PNG_LIMIT 10000 and MAX_PIXELS 2^23 together bound the output to <= 10000 files and <= 8.4M
   pixels (about 32 MiB raw RGBA, PNG streams sized by the encoder, T-0022/T-0025). Note: after
   the sticky refusal the export loop breaks only the current object; further objects continue
   to parse (L1).
10. F1 (count 0): not relevant to the limits.

## Findings

None high or medium.

- L1 low, `derived`: after a sticky refusal, remaining G_CICON objects are still parsed and every
  valid entry still runs build_lut (256 palette lookups) and make_path before the reserve is
  asked. A hostile file with 65535 objects x 256 entries can therefore cost on the order of
  billions of trivial operations (tens of seconds) after the first refusal. Hardening: ask
  png_out_reserve before build_lut or stop the object loop after the first -1 (a png_out query
  for "refused" would be needed). Follow-up ticket suggested, low priority.
- L2 low, `read`: a file with many objects of invalid entries prints one stderr line per entry
  (parser messages), up to 16.7M lines. Bounded; no ticket needed (same as T-0010 L1).
- L3 note, `read`: duplicate names (F3) overwrite; a tester/design matter, not security.
- L4 note, `read`: `char path[4096+512]` (export_one) and png_out_join check size; join return
  value is checked (156).

Commands run: none beyond reading files with Read and `grep -rn` over src/ and
`grep -n` over src/cicon.c.
