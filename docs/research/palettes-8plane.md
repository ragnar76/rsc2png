# 8-plane palette candidates: pal/gem.pal and pal/nvdi.pal

Researcher note, 2026-12-22. Spec: SPEC.md section 10 ("real VDI palette" for pens 16-255). Follows `docs/research/colour-icons.md` (Open 1).

## Question

Which 256-colour palette (8 planes) should colour icons use? The owner supplied two untracked files, `pal/gem.pal` and `pal/nvdi.pal`. Asked: (1) file format of each; (2) table of all 256 entries per file; (3) entry-by-entry comparison; (4) pen order and how a pixel value maps to an entry; (5) comparison with the EmuTOS and WinDom tables; (6) which to name as the reference.

## Answer (short)

- (1) Format: CONFIRMED. Both files are exactly 1540 bytes = 4-byte magic `PA01` + 256 entries x 3 big-endian 16-bit words (R, G, B), range 0..1000 (VDI `vs_color` scale). No trailer.
- (2) The two 256-entry tables are NOT in this note. The tools available to me (no shell; the search tool refuses patterns with a NUL byte, shows bytes >= 0x80 as one replacement character, and gives one yes/no bit per probe) cannot read 1536 bytes per file exactly. Faking the tables would be worse than leaving them out. The command to dump them is under "How to finish the tables".
- (3) Comparison: only DERIVED, from lossy byte-run listings. The two files look the same over a long middle stretch and differ in pens 0-15 (more than the first few pens), in a few entries in the middle and in the last ~16 entries. No counts.
- (4) Pen order: gem.pal pens 0, 8, 9, 10 are CONFIRMED to follow VDI pen order (0 white, 8 light grey, 9 dark grey, 10 light red); pens 1-7 are derived. nvdi.pal: pen 0 white CONFIRMED; pens 1-4 derived as black/red/green/blue; pen 5 and later differ from gem.pal and are NOT resolved.
- (5) Neither file starts pen 16 with the EmuTOS `tt_palette2` grey ramp (pen 16 = 1000,1000,1000): CONFIRMED for the first word of both files. So neither file equals the EmuTOS pens-16-255 table in that order. No comparison with WinDom was possible (see below).
- (6) No recommendation can be given yet; the tables must be dumped first. Facts that matter for the owner's decision are listed under "Unclear".

## Sources and versions

| Id | Source | Version |
|---|---|---|
| F1 | `pal/gem.pal` | untracked file in the working tree, 2026-12-22, not committed. Licence/origin: could not be determined (no text in the file besides `PA01`). |
| F2 | `pal/nvdi.pal` | same; origin and licence unknown. The file name is the only hint that it comes from NVDI. |
| E | EmuTOS `vdi/vdi_col.c`, `tt_palette2` (240 entries, lines 65-127 as reported) via raw.githubusercontent.com master | master on 2026-12-22, NOT pinned to a commit; fetched through a summarising tool, so second-hand. |
| P | paulwratt.github.io/programmers-palettes (index page of the Atari section) | fetched 2026-12-22; only an index. It names a "default VDI" 256 palette ("mathematically generated, looks dark") and an "alternate VDI" palette ("more common, many pastel colours") for Atari ST/Falcon/ARAnyM, and the formats Control Panel .PAL, X-Control .PAL, Z-Control .PAL. The data pages returned 404 or no values. It does not mention `PA01`. |

## Method (how I know)

No shell. Bytes were inspected with the Grep tool in byte mode (`(?s-u)`, anchored with `\A`, count mode). Each such probe answers "does the file match this byte pattern". Constraints seen: patterns containing a NUL byte are refused, so NUL words cannot be tested directly; content output shows non-NUL runs only, bytes >= 0x80 appear as one replacement character each, and bytes 0x01-0x1F are invisible. Anyone with `xxd` should re-check everything below.

## Findings

### 1. File format (both files)

- Length 1540 bytes. [confirmed: `\A.{1540}\z` matches, 1542 and 1544 do not; both files]
- Magic `PA01` at offset 0. [confirmed: first run of non-NUL bytes is `PA01` followed by the bytes of entry 0; both files]
- Entry 0 at offset 4 = `03 E8 03 E8 03 E8`. [confirmed: `\A.{4}\x03\xe8\x03\xe8\x03\xe8` matches in both files]
- Hence: 4 + 256 x 6 = 1540. Entry n at offset `4 + 6n`: three 16-bit big-endian words R, G, B. [derived from size and the entry-0 bytes; R-G-B order confirmed by gem.pal pen 10, see 4; value 0x03E8 = 1000 means the scale is 0..1000]
- Value range 0..1000 as in `vs_color`, not 0..255. [confirmed for the value 1000; other values seen (gem.pal 0x029B-ish, 0x014D-ish, 0x01AC-ish) are all <= 1000. No value above 1000 was seen but not exhaustively checked: derived]
- No trailer: the last byte (offset 1539) and the byte at 1537 are 0, and the size fits exactly. [confirmed for gem.pal; nvdi.pal not probed at the end, size fits]
- Magic meaning, version and whether other tools write the same layout: unknown. [unconfirmed]

### 2. Tables of 256 entries

Not produced. See "How to finish the tables". Exact values that WERE read (all other values are unread):

| File | Entry | Value (0..1000) | Basis |
|---|---|---|---|
| both | 0 | 1000,1000,1000 | confirmed |
| gem.pal | 8 | 666 or 667 on all three channels (words `02 9A`/`02 9B`) | confirmed (probe with +-1 tolerance) |
| gem.pal | 9 | 333 or 334 on all three channels (words `01 4C`..`01 4E`) | confirmed (+-1); the printable byte 0x4D ('M') is seen in the run listing, so 333 |
| gem.pal | 10 | R = 1000; G = a word `01 80`..`01 FF` (384..511) | confirmed |
| nvdi.pal | 5 | R word = `00 66` low byte 0x66 with unknown high byte (the run listing shows `f` as first byte of the run, so high byte is 0: R = 102) | derived/partly confirmed (probe: byte at offset 35 is 0x66) |
| both | 16 | R is NOT 1000 | confirmed |

