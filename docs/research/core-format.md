# Core RSC format: header, objects, icons, images, free images, object-less files

Ticket: T-0004 (feeds SPEC.md#3 and tests/rscgen.py). Facts only; no code copied from ref/.

## Question

What is the exact on-disk layout of an Atari GEM `.rsc` file (RSHDR, OBJECT, ICONBLK, BITBLK; field sizes, offsets, big-endian)? What is the bit polarity of mono icon data and mask? What are free images (`rsh_frimg`, `rsh_nimages`)? What do files without objects (`rsrc/thgtxt*`) look like? Each statement is marked confirmed or unconfirmed.

## Answer

- The header is 18 big-endian 16-bit words (36 bytes). Offsets are unsigned 16 bit, counts are 16 bit. Word order: vrsn, object, tedinfo, iconblk, bitblk, frstr, string, imdata, frimg, trindex, nobs, ntree, nted, nib, nbb, nstring, nimages, rssize. Confirmed (gemlib header, plus byte probes on real files).
- OBJECT is 24 bytes. G_IMAGE is 23, G_ICON 31, G_CICON 33; the type is `ob_type & 0xFF`. For G_IMAGE and G_ICON `ob_spec` is a byte offset from the file start to a BITBLK or ICONBLK. Confirmed from sources; not verified byte-wise on a real file.
- ICONBLK on disk is 34 bytes (3 pointers/offsets + 11 words) per gemlib, EmuTOS and Windom. tos.hyp lists an extra `ib_resvd` word (36 bytes). The two disagree; the spec names tos.hyp, gemlib and the Profibuch as authoritative, and gemlib agrees with EmuTOS/Windom. Real-file stride not measured: unconfirmed. For reading one ICONBLK through `ob_spec` only the 34 bytes up to `ib_htext` are needed.
- BITBLK is 14 bytes: data offset (4), `bi_wb` width in bytes (2, must be even), `bi_hl` height in lines (2), `bi_x`, `bi_y`, `bi_color` (2 each). Confirmed.
- Polarity: in all bitmaps (icon data, icon mask, image data) the MSB of each 16-bit word is the leftmost pixel; rows are padded to whole words. Mask bit 1 = pixel is painted (opaque). Data bit 1 = pixel is painted in the foreground colour (black only when that colour is 1, the VDI default). The old claims "mask 1 = opaque" and "data 1 = black" are confirmed by the drawing code of EmuTOS (read via fetch, see Version) and not contradicted by tos.hyp. They are not measured on a real file. Two points differ from the legacy claim: the colour is taken from `ib_char`, and data bits outside the mask are still painted in EmuTOS (details below).
- Free images: `rsh_frimg` is the offset of a table of `rsh_nimages` 32-bit entries, each an offset (relocated by adding the file base). The entries point to BITBLK structures (Windom casts the table to `BITBLK **`). The BITBLKs themselves lie in the normal BITBLK array counted by `rsh_nbb`. In 12 probed real files `rsh_nimages` is 0, so no real example exists.
- Object-less files: the six `rsrc/thgtxt*.rsc` have `rsh_vrsn` 0 (probed on `thgtxt.rsc`) and `rsh_nobs` 0 (probed on all six). In `thgtxt.rsc` `ntree`, `nted`, `nib` and `nbb` are 0 and `nstring` is not 0, so they are string-only resources (free strings). A correct reader sees a valid header with zero objects; there is nothing to export.

## Findings

### F1. RSHDR layout (standard header)

- read: `ref/gemlib/mt_gem.h.in` lines 2121-2141 (`struct rshdr`): `rsh_vrsn` (short), then `rsh_object`, `rsh_tedinfo`, `rsh_iconblk`, `rsh_bitblk`, `rsh_frstr`, `rsh_string`, `rsh_imdata`, `rsh_frimg`, `rsh_trindex` (unsigned short, offsets from file start), then `rsh_nobs`, `rsh_ntree`, `rsh_nted`, `rsh_nib`, `rsh_nbb`, `rsh_nstring`, `rsh_nimages` (short, counts), then `rsh_rssize` (unsigned short, "total bytes in resource"). 18 x 2 = 36 bytes. Byte offsets: word n at byte 2n, so `rsh_object` at 2, `rsh_iconblk` at 6, `rsh_bitblk` at 8, `rsh_frimg` at 16, `rsh_trindex` at 18, `rsh_nobs` at 20, `rsh_ntree` at 22, `rsh_nib` at 26, `rsh_nbb` at 28, `rsh_nstring` at 30, `rsh_nimages` at 32, `rsh_rssize` at 34 (derived from the order).
- read: same field list in `ref/windom-2.0.1/src/globals.h` 809-829 (extended variant) and `rsrc_xload.c` 92-110 (standard variant, same names).
- read: `legacy/main.c:14` has the same word order but names the last two counts `nimg, nstr`, i.e. swapped against gemlib (`nstring`, then `nimages`). The legacy names must not be reused. The probe below agrees with gemlib.
- measured (byte probes, see "Probe method"): in `thgtxt.rsc` word 15 (bytes 30-31) is non-zero and word 16 (bytes 32-33) is zero; this file has no objects, images or icons but plenty of strings. This fits gemlib (`nstring` = word 15, `nimages` = word 16), not the legacy names.
- Byte order: big-endian. Confirmed by the endian-independent test oracle `tests/count_objects.py` (`>18H`), by the owner's legacy code (byte swap on little-endian hosts) and by the probes (high byte of small counts is 0 at the lower address).
- No magic number exists. Windom says so: "The validity of the RSC file is not checked (magic number)" (`rsrc_xload.c` line 44).
- `rsh_rssize` is the "total bytes in resource" for vrsn 0. In EmuTOS it is only the size of the standard part; for new-format files it is the offset of the extension array (see F8).
- unconfirmed: whether `rsh_rssize` equals the file size in all real vrsn 0 files (file sizes are not available without a shell). EmuTOS uses `rsh_rssize` as allocation size for vrsn 0 (read via fetch summary).

### F2. Version word values seen

- measured (byte probe of word 0): vrsn = 0 in `thing/thing.rsc`, `thing/thingbw14.rsc`, `icons/b&w/icons.rsc`, `icons/STMID/ICONS.RSC`, `thgicn/thgicn.rsc`, `thgfnd/thgfnd.rsc`, `thgtxt/thgtxt.rsc`. vrsn = 4 in `icons/small/icons.rsc`, `icons/big/icons.rsc`, `icons/colortos/icons.rsc`, `thing/thing14.rsc`. No sampled file has vrsn 3 (probed on `thing14.rsc` only). Other files not probed.
- read: Windom `globals.h` 836-837: `NRSC_CIBK 0x0004`, `NRSC_LONG 0x0003`. Windom treats vrsn 3 as the 32-bit header `RSXHDR` (`rsrc_xload.c` 64-87) and vrsn 4 as the normal header followed by a colour icon extension (lines 159-164).
- read: `ref/gemlib/mt_gem.h.in` 2123: "Version, should be 1 for standard format"; 2149: "should be 3 for extended (32bit) format". The real files use 0, not 1. So `rsh_vrsn` 0 and 1 are both "standard" in practice (0 measured; 1 per the gemlib comment, unseen).
- Out of scope here: layout of vrsn 4 and vrsn 3 beyond what F8 notes (T-0006 or later).

### F3. OBJECT

- read: `mt_gem.h.in` 2080-2093; tos.hyp 8.27.28 "OBJECT" (PDF page 3437): `ob_next`, `ob_head`, `ob_tail` (int16), `ob_type`, `ob_flags`, `ob_state` (uint16), `ob_spec` (4 bytes), `ob_x`, `ob_y`, `ob_width`, `ob_height` (int16). Size 3x2 + 3x2 + 4 + 4x2 = 24 bytes. `ob_spec` is at object offset 12.
- read: tos.hyp 8.2.4.1 "Objektarten des AES" (PDF page 2761): G_IMAGE (23) -> BITBLK, G_ICON (31) -> ICONBLK, G_CICON (33) -> CICONBLK. G_BOX (20), G_IBOX (25), G_BOXCHAR (27) do not use `ob_spec` as a pointer. PDF page 2762: "MagiC liest aus ob_type stets nur das Lowbyte aus" (the high byte can carry extra data, e.g. submenu number); Windom does `ob_type & 0xFF` (`rsrc_xload.c` 217).
- read: object trees are reached through `rsh_trindex` (table of `rsh_ntree` 32-bit offsets, relocated by adding the base; Windom `rsrc_xload.c` 116-120). The object table (`rsh_object`, `rsh_nobs` entries) is one flat array holding all trees; any object in it can be reached without walking trees (Windom and EmuTOS iterate `0..nobs-1`, `rsrc_xload.c` 216; EmuTOS `fix_objects`).
- read: in the file, `ob_spec` of G_IMAGE and G_ICON is a byte offset from the file start. Windom adds the file base to `ob_spec` for every type except G_BOX, G_IBOX, G_BOXCHAR (`rsrc_xload.c` 216-223). EmuTOS `fix_long` adds the base and skips the value -1 (read via fetch summary).
- read: G_CICON is different: `ob_spec` is an index into the colour icon table, not an offset (Windom 218-219: `lp[ob_spec.index]`; EmuTOS `ciconblkptr[obj->ob_spec]`). So the legacy rule "spec is a file offset" holds for G_ICON and G_IMAGE only.
- unconfirmed: that every real G_ICON/G_IMAGE `ob_spec` is within the file and points to a complete structure. The reader must check it (not a format fact).

### F4. ICONBLK

- read: `mt_gem.h.in` 2003-2019. Field order and size: `ib_pmask` (4), `ib_pdata` (4), `ib_ptext` (4), `ib_char` (2), `ib_xchar`, `ib_ychar`, `ib_xicon`, `ib_yicon`, `ib_wicon`, `ib_hicon`, `ib_xtext`, `ib_ytext`, `ib_wtext`, `ib_htext` (2 each). Offsets: pmask 0, pdata 4, ptext 8, char 12, xchar 14, ychar 16, xicon 18, yicon 20, wicon 22, hicon 24, xtext 26, ytext 28, wtext 30, htext 32; total 34 bytes (derived).
- read: tos.hyp 8.27.19 "ICONBLK" (PDF page 3428) shows the same fields plus a last `ib_resvd` word ("unbenutzt, wird allerdings von den meisten RCS-Programmen beim Schreiben in die Resourcedatei aufgenommen"), which would make 36 bytes. The page also says "Für Farbicon unter PC GEM gilt: ib_pdata and ib_pmask point to MFDB objects".
- read: EmuTOS `include/obdefs.h` ICONBLK has 11 words after the three pointers and no `ib_resvd` (34 bytes); EmuTOS computes the ICONBLK array with `sizeof(ICONBLK)` (`aes/gemrslib.c`, read via fetch summary). Windom uses the gemlib struct.
- Conflict: tos.hyp (36 with reserved word) against gemlib, EmuTOS, Windom (34). Spec reference order: tos.hyp, Profibuch, gemlib. The Profibuch was not read (see Open). Effect: an ICONBLK reached through `ob_spec` needs only the first 34 bytes (the reserved word is unused). Only the stride of the ICONBLK array (`rsh_iconblk`, `rsh_nib`) and the CICONBLK layout depend on it. For CICONBLK see F8: both EmuTOS and Windom place the next field at +34 (monoblk of 34 bytes plus 4-byte `mainlist`).
- `ib_pmask`, `ib_pdata`, `ib_ptext` in the file are offsets from the file start (relocated by adding the base: Windom `rsrc_xload.c` 132-136; EmuTOS `fix_nptrs`).
- read: tos.hyp page 3428: `ib_pmask` points to an array of 16-bit values, one bit per pixel; `ib_char` bits 15..12 = foreground colour, 11..8 = background colour, 7..0 = character.
- read: size of the bitmap: `ib_wicon` pixels wide, `ib_hicon` lines high; data size = ceil(wicon/16)*2 bytes per row * hicon (derived from Windom `iclen = wicon/8*hicon` and EmuTOS `mono_words = (wicon/16)*hicon`; both assume a width that is a multiple of 16, which GEM requires of icons; unconfirmed for non-multiples).

### F5. BITBLK

- read: `mt_gem.h.in` 2022-2030; tos.hyp 8.27.6 "Die Bit-Block-Struktur" (PDF page 3404): `bi_pdata` (pointer, 4 bytes; file offset), `bi_wb` "Breite des Bildes in Bytes", `bi_hl` "Höhe in Zeilen", `bi_x`, `bi_y` ("x-/y-Position"), `bi_color` "Farbe"; 4 + 5x2 = 14 bytes (derived). "Die Breite eines Bit-Images (Komponente bi_wb) muß stets durch 2 teilbar sein." Also: unlike an icon, an image has no mask.
- read: EmuTOS draws G_IMAGE with `gsx_blt(bi_pdata, bi_x, bi_y, dest_x, dest_y, bi_wb * 8, bi_hl, MD_TRANS, bi_color, WHITE)` (`aes/gemoblib.c`, fetch summary). So the image is `bi_wb*8` pixels wide, `bi_hl` high; bit 1 = pixel painted in `bi_color`; bit 0 = not painted (transparent, MD_TRANS).
- unconfirmed: the meaning of `bi_x`, `bi_y` (source origin inside the bit form per gemlib comment "source x in bit form"); whether any real file uses non-zero values; whether `bi_color` should be applied or plain black used for the PNG. Owner decision for the latter.

### F6. Bit polarity of icons and images

- read: tos.hyp page 3428 (ICONBLK, `ib_pmask`): the mask decides which pixels of the icon are drawn at all and which stay transparent; "der Iconhintergrund wird zunächst mit den Bits der Maske 'undiert' und dann mit den Icondaten 'geodert'". This sentence alone does not fix the polarity (an AND with the mask could mean either), so it is not decisive.
- read (fetch summary of `emutos/aes/gemgraf.c`, `gr_gicon`): mask first, `gr_gblt(pmask, pi, bgcol, fgcol)` in MD_TRANS mode, then for a mono icon `gr_gblt(pdata, pi, fgcol, bgcol)` in MD_TRANS mode. In transparent mode the first colour parameter is the colour of 1-bits, 0-bits leave the destination as it is (derived from the call pattern; the VDI text for `vrt_cpyfm` was not retrievable, see Open). So: mask bit 1 paints the background colour (opaque), mask bit 0 leaves the screen (transparent); data bit 1 paints the foreground colour. Foreground and background are `ib_char` bits 15..12 and 11..8 (tos.hyp page 3428). WHITEBAK in `ob_state` skips the mask step when the background is white (EmuTOS; tos.hyp 8.2.4.4 page 2766 says WHITEBAK means "die Icon-Maske nicht mitgezeichnet wird").
- read: tos.hyp 7.2.10 "Raster formats" (online edition, freemint.github.io/tos.hyp/en/VDI_fundamentals.html; same text as the PDF): in the standard format, MSB of a 16-bit word is the leftmost pixel; for a monochrome image a pixel of VDI colour 1 (black) has its bit set and colour 0 (white) has it cleared. Consistent with "data bit 1 = black" when the foreground colour is black.
- Consequences (derived):
  - Mask 1 = opaque is supported (EmuTOS). Confirmed by source, unconfirmed on a real file.
  - "Data 1 = black" holds only for foreground colour 1. The colour comes from `ib_char`. For G_IMAGE the colour comes from `bi_color`. Whether the tool should use these colours or fixed black/white is not decided by the sources.
  - A data bit 1 outside the mask (mask 0) is still painted by EmuTOS (data blit is unconditional, MD_TRANS). The legacy code and `tests/rscgen.py` make such a pixel transparent. Whether real files contain such pixels is unknown. This changes pixels only if data is not a subset of mask.
  - The background pixel of an opaque icon (mask 1, data 0) has the colour `ib_char` bits 11..8 (default white, colour 0), not "white" by definition.
  - The icon mask for a G_CICON/colour icon is a one-plane bitmap (F8).
- Real-file check not done: the byte-probe method cannot produce pixel dumps in reasonable time. Unconfirmed: that mask/data of real files follow this polarity. A frozen-PNG approval by the owner (SPEC.md section 9) remains the real check.

### F7. Free images (`rsh_frimg`, `rsh_nimages`)

- read: gemlib comments: `rsh_frimg` "Offset to image pointer table", `rsh_nimages` "Number of free images in the file" (`mt_gem.h.in` 2131, 2139). `rsrc_gaddr` type `R_FRIMG` = 16 = `ad_frimg` (tos.hyp 8.21.2, PDF page 3318; `mt_gem.h.in` 1468 "Free image").
- read: Windom: `frimg = (BITBLK **)(adr + rsh_frimg)`, `nfimg = rsh_nimages`; every entry is relocated by adding the file base (`rsrc_xload.c` 109, 152-155). EmuTOS: `get_addr()` uses `rsh_frimg` with entry size `sizeof(LONG)` and relocates `rsh_nimages` entries with `fix_nptrs` (fetch summary).
- derived: the table is `rsh_nimages` x 4 bytes at offset `rsh_frimg`; each entry is a file offset to a BITBLK in the normal BITBLK array. (Windom's type is `BITBLK *`; EmuTOS's long entries do not state the target type.) This is the same data an object-less program obtains with `rsrc_gaddr(R_FRIMG, n)`.
- derived: free images are not referenced by any G_IMAGE object in general, so the object-based count (AC-1, `tests/count_objects.py`) does not include them. A BITBLK may be referenced by both an object and the free image table; not settled.
- measured (byte probe, word 16 = bytes 32-33 zero): `rsh_nimages` = 0 in `thgtxt/thgtxt.rsc`, `icons/b&w/icons.rsc`, `icons/small/icons.rsc`, `thing/thing.rsc`, `icons/big/icons.rsc`, `icons/colortos/icons.rsc`, `icons/STMID/ICONS.RSC`, `thgfnd/thgfnd.rsc`, `thgicn/thgicn.rsc`, `thing/thingbw0.rsc`, `thing/thing0.rsc`, `thing/thing14.rsc`. The other 22 files were not probed. No example file with free images is known. The generator would have to build the test case.
- Open for the owner: whether free images are exported (owner said: yes for now) and under which file name (`<rsc-name>_<index>_<type>.png`: the type token for a free image is not defined).

### F8. Colour icons and the extension (pointers for later tickets; not the subject of T-0004)

- read: EmuTOS `aes/gemrslib.c` (fetch summary): new-format files have `rsh_vrsn & NEW_FORMAT_RSC`; the extension array is at file offset `rsh_rssize`; `extarray[0]` is the real file size (EmuTOS reads it as `rslsize`), `extarray[1]` is the offset of the colour icon table (0 or -1 = none). The table is a list of 32-bit entries ended by -1; the CICONBLK data follows directly after the -1. G_CICON `ob_spec` = index into the table. Windom does the same (`rsrc_xload.c` 159-219, `NRSHDR {rlen, cicon_offset}`).
- read: CICONBLK in the file = ICONBLK (34 bytes) + `mainlist` (4 bytes; holds the number of colour icons, not a pointer: Windom 185 `num_cicon = (long)table->mainlist`; EmuTOS 3). Data follows: mono data (`iclen` bytes), mono mask (`iclen`), 12 bytes of text, then the CICON entries (Windom 177-182; EmuTOS "q += 12 / 2"). In the file the mono data comes first and the mask second (the reverse of the ICONBLK field order).
- read: CICON in the file = `num_planes` (2), `col_data`, `col_mask`, `sel_data`, `sel_mask`, `next_res` (4 each) = 22 bytes, then `col_data` (`iclen * num_planes`), `col_mask` (`iclen`, 1 plane), if `sel_data` is non-zero `sel_data` (`iclen * num_planes`) and `sel_mask` (`iclen`); the next CICON follows directly (Windom 185-204; EmuTOS marks "more follow" with `next_res == 1`, Windom counts).
- read: tos.hyp 7.2.10: standard format is plane-oriented, each plane a contiguous block: the colour data is `num_planes` consecutive full bitmaps, not line-interleaved planes. `legacy/main.c:83` reads `d[(y*pl+p)*wb]`, i.e. line-interleaved. This contradicts tos.hyp 7.2.10 and Windom/EmuTOS sizes only when planes are stored per bitmap (which sizes `iclen*num_planes` do not distinguish). Unconfirmed on real files.
- read: the legacy CICONBLK offset formula `rss + spec * sizeof(CICONBLK)` (`legacy/main.c:168`) matches neither EmuTOS nor Windom: CICONBLKs are variable length. Ruled out by the sources.
- Not settled here: the rules for 16/24/32-bit icons and for the VDI colour index to RGB mapping.

### F9. Object-less files

- measured (byte probes): `rsrc/thgtxt/thgtxt.rsc`: vrsn 0; `rsh_nobs` = `rsh_ntree` = `rsh_nted` = `rsh_nib` = `rsh_nbb` = 0; `rsh_nstring` != 0; `rsh_nimages` = 0. `thgtxt0.rsc`, `thgtxt1.rsc`, `thgtxt2.rsc`, `thgtxt5.rsc`, `thgtxt14.rsc`: `rsh_nobs` = 0 (only this field probed). The text content of `thgtxt.rsc` is a table of messages (alert strings like `[3][Insufficient memory!][ Cancel ]`, menu texts), seen through the Read tool.
- derived: such a file is a valid standard resource whose tables for objects, icons and images are empty. Exporting "nothing" is the correct result of the format; the exit code and message are an owner decision (taken: message, exit not zero).
- The first object-less reader hazard: `rsh_object`, `rsh_tedinfo` and `rsh_iconblk` of such a file may all point to the same offset (read from the first bytes through the Read tool: 0x003C three times; not verified exactly). A validator must accept `count = 0` with an offset equal to the next section, and must not require the offset to be at least 36 or at most file size - 1 when the count is 0. unconfirmed (offset values not measured exactly).

## Probe method (how "measured" was obtained)

The Grep tool treats files with NUL bytes as binary and prints no content. A regex with `(?s-u)` and `multiline` still matches the raw bytes in a named file and the count tells whether it matched. A header word that is all zero shows as "no match" for `\A.{2n}([\x01-\xff]|.[\x01-\xff])`. Equality tests with a byte class give vrsn values. These are the researcher's own runs this session, not entries in the repository. They give yes/no answers per byte, not full values. No offset or count was read in full.

## Version of the sources

- `ref/tos.hyp/tos_hyp.pdf`: title page "1. November 2026" (as printed; version 5.01 news list ends 2014-12). Cited by section number and PDF page (3404, 3428, 3437, 2761-2766, 3316-3322).
- `ref/gemlib/mt_gem.h.in`: git checkout at commit 68f94dabdffbcd7dc1bda762dc97bdccf1ad9488 (`.git/refs/heads/master`; `refs/remotes/origin/master` has the same value).
- `ref/windom-2.0.1/src/rsrc_xload.c`, `globals.h`: Windom 2.0.1, LGPL, read only, cross-check.
- EmuTOS: fetched on 2026-12-21 from `raw.githubusercontent.com/emutos/emutos/master/` (`aes/gemrslib.c`, `aes/gemgraf.c`, `aes/gemoblib.c`, `include/obdefs.h`). Unpinned (master); the web tool returned summaries by a small model, not raw text, so exact lines are not quoted; treat EmuTOS findings as read-through-summary. EmuTOS is not in `ref/`, so it is a cross-check outside the spec's list.
- tos.hyp online edition: `freemint.github.io/tos.hyp/en/VDI_fundamentals.html`, section 7.2.10 (fetched 2026-12-21, summary).
- `legacy/main.c`: owner's old code, not a source for the format.
- ATARI Profibuch (`ref/atariprofibuch/ATARI Profibuch ST-STE-TT.pdf`): not read in this note (see Open).

## Open

- Profibuch: no statement taken from it. Does it give ICONBLK as 34 or 36 bytes, the RSC file layout, and the mask polarity? Not checked (PDF of several hundred pages, no text index available to the researcher).
- Real-file stride of the ICONBLK array (34 against 36) and `rsh_rssize` against file size: not measured. Needs numeric header values (byte probes were too slow for 16-bit values).
- Pixel polarity on a real file (mask 1 opaque, data 1 painted): not measured.
- Whether real icons have data bits set outside the mask.
- Whether `bi_x`, `bi_y` are non-zero anywhere; whether `bi_color` or black is used for the PNG.
- VDI text for `vrt_cpyfm` transparent mode (that 1-bits of the source are drawn in the first colour, 0-bits leave the destination) was not retrieved; the statement rests on the EmuTOS call pattern.
- Existence of a real file with free images (`rsh_nimages` > 0) and the type of what its table entries point to in the reference (BITBLK per Windom; not stated by tos.hyp or gemlib).
- vrsn 1, 2 and 3 files and the RSXHDR (vrsn 3) layout: no example file. `rsh_extvrsn` meaning and "extended RSC (vrsn 4) layout" beyond F8: not settled here.
- Whether `rsh_trindex` entries are required for export. Not needed to find G_ICON/G_IMAGE objects (flat object table), but unreferenced objects would also be exported then; whether this is wanted is not a format question.
