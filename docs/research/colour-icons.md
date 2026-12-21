# Colour icons and the extended RSC format

Ticket: T-0010 (spec: SPEC.md#3, AC-3). Researcher note, 2026-12-21.

## Question

How are colour icons (CICONBLK, CICON) stored in an Atari GEM `.rsc` file? Specifically:

- field sizes, offsets and byte order, the chain via `next_res` and how it ends;
- the extended RSC header (vrsn 4), the extension table and where the colour icon table is;
- the planar data layout and the mask / select-mask layout;
- the VDI palette for 1-8 planes;
- how 16/24/32 bit colour icons are stored, if at all, and their pixel format;
- what is known about 9-15 planes.

Each statement is marked confirmed or unconfirmed. "Confirmed" means: read in a primary source and/or seen in a real file of `rsrc/`.

## Answer (short)

1. The colour icons are NOT found by a formula on `ob_spec`. A `G_CICON` object's `ob_spec` is an INDEX into a table of 32-bit values. That table is located through the extension array of the file. The formula `rss + spec*sizeof(CICONBLK)` in `legacy/main.c:168` is wrong. (confirmed: EmuTOS, WinDom and a real file)
2. Extended file: bit 2 (value 4) of `rsh_vrsn` is set; the extension array sits at file offset `rsh_rssize`: longs `[0]` = real file length, `[1]` = offset of the colour icon table (0 or -1 = none), optional further entries, ended by a 0 long. The table is N longs (0 in the real file) ended by a long -1; the CICONBLK records follow directly after the -1, one after the other, each of variable size. There is no random access: the i-th record is found by walking all records before it. (confirmed)
3. A CICONBLK in the file is: 34-byte ICONBLK + 4-byte long (= number of CICON entries, not a pointer) + mono data + mono mask + 12 bytes text; then `count` CICON entries, each: 22-byte header + `planes*W` col_data + `W` col_mask [+ `planes*W` sel_data + `W` sel_mask if the header's `sel_data` long is non-zero]; `W` = `(wicon/16)*hicon` words per plane. The chain is implicit (sequential by count); `next_res` in the file is only a "more follows" marker and 0 on the last entry. (confirmed by a real file for count 1 with selected data; the marker value 1 is read in EmuTOS only)
4. Planar layout: standard format, plane after plane, 16-bit big-endian words, bit 15 = leftmost pixel. (loader code read; the real file confirms sizes only, no picture was compared)
5. 16/24/32 bit colour icons: NO source documents them. No loader reads more than 8 planes from a file. Unconfirmed that they exist. 9-15 planes: nothing in any source. The owner believes at most 8 planes (decision d).
6. The 1-8 plane palette is NOT defined in tos.hyp. Two implementations (EmuTOS, WinDom) give different pixel-to-pen mappings for 8 planes. Open (see Open).

## Sources and versions

| Id | Source | Version |
|---|---|---|
| T | tos.hyp. The PDF `ref/tos.hyp/tos_hyp.pdf` was not searchable with my tools; its HTML twin on freemint.github.io/tos.hyp/en/ was read: `aes_structures.html` sections 8.27.6-8.27.8, 8.27.19, 8.27.42; `rsrc.html`; `vdi_attribute.html` (vs_color); `vdi_colortable.html` | PDF title page says "1. November 2026". Web pages fetched 2026-12-21, not pinned; the PDF itself was not read for these sections. Fetch results were summarised by a tool, so wording is second-hand. |
| G | `ref/gemlib/mt_gem.h.in` lines 1830-1845, 2003-2048 | gemlib in `ref/`, no version in the file |
| W | `ref/windom-2.0.1/src/rsrc_xload.c` (rev 1.12, 2006/02/16), `src/cicon.c` (rev 1.6, 2006/02/14), `src/globals.h` lines 809-837 | WinDom 2.0.1, LGPL, read only, nothing copied |
| E | EmuTOS `aes/gemrslib.c`, `aes/gemgraf.c`, `vdi/vdi_col.c`, `include/obdefs.h` on raw.githubusercontent.com, master | master on 2026-12-21, NOT pinned to a commit. Obtained through a summarising fetch tool: second-hand, re-check before relying on exact values. |
| F | Real files in `rsrc/` | The repo's copies. No shell was available, so they were probed byte by byte with regex searches (Grep tool in ripgrep byte mode, anchored with `\A`). A probe answers "is byte N inside range X"; values below were found by bisection and are exact where stated. Anyone with `xxd` should re-check. |

## Findings

### 1. Classic header and ICONBLK size

- RSHDR (classic) is 18 big-endian 16-bit fields in this order: `rsh_vrsn, rsh_object, rsh_tedinfo, rsh_iconblk, rsh_bitblk, rsh_frstr, rsh_string, rsh_imdata, rsh_frimg, rsh_trindex, rsh_nobs, rsh_ntree, rsh_nted, rsh_nib, rsh_nbb, rsh_nstring, rsh_nimages, rsh_rssize` = 36 bytes. All positions are offsets from the file start. [read: T 8.27.42; confirmed in real files, see below]
- ICONBLK: pointers `ib_pmask, ib_pdata, ib_ptext` (32 bit each), then `ib_char, ib_xchar, ib_ychar, ib_xicon, ib_yicon, ib_wicon, ib_hicon, ib_xtext, ib_ytext, ib_wtext, ib_htext` (16 bit each) = 12 + 22 = 34 bytes. [read: G 2003-2019; E obdefs.h (14 members)]
- CONFLICT: tos.hyp 8.27.19 lists a 15th member `ib_resvd` (16 bit; "unused, but written by most resource construction set programs"), which would make 36 bytes. G and E do not have it. The spec names tos.hyp first. The real file decides: in `rsrc/icons/b&w/icons.rsc` (classic header, vrsn 0) the probes give `rsh_nib` = 99 (0x63), `rsh_iconblk` = 2468 (0x09A4), `rsh_bitblk` = 5834 (0x16CA). 5834 - 2468 = 3366 = 99 * 34 (with 36 it would be 3564). So the ICONBLK table of that file has a 34-byte stride. [confirmed, F; assumes the BITBLK table directly follows the ICONBLK table]
- The same 34 bytes fit the CICONBLK head (finding 3): the real file has the count long at +34. [confirmed, F]
- The pointer fields `ib_pmask`, `ib_pdata`, `ib_ptext` inside a CICONBLK are 0 in the real file (first 12 bytes of two checked records). Loaders ignore them and compute places sequentially. [read: W, E; confirmed for two records, F]

### 2. Extended header and extension array

- WinDom names the versions `NRSC_CIBK` = 4 and `NRSC_LONG` = 3. [read: W globals.h 836-837]
- `rsh_vrsn == 3`: header RSXHDR with 32-bit fields: `rsh_vrsn` and `rsh_extvrsn` (16 bit each, `rsh_extvrsn` unused, filled with a tool tag 'IN', 'RM' or 'OR'), then 32-bit offsets `rsh_object, rsh_tedinfo, rsh_iconblk, rsh_bitblk, rsh_frstr, rsh_string, rsh_imdata, rsh_frimg, rsh_trindex`, then 32-bit counts `rsh_nobs, rsh_ntree, rsh_nted, rsh_nib, rsh_nbb, rsh_nstring, rsh_nimages`, then 32-bit `rsh_rssize`. [read: T; W globals.h 809-829 for the beginning, the middle fields were not displayed in my output]. Not checked in a real file: none in `rsrc/` has vrsn 3 among those probed.
- "vrsn 4" is the classic 16-bit header (RSHDR) with bit 2 of `rsh_vrsn` set; `rsh_rssize` is then not the file size but the offset of the extension array. [read: E, test `(hdr->rsh_vrsn & NEW_FORMAT_RSC)` and `hdr + rsh_rssize`; W rsrc_xload.c 159-164; T: "In the newer format files this value can be used as an offset to the extension array"]
  - The numeric value of `NEW_FORMAT_RSC` was not seen in E. W uses `NRSC_CIBK` = 4.
  - The tests differ: E tests the bit, W tests `== 4` (after `rsh_vrsn > 1` and `file length > rsh_rssize`). For vrsn 5-7 W's code takes the vrsn-3 branch pointer (`xhead`), which is unset unless vrsn is 3 (derived from W 63-65 and 159-164). Which vrsn values occur in practice: unconfirmed.
- Extension array at file offset `rsh_rssize`, big-endian 32-bit longs. [read: E, comment "locate extension array, which has the following format (all longs)"]
  - `[0]` true length of the RSC file
  - `[1]` offset of the CICON table; `-1L` => none (E returns NULL for 0 or -1)
  - `[2]...` other extensions
  - `[n]` 0L ends the array
  W calls these fields `rlen` and `cicon_offset` (NRSHDR, globals.h 831-834). [read]
- Real file `rsrc/icons/colortos/icons.rsc`: vrsn = 4; `rsh_rssize` = 6440 (0x1928); long `[0]` = bytes 0, nonzero, nonzero, nonzero (so >= 65536; exact value not determined); long `[1]` = 0x00001934 = 6452; long `[2]` (offset 6448) = 0. The array is exactly three longs `rlen, cicon_offset, 0`, and the table begins right behind it (6440 + 12 = 6452). [confirmed, F]
- `icons/small/icons.rsc` and `icons/big/icons.rsc`: vrsn low byte = 4 (high byte not probed); nothing else probed. `icons/b&w`, `icons/STMID`, `thing/thing.rsc`, `thgicn/thgicn.rsc`: vrsn = 0 (both bytes for b&w, colortos, thing, STMID). The other 24 `.rsc` files were not probed. [confirmed, F]
- A 16-bit `rsh_rssize` cannot address beyond 65535; the colour data then lies behind the 64 KB main part. [derived from T "64 kbyte maximum" and the field width]

### 3. Colour icon table and CICONBLK records

- Table at `extarray[1]`: consecutive 32-bit values, one per CICONBLK, terminated by -1 (0xFFFFFFFF). The first CICONBLK record starts immediately after the -1 long. [read: E ("entries counted until -1", "CICON data area starts immediately after the terminator"); W rsrc_xload.c 165-172]
  - E and W differ: W requires the entries to be 0 and sets `ncib = 0` (no colour icons) if the first non-zero long is not -1. E counts up to -1 and then overwrites each entry with a pointer. Both treat the entries as placeholders. [read]
  - Real file `colortos/icons.rsc`: table at 6452, first long 0; the first -1 long is at 6452 + 71*4 = 6736 (no -1 at index <= 70, one at index <= 71), so 71 CICONBLK records. The entries in between were not checked one by one for 0. [confirmed for count and terminator, F]
- A `G_CICON` object's `ob_spec` is the index into this table. [read: E `fix_objects`; W rsrc_xload.c 218-219] Records have variable size, so record i is found by walking the records before it. [derived]
- CICONBLK record in the file, big-endian:

  | Offset | Size | Content |
  |---|---|---|
  | 0 | 34 | ICONBLK (finding 1), pointer fields 0 |
  | 34 | 4 | long: number of CICON entries (the `mainlist` field; overwritten by a pointer in memory) |
  | 38 | `M` | mono data, `M = (ib_wicon/8) * ib_hicon` bytes |
  | 38+M | `M` | mono mask |
  | 38+2M | 12 | icon text, fixed 12-byte area |
  | 50+2M | | first CICON if count > 0; otherwise the next CICONBLK starts here |

  [read: E ("number of colour icons for this CICONBLK", `q += 12/2` "length of icon text"); W rsrc_xload.c 172-205 (`iclen = wicon/8*hicon`, `p += 12`). The 38 is 34 + 4, derived.]
  Real file, first record at 6740: pointers 0, `ib_wicon` = 32, `ib_hicon` = 32, long at offset 6774 = 1 (bytes 0,0,0,1). [confirmed, F]
- CICON entry in the file:

  | Offset | Size | Content |
  |---|---|---|
  | 0 | 2 | `num_planes` |
  | 2 | 4 | `col_data` (not used as a pointer by the loaders) |
  | 6 | 4 | `col_mask` |
  | 10 | 4 | `sel_data`: non-zero = selected data and mask follow; 0 = absent |
  | 14 | 4 | `sel_mask` |
  | 18 | 4 | `next_res`: 1 = another CICON follows; 0 on the last |
  | 22 | `P*M` | col_data (`P` = num_planes) |
  | 22+P*M | `M` | col_mask (1 plane) |
  | then | `P*M` | sel_data, only if `sel_data` != 0 |
  | then | `M` | sel_mask, only if `sel_data` != 0 |

  [read: G 2033-2041 (field order); E (sizes in WORDs `mono_words*num_planes` and `mono_words`, conditional selected part, "if (p->next_res == (CICON *)1L) /* more CICONs follow */"); W rsrc_xload.c 187-203 (same sizes; loop by count)]. The 22 = 2 + 5*4 is derived from the struct with 32-bit pointers.
  Real file, first record: CICON at 6740 + 38 + 128 + 128 + 12 = 7046: `num_planes` = 4; long at +10 (7056) = 1 (selected data present); long at +18 (7064) = 0 (last entry). The next CICONBLK, computed as 7046 + 22 + 4*128 + 128 + 4*128 + 128 = 8348, starts with 12 zero bytes and has `ib_wicon` = 48, `ib_hicon` = 32 (so the second icon differs from the first); its count long at 8382 = bytes 0,0,0,n with n in 1..8. The size formula reproduces the record boundary exactly. [confirmed, F]
- Chain: W loops by the count of the CICONBLK; E uses the count and the `next_res == 1` marker. Neither follows a file offset in `next_res`. [read: W 185-203, E] So a chain walk in a parser is bounded by the count read from the file and by the file size. [derived]
- Width: both loaders compute `ib_wicon/16` (words per row) and `ib_wicon/8` (bytes). A width that is not a multiple of 16 makes these inconsistent; neither loader guards it. T states no multiple-of-16 rule for ICONBLK (only for BITBLK: `bi_wb` even). The two real records seen have widths 32 and 48. Behaviour for other widths: unconfirmed. [read E, W]

### 4. Planar layout, mask, select

- Colour data is "in standard form" (MFDB standard format). [read: T 8.27.7, comment of `col_data`; G 2036]
- T does not state plane order or bit order. From the loaders:
  - Planes lie one after the other: plane k begins at word offset `k * W`, `W = (width/16)*height`. [read: W cicon.c 462-497 (`mul[np] = np*len`); E (`num_planes * mono_words`)]
  - Within a word, bit 15 (0x8000) is the leftmost pixel. [read: W cicon.c `std_to_byte`, `(back[np] & 0x8000)` taken first]
  - Pixel value = sum over planes of `bit(plane np) << np`, plane 0 is the lowest bit. [read: W cicon.c 489-493 and 575-577]
  - Words are big-endian (68000 file). [derived from the platform]
  No picture was compared. [unconfirmed against an image]
- Mask: one plane, same row layout as one data plane (`M` bytes). Bit 1 = pixel belongs to the icon (opaque); bit 0 = transparent. [derived: E gemgraf.c paints the mask by `vrt_cpyfm` in `MD_TRANS` (set bits painted), then ORs the colour data on top (`S_OR_D`); E `expand_cicondata` ANDs the data with the mask; W does the same sequence. T 8.27.19 says the mono icon is drawn by "ANDing the icon background with the mask, then ORing with the data" and does not state the bit values.]
- Selected: if `sel_data` != 0 the selected image has its own data and mask in the same format. If absent, the AES draws the normal data, then darkens it with the mask AND-ed with a row pattern (even rows 0x5555, odd rows 0xAAAA) painted in black. [read: E `dither_mask`; W cicon.c 134-148 (same pattern)]
- Mono icon (G_ICON and the `monoblk` part): bit 1 of `ib_pdata` is painted in the foreground colour (`ib_char` bits 15-12), bit 0 inside the mask in the background colour (bits 11-8), outside the mask nothing; character in bits 7-0. [derived: E `gr_gblt(pmask, bgcol, fgcol)` and `gr_gblt(pdata, fgcol, bgcol)`; T gives the bit fields of `ib_char`] The colours are VDI pens 0-15. Which colours to use in a PNG of a mono icon is a design decision; the sources do not answer it.
- The SPEC.md section 10 line "mask bit 1 = opaque; mono data bit 1 = black" agrees with the derivation for a default colour word (foreground = pen 1 = black). [derived]

### 5. VDI colours, 1 to 8 planes

- Pen names: 0 WHITE, 1 BLACK, 2 RED, 3 GREEN, 4 BLUE, 5 CYAN, 6 YELLOW, 7 MAGENTA, 8 LWHITE (light grey), 9 LBLACK (grey), 10 LRED, 11 LGREEN, 12 LBLUE, 13 LCYAN, 14 LYELLOW, 15 LMAGENTA. [read: G 1830-1845; the gemlib comments for 10-15 say "dark ..."]
- tos.hyp lists no default RGB values. `vs_color` takes 0-1000 per channel; "the first 16 colour numbers should not be altered, as these are used by the AES". [read: T vdi_attribute.html]
- Default RGB (0-1000) as in EmuTOS `vdi_col.c` for pens 0-15:

  | Pen | ST | TT | Falcon/VIDEL |
  |---|---|---|---|
  | 0 | 1000,1000,1000 | same | same |
  | 1 | 0,0,0 | same | same |
  | 2 | 1000,0,0 | same | same |
  | 3 | 0,1000,0 | same | same |
  | 4 | 0,0,1000 | same | same |
  | 5 | 0,1000,1000 | same | same |
  | 6 | 1000,1000,0 | same | same |
  | 7 | 1000,0,1000 | same | same |
  | 8 | 714,714,714 | 667,667,667 | 733,733,733 |
  | 9 | 428,428,428 | 400,400,400 | 533,533,533 |
  | 10 | 1000,428,428 | 1000,600,600 | 667,0,0 |
  | 11 | 428,1000,428 | 600,1000,600 | 0,667,0 |
  | 12 | 428,428,1000 | 600,600,1000 | 0,0,667 |
  | 13 | 428,1000,1000 | 600,1000,1000 | 0,667,667 |
  | 14 | 1000,1000,428 | 1000,1000,600 | 667,667,0 |
  | 15 | 1000,428,1000 | 1000,600,1000 | 667,0,667 |

  [read: E `st_palette`, `tt_palette1`, `videl_palette1`, via a fetch summary; re-check against the source before use.] The palette differs per machine for pens 8-15, so "the" VDI palette is not unique. [read]
- Pens 16-255: only defined for TT and VIDEL in E (`tt_palette2`, `videl_palette2`, 240 entries each, identical; begins with a 16-step grey ramp 1000, 933, ..., 67, 0, then a hue sweep starting 1000,0,0 / 1000,0,67 / 1000,0,133; ends with 1000,1000,1000 and 0,0,0). The full table was not obtainable through the fetch tool. On ST/STe E does not initialise them. [read, partial; full values open]
- Pixel value (plane bits of an icon) versus pen: E's `vr_trnfm` only shuffles bits; only for more than 8 planes does the code map pen indices through the palette. So icon pixel values for <= 8 planes are hardware register numbers. [read: E summary; derived for the consequence]
  - E: `MAP_COL_ROM[16] = {0,15,1,2,4,6,3,5,7,8,9,10,12,14,11,13}` is the table pen -> hardware register; `MAP_COL[1] = numcolors-1` (black is the last register); with the extended palette `MAP_COL[i] = i` for 16..254 and `MAP_COL[255] = 15`. Register -> pen is the inverse. [read: E vdi_col.c]
  - Derived result for the first 16 pens: 1 plane: pixel 0 white, 1 black. 2 planes: 0 white, 1 red, 2 green, 3 black. 4 planes: pixel 0 white(pen 0), 1 red(2), 2 green(3), 3 yellow(6), 4 blue(4), 5 magenta(7), 6 cyan(5), 7 pen 8, 8 pen 9, 9 pen 10, 10 pen 11, 11 pen 14, 12 pen 12, 13 pen 15, 14 pen 13, 15 black (pen 1). At 8 planes registers 0-14 follow the same inverse, register 15 = pen 255, pixel 255 = pen 1 (black).
  - WinDom's table (hardware pixel -> pen) is `{0,2,3,6,4,7,5,8,9,10,11,14,12,15,13,16}`; it agrees with E's inverse for pixels 0-14. For pixel 15 W's table says 16 where E gives pen 255 (8 planes). W uses it only in its 8-plane-and-more branch (`xfill_farbtbl`, `app->nplanes >= 8`): for pixels 16-254 W takes pen `p+1` (`vq_color(color + 1)`) and pixel 255 is pen 1, where E uses pen = pixel for 16..254 and pen 255 = register 15. [read both; W cicon.c 194-215, E vdi_col.c] They disagree for 8 planes. Which one matches the icons in `rsrc/` cannot be settled from the sources. OPEN.
- 5, 6 and 7 planes: E has no separate rule. With `MAP_COL[1] = numcolors-1` black would be register 31/63/127, and the extended-pen rule `MAP_COL[i] = i` for 16..254 collides with it for small `numcolors`. [derived; no source covers icons with 5-7 planes]

### 6. 16/24/32 bit colour icons, 9-15 planes

- T: CICON has `num_planes` ("Number of planes for the following data") with no stated limit; no true colour pixel format is described. [read: T 8.27.7]
- E: more than 8 planes appear only as the plane count of the SCREEN. E `best_match` takes a file icon with the same plane count as the screen, or the largest below it; for a screen with more than 8 planes each pixel is mapped through the palette. [read: E summary]
- W: on a screen with more than 8 planes W looks only at CICONs with at most 4 planes (`find_planes = 4`) and converts; its `xfix_cicon` reads file data only for `old_planes <= 8`. [read: W cicon.c 78-82, 465-468]
- No source describes a 16, 24 or 32 plane CICON in a file, nor a pixel format (R5G6B5? RGB? plane order?). Unknown. With N planes in standard format a pixel would be N plane bits; how those form R, G, B is not stated in any source read. [unconfirmed]
- 9-15 planes: no statement in any source. The size formula works for any `num_planes`; neither loader forbids it. [derived]
- The owner's view (decision d): at most 8 planes in real files; 9-15 gives message and non-zero exit. Nothing contradicts it. Nothing supports 16/24/32 either, but SPEC.md AC-3 asks for them: see Open.
- No real file was checked for `num_planes` > 8; only one CICON (4 planes) was read. [open]

## What the findings rule out

- The formula `rss + spec * sizeof(CICONBLK)` (legacy/main.c:168; SPEC.md section 10) cannot work: `spec` is a table index and the records have variable size.
- In the legacy struct `CICON` the field order and size (22 bytes) are right, but `next` is not an offset to follow, and `mainlist` is a count, not an offset.
- The legacy 16-plane path (`legacy/main.c:89-106`, R5G6B5, row stride `w*2`) has no support in any source read.
- A 36-byte ICONBLK (tos.hyp `ib_resvd`) is ruled out for the ICONBLK table of `b&w/icons.rsc` and for the CICONBLK head of `colortos/icons.rsc`.

## Open

1. Default RGB of pens 16-255 and the pixel-to-pen mapping at 8 planes: E and W disagree, tos.hyp is silent. SPEC.md section 10 requires "the real VDI palette" for 16-255. Needs an owner decision on the reference, or a comparison with a known picture of a real icon.
2. Existence and pixel format of 16/24/32 bit colour icons (AC-3 asks for them; no source). Owner statement: at most 8 planes.
3. Behaviour for `ib_wicon` not a multiple of 16.
4. The vrsn 3 (RSXHDR) layout and the vrsn values 5-7 were not checked against a file.
5. Whether all table entries before the -1 are 0 in real files; whether any CICON in `rsrc/` has more than 8 planes (needs a full walk of the files with a hex tool).
6. The numeric value of EmuTOS `NEW_FORMAT_RSC`.
7. Real-file checks were byte probes for `colortos/icons.rsc` (header, extension array, table, first two records) and `b&w/icons.rsc` (header only). A tester or implementer with a shell should dump the records of each vrsn 4 file to confirm sizes and the value of `rlen`.
8. tos.hyp lists `ib_resvd`; the real files seen use a 34-byte ICONBLK. Other tools' files might differ: not checked.