### 3. Comparison of the two files

- Method: the lists of non-NUL byte runs of both files (200+ runs each) were compared line by line. Lossy: high bytes look alike. [derived]
- Pens 0-15: the listings differ. gem.pal has 8 runs before the long stretch, nvdi.pal has 13, so nvdi.pal has a different set of non-zero words in pens 0-15 (it has a byte 0x66 'f' and 0x53 'S' in them, gem.pal has 0x4D 'M'). [derived]
- Pens 16-255: from the run 'X', ' ' (bytes 0x58, 0x20) after the first block in gem.pal and the same two runs in nvdi.pal, the two listings are equal for a long stretch, with ONE visible difference in the middle (gem.pal has a run `X` appended to a run where nvdi.pal has none: one or more words differ) and a clearly different tail (gem.pal ends with `...bbb...XXX...MMM`, bytes 0x62/0x58/0x4D, then a group of newline bytes and `B B B` = three words 0x0042 = 66 and a final black entry; nvdi.pal's tail contains bytes 0x2E '.' and 0x66 'f' and a long run of ~13 non-zero bytes). [derived; equal listings do not prove equal values]
- Counts of identical and different pens: not available. [unconfirmed]

### 4. Pen order and pixel mapping

- The first 16 colours of gem.pal follow the VDI order with 0 white, 1 black, 2 red, 3 green, 4 blue, 5 cyan, 6 yellow, 7 magenta, 8 light grey, 9 dark grey, 10 light red ...: the run listing of pens 0-9 matches exactly that sequence (a run of 3 words for white, none for black, single-channel runs for red/green/blue, a merged cyan+yellow run, ...), and probes confirm pen 8 (about 667 grey), pen 9 (about 333 grey), pen 10 (R 1000, G 384..511). Hardware (xbios) order would put red at register 1 with a different grey placement. [confirmed for pens 0, 8, 9, 10-R; derived for 1-7]
- Pen names: gemlib `mt_gem.h.in` 1830-1845 (read in `colour-icons.md`): 0 WHITE, 1 BLACK, 2 RED, 3 GREEN, 4 BLUE, 5 CYAN, 6 YELLOW, 7 MAGENTA, 8 LWHITE, 9 LBLACK, 10 LRED ... 15 LMAGENTA. [read, second-hand via the earlier note]
- nvdi.pal: pens 0-4 derived as in gem.pal; from pen 5 the listing differs (R of pen 5 is about 102, not 0). Whether nvdi.pal is in VDI order is NOT settled. [unconfirmed]
- Pixel to entry: the file has no mapping information. If the file is in VDI pen order, "entry index = VDI pen number". Whether colour-icon pixel values 0..255 are VDI pen numbers or hardware register numbers is the question of `colour-icons.md` section 5 (EmuTOS `MAP_COL`, WinDom `xfill_farbtbl`); it is NOT answered by these files. [open]

### 5. Comparison with EmuTOS and WinDom

- EmuTOS `tt_palette2` as reported by the fetch tool (240 entries, i.e. pens 16..255, second-hand): pens 16-31 grey ramp 1000, 933, ..., 67, 0; then rings of 16, 15, 15, 15, 15, 14 entries at level maximum 1000 (all steps of 1000/15), then rings with maximum 733 (66 entries), 467 (42 entries), 267 (24 entries); last two entries 1000,1000,1000 and 0,0,0. The counts add up to 240. [read via fetch tool, second-hand]
- gem.pal and nvdi.pal pen 16 R word is not 1000: so neither equals that table from pen 16 on. [confirmed for the first word]
- Both files use values of the 1000*k/15 family (gem.pal 0x42 = 66, 0x4D = 77 low byte of 333, 0x58 = 600 etc. in the listing), which is the family EmuTOS uses (67 versus 66: floor versus round differs). [derived from run listings, low bytes only]
- WinDom: its palette comes from `vq_color` at run time (colour-icons.md section 5), not from a table in the source: nothing to compare. [derived from the earlier note]
- Entry-by-entry comparison with E: not possible without the 256-entry dumps. [unconfirmed]

## How to finish the tables

Anyone with a shell can produce the missing tables in one go. Example for a Python run by the owner, which prints index and R,G,B in 0..1000 and in 0..255 (round(v*255/1000)):

```
python3 -c "import struct,sys
for f in ('pal/gem.pal','pal/nvdi.pal'):
    d=open(f,'rb').read(); print(f,len(d),d[:4])
    for i in range(256):
        r,g,b=struct.unpack('>3H',d[4+6*i:10+6*i]); print(i,r,g,b,[round(v*255/1000) for v in (r,g,b)])"
```

The preview PNG per palette could not be made: no tool to write or convert images is available to me.

## Unclear / for the owner

1. The two 256-entry tables (needs the dump above).
2. Whether the files really differ in pens 16-255 or only in pens 0-15 and the last ~16 entries (my run listings say: mostly the latter, but the listing is lossy).
3. Origin and licence of both files (none stated); whether `nvdi.pal` really is NVDI's palette and whether `gem.pal` is Atari's.
4. Pen-versus-register question for pixel values (see 4).
5. The decision between the two palettes and between rounding variants (66 versus 67) is the owner's. SPEC.md section 10 asks for "the real VDI palette": neither file's provenance is documented, and neither equals the EmuTOS table in order.
