# 8-plane palette candidates: pal/gem.pal and pal/nvdi.pal

Researcher note, 2026-12-22 (second version, replaces the earlier BLOCKED version). Spec: SPEC.md section 10. Follows `docs/research/colour-icons.md` section 5 and Open 1.

## Question

Which 256-colour palette (8 planes) can colour icons use? The owner supplied two files, `pal/gem.pal` and `pal/nvdi.pal`, and an exact dump of both: `docs/research/palettes-8plane-dump.txt`. Asked: (1) verify the dump; (2) both 256-entry tables; (3) exact comparison; (4) pen order; (5) comparison with EmuTOS and any generated scheme; (6) facts for embedding; open questions.

Owner decision already taken (not mine): both palettes are embedded and selectable by `--pal gem|nvdi`, default `gem`. This note gives facts only, no ranking.

## Answer (short)

- The dump is complete: 514 lines, 2 headers + 2 x 256 entries, both headers `1540 b'PA01'`. [confirmed]
- `gem.pal` is fully regular and in VDI pen order: pens 0-15 = the 16 standard VDI colours, pens 16-231 = a 6x6x6 colour cube (levels 0, 200, ..., 1000, red outermost, blue innermost), pens 232-239 = the 8 cube corners, pens 240-255 = 16-step grey ramp 1000 down to 0 in steps of 1000/15 rounded down. [confirmed from the dump, structure derived]
- `nvdi.pal` is in VDI pen order for pens 0-4 and 6, has odd values in pens 5, 7, 14, has pens 8-15 as half-intensity (502) colours, and from pen 16 to 229 contains the same cube as `gem.pal` shifted by ONE pen (nvdi pen p = gem pen p+1), with a swap/defect at pens 60 and 248; pens 230-255 are ramps of single colours and greys. [confirmed + derived]
- Exact comparison at the same pen: 7 of 256 pens are identical (0, 1, 2, 3, 4, 6, 255), 249 differ. Pens 0-15: 6 identical, 10 differ. Pens 16-239: 0 identical, 224 differ. Pens 240-255: 1 identical (255), 15 differ. The earlier note's "equal over a long stretch" was wrong: the stretch is equal only after a shift by one pen. [confirmed]
- Neither file equals the EmuTOS `tt_palette2` at pens 16-255 (1 identical pen each, pen 255 black). [derived from a second-hand transcription]
- Origin and licence: nothing in the data. [unconfirmed]
- Which pixel value of a colour icon selects which entry (VDI pen or hardware register) is still open; the files do not answer it.

## Sources and versions

| Id | Source | Version |
|---|---|---|
| D | `docs/research/palettes-8plane-dump.txt` (owner's dump of `pal/gem.pal` and `pal/nvdi.pal`) | untracked-then-committed with this note, 2026-12-22; not produced by me. Line numbers below refer to it. |
| F1, F2 | `pal/gem.pal`, `pal/nvdi.pal` | working tree, 2026-12-22, untracked, not committed. |
| G | `ref/gemlib/mt_gem.h.in` lines 1830-1845 (pen names) | as cited in `colour-icons.md`; second-hand through that note. |
| C | `docs/research/colour-icons.md` section 5 (EmuTOS `MAP_COL_ROM`, WinDom pixel table, EmuTOS pens 0-15) | repository note, read now. |
| E | EmuTOS `vdi/vdi_col.c`, `tt_palette2`, via `raw.githubusercontent.com/emutos/emutos/master/vdi/vdi_col.c` | master on 2026-12-22, NOT pinned to a commit. Header: "Copyright (C) 2005-2025 The EmuTOS development team", GPL version 2 or later. Fetched through a summarising tool in three chunks of 80 entries; SECOND-HAND, transcription not verified against the file. |
| P | paulwratt.github.io/programmers-palettes (index page) | fetched earlier today; index only, no values. |

I have no shell and no image tool: all arithmetic below was done by reading the dump. I cannot create images (no preview PNG). Each statement is marked confirmed (dump line given), derived, or unconfirmed.

## Findings

### 1. The dump is complete [confirmed]

- 514 lines. Line 1: `pal/gem.pal 1540 b'PA01'`. Lines 2-257: indices 0..255 in order, one line each (pen = line - 2). Line 258: `pal/nvdi.pal 1540 b'PA01'`. Lines 259-514: indices 0..255 (pen = line - 259).
- Length 1540 = 4 + 256 x 6 and magic `PA01` for both: this replaces the earlier derived statements (format: 4-byte magic, 256 x (R, G, B) big-endian 16-bit words, scale 0..1000).
- Largest value in both tables is 1000, smallest 0: no value above the `vs_color` scale. [confirmed by reading all 512 lines]
- The `[r255, g255, b255]` column of the dump equals round(v x 255 / 1000) in every line spot-checked (for example 333 -> 85, 666 -> 170, 953 -> 243, 102 -> 26, 502 -> 128). [confirmed on the lines named; the full column was read, no deviation seen]

### 2. Structure of gem.pal [confirmed from D lines 2-257, structure derived]

- Pens 0-15 (lines 2-17): 0 white 1000,1000,1000; 1 black; 2 red; 3 green; 4 blue; 5 cyan 0,1000,1000; 6 yellow; 7 magenta; 8 grey 666,666,666; 9 grey 333,333,333; 10 1000,500,500; 11 500,1000,500; 12 500,500,1000; 13 500,1000,1000; 14 1000,1000,500; 15 1000,500,1000.
- Pens 16-231 (lines 18-233): cube, entry = 16 + 36 r + 6 g + b with r, g, b in 0..5 and channel value = 200 x level (0..255: 0, 51, 102, 153, 204, 255). Example: pen 16 = 0,0,0; pen 17 = 0,0,200; pen 22 = 0,200,0; pen 52 = 200,0,0; pen 231 = 1000,1000,1000. [derived; every one of the 216 lines follows the formula]
- Pens 232-239 (lines 234-241): 232 black, 233 blue, 234 green, 235 cyan, 236 red, 237 magenta, 238 yellow, 239 white: index bits r g b with b the lowest bit. These are the 8 cube corners again (duplicates of pens 16, 21, 46, 51, 196, 201, 226, 231). [derived]
- Pens 240-255 (lines 242-257): grey ramp 1000, 933, 866, 800, 733, 666, 600, 533, 466, 400, 333, 266, 200, 133, 66, 0. These are 1000 x (255-pen... 15-k)/15 rounded DOWN (866 not 867, 666 not 667, 66 not 67). [derived]
- Hence the whole file is generated by formula; no hand-picked entry. [derived]

### 3. Structure of nvdi.pal [confirmed from D lines 259-514, structure derived]

- Pens 0-4 and 6 equal gem.pal: white, black, red, green, blue, yellow (lines 259-263, 265).
- Pen 5 = 102,796,733 (255: 26,203,187), not cyan; pen 7 = 902,200,600 (230,51,153), not magenta (lines 264, 266).
- Pen 8 = 851 grey (217), pen 9 = 502 grey (128) (lines 267-268).
- Pens 10, 11, 12, 13, 15 = 502,0,0 / 0,502,0 / 0,0,502 / 0,502,502 / 502,0,502, i.e. half-intensity (128) colours in the slots that gem.pal fills with pastel colours. Pen 14 = 714,635,224 (182,162,57), olive, not a plain half yellow (lines 269-274).
- Pens 16-229 (lines 275-488): the cube of gem.pal WITHOUT its first entry (0,0,0) and without its last entry (1000,1000,1000), i.e. nvdi pen p = gem pen p+1 for every p in 16..229 except p = 60. [derived; checked at the block boundaries 16, 21, 50/51, 229/230 and along the whole run]
- Pens 60 and 248: pen 60 = 0,0,753 (255: 0,0,192) where the shifted cube would give 200,200,600; pen 248 = 200,200,600 where the blue ramp below would give 753. The two entries look swapped. [derived; line 319 and line 507]
- Pens 230-249: single-colour ramps with values 953, 902, 753, 702, 502, 302, 102 (255: 243, 230, 192, 179, 128, 77, 26): red at pens 230-236, green at 237-243, blue at 244-249 (102, 302, 502, 702, [248 swapped], 902; the 953 step of blue is missing, six entries instead of seven). [derived; lines 489-508]
- Pens 250-254: greys 949, 902, 753, 702, 302 (255: 242, 230, 192, 179, 77); pen 255 black (lines 509-514). [confirmed]
- The odd values (953, 902, 753, 702, 502, 302, 102, 851, 949 and pens 5, 7, 14) are exactly v255 x 1000 / 255 for whole 8-bit values (243, 230, 192, 179, 128, 77, 26, 217, 242, ...); the cube levels 200 are 51 x 1000/255. So nvdi.pal was most likely produced from 8-bit colour values, gem.pal from the 0..1000 scale. [derived from arithmetic; the cause is unconfirmed]
- Pure white (1000,1000,1000) occurs only at pen 0; the cube's white corner is not present as a second entry. Black occurs at pens 1 and 255. [confirmed]
- All 216 gem.pal cube colours occur somewhere in nvdi.pal (white at pen 0, black at pens 1 and 255, the swapped entry 200,200,600 at pen 248, the other 213 at pens 16-229). [derived]

### 4. Exact comparison at the same pen (gem.pal versus nvdi.pal)

| Range | Pens | Identical | Different |
|---|---|---|---|
| 0-15 | 16 | 6 (0, 1, 2, 3, 4, 6) | 10 (5, 7, 8, 9, 10, 11, 12, 13, 14, 15) |
| 16-239 | 224 | 0 | 224 |
| 240-255 | 16 | 1 (255) | 15 (240-254) |
| all | 256 | 7 | 249 |

[confirmed from the tables below: every row compared]

- Differing pens 0-15: 5, 7, 8, 9, 10, 11, 12, 13, 14, 15. Largest single-channel difference: about 500 (pens 10-13, 15: pastel 500/1000 versus 0/502), pen 14 up to 365, pens 5, 7, 8, 9 below 400. [confirmed]
- Differing pens 16-239: all 224. In pens 16-229 (214 pens, shift by one): 178 pens differ in blue only, by +200 (nvdi - gem; 51 in 0..255); 30 pens differ by green +200 and blue -1000; 5 pens (51, 87, 123, 159, 195) by red +200, green -1000, blue -1000; pen 60 by red -200, green -200, blue +353. So the typical difference is one channel by 200, and the maximum is 1000. Pens 230-239: gem has the cube tail and corners, nvdi has the red/green ramp: differences up to 1000. [derived from lines named]
- Differing pens 240-254: grey ramp of gem against green/blue ramp and greys of nvdi, differences up to 1000 (pen 240: red 1000 versus 0, blue 1000 versus 0). [confirmed]
- "Same colour anywhere in the table" is a different question: see section 3 (all 216 cube colours are in both).
- Pen-shift fact relevant to the pixel mapping: C (section 5, last bullet) records that WinDom takes pen p+1 for pixels 16..254. With `gem.pal` indexed by pen p+1 the result equals `nvdi.pal` indexed by p for 16..229, except pen 60. [derived from the dump and C; whether this is the reason for the shift is unconfirmed]

### 5. Pen order

- gem.pal pens 0-15 match the VDI order of G (0 white, 1 black, 2 red, 3 green, 4 blue, 5 cyan, 6 yellow, 7 magenta, 8 light grey, 9 dark grey, 10 light red ... 15 light magenta) for all 16 entries: confirmed colour by colour (lines 2-17). Pens 10-15 are the pastel (500-mixed) versions, which is how the names read. [confirmed]
- Hardware order, from C (EmuTOS `MAP_COL_ROM`, pen -> register {0,15,1,2,4,6,3,5,7,8,9,10,12,14,11,13}): register 0 white, 1 red, 2 green, 3 yellow, 4 blue, 5 magenta, 6 cyan, 7 pen-8 grey, 8 pen-9 grey, ..., 15 black. Entries that decide: 1 (VDI black, hardware red), 3 (VDI green, hardware yellow), 6 (VDI yellow, hardware cyan), 15 (VDI light magenta, hardware black). gem.pal: 1 black, 3 green, 6 yellow, 15 pastel magenta: VDI order, not hardware. nvdi.pal: 1 black, 3 green, 6 yellow, 15 half magenta (502,0,502): also not hardware. [derived from D and C]
- nvdi.pal pens 0-4 and 6 are VDI order. Unclear: pen 5 (VDI cyan, hardware magenta) is 102,796,733, a green-cyan; pen 7 (VDI magenta, hardware light grey) is 902,200,600, a pink; pen 14 (VDI light yellow) is olive. These three do not match the expected colour in either order, so for them it is not clear which colour was intended. Pens 8-15 are half-intensity (like the EmuTOS Falcon column, 667 there, 502 here) rather than pastel. [derived; intent unconfirmed]
- Pen names: pen names 10-15 in gemlib are "dark ..." in the comments (C line 119), the names LRED etc. read "light"; the two files differ on exactly this (gem.pal pastel, nvdi.pal half-intensity). [read in C, second-hand]

### 6. Comparison with EmuTOS (pens 0-15 from C; pens 16-255 from the transcription of `tt_palette2`, second-hand)

- tt_palette2 structure (as transcribed): pens 16-31 grey ramp 1000 ... 67, 0 (16 entries, 1000/15 rounded to nearest: 933, 867, 733, 667 ...); pens 32-121 a hue ring at maximum 1000 (red -> magenta -> blue -> cyan -> green -> yellow -> back towards red, 90 entries, steps of about 67); pens 122-187 ring at maximum 733 (66 entries); pens 188-229 ring at 467 (42 entries); pens 230-253 ring at 267 (24 entries); pen 254 = 1000,1000,1000; pen 255 = 0,0,0. 16 + 90 + 66 + 42 + 24 + 2 = 240. [derived from E; second-hand]
- Same-pen matches pens 16-255: gem.pal 1 of 240 (pen 255); nvdi.pal 1 of 240 (pen 255). [derived from E and D; each pen group checked: no other pen has equal values]
- Same-pen matches pens 0-15: gem.pal 8 of 16 against the ST, TT and Falcon columns of C (pens 0-7); the pastel pens 8-15 are not equal to any column (gem 666/333/500 versus ST 714/428/428, TT 667/400/600, Falcon 733/533/667). nvdi.pal 6 of 16 against all three (pens 0, 1, 2, 3, 4, 6). [derived from C and D]
- Colours present in both (any pen): 38 tt_palette2 entries (36 distinct colours) are cube colours (levels 0, 200, ..., 1000) and so occur in both files: the 6 greys 1000, 800, 600, 400, 200, 0 of pens 16-31 (plus the duplicates at 254 and 255) and 30 entries of the first hue ring. The levels 67, 133, 267, 467, 733 etc. of EmuTOS are not in gem.pal (grey ramp: 66/133/266 versus 67/133/267: 133 coincides in the family but at other pens); nvdi.pal has 702 and 753, not 733. [derived; counts from the transcription]
- Scheme check: gem.pal IS a generated scheme (6x6x6 cube with 200 steps, corner list, grey ramp with floor rounding; section 2). nvdi.pal is the same cube shifted by one pen, with hand-looking additions (ramps, pens 5, 7, 14) and a swapped pair (pens 60/248). EmuTOS `tt_palette2` is a different generated scheme (hue ring plus grey ramp). The P index calls the "default VDI" palette "mathematically generated, looks dark" and the "alternate VDI" palette "more common, many pastel colours"; I cannot connect either file to these labels (no values on P). [derived; P unconfirmed]

### 7. Facts for the embedding (no recommendation)

- Owner labels: `gem.pal` = Atari TOS palette (default), `nvdi.pal` = NVDI palette. In the data: `gem.pal` is a clean formula palette whose pens 0-15 equal EmuTOS pens 0-7 and are pastel at 8-15 (as the TT column pens 8-15 in structure, different in value). `nvdi.pal` has 8-bit-derived values, hand-set ramps and defects (pens 60/248 look swapped, blue ramp lacks 953). Nothing in the data names the origin of either file or confirms the labels; the labels rest on the file names and the owner's statement. [derived]
- If a table is embedded as data: nvdi.pal has pens 60 and 248 as they are in the file; whether to keep or to correct them is not a research matter.
- Licence/origin: nothing in either file beyond `PA01` and the colour values. [unconfirmed] Owner's assumption (unverified): FreeMiNT/XaAES ship both files, so they carry those projects' licence. I did not check this.
- With the owner's choice, the files give one entry per pen; they do not say how a pixel value maps to the pen (next section).

## Open

1. Pixel value to entry: does pixel value n of an 8-plane colour icon select VDI pen n or hardware register n (C: EmuTOS gives pen = pixel for 16..254, register 15 = pen 255, registers 0-14 via the inverse `MAP_COL_ROM`; WinDom gives pen = pixel + 1 for 16..254 and pixel 15 = pen 16, pixel 255 = pen 1)? The two files differ by exactly this one-pen shift over pens 16-229, so the choice of mapping and the choice of palette are tied together. Not settled by the sources.
2. What a tester can do: the only real colour-icon files in `rsrc/` known to the evidence are `rsrc/thing/thing{0,1,2,5,14}.rsc`, where T-0007 evidence records G_CICON objects (type 33) that were skipped; their plane counts are not recorded anywhere I could find. `rsrc/icons/colortos/icons.rsc` is a candidate by name only. No evidence or research note names an 8-plane colour icon. [none known; unconfirmed] A tester would need to find an entry with `num_planes` = 8 whose data uses pixel values >= 16 and compare its look with the pixel-to-pen choices; this is a test design, not a finding.
3. Origin and licence of both files: undetermined.
4. EmuTOS table is second-hand (summarising fetch tool, master not pinned): re-check `vdi/vdi_col.c` at a pinned commit before citing the numbers of section 6.
5. Intent of nvdi.pal pens 5, 7, 14, 60 and 248: unclear.

## Tables (pen: gem raw | gem 0-255 | nvdi raw | nvdi 0-255 | = identical, x different)

Raw = VDI scale 0..1000 as in the file; 0-255 = rounded as in the dump. Lines in D: gem = pen + 2, nvdi = pen + 259.

| Pen | gem raw | gem 255 | nvdi raw | nvdi 255 | |
|---|---|---|---|---|---|
| 0 | 1000,1000,1000 | 255,255,255 | 1000,1000,1000 | 255,255,255 | = |
| 1 | 0,0,0 | 0,0,0 | 0,0,0 | 0,0,0 | = |
| 2 | 1000,0,0 | 255,0,0 | 1000,0,0 | 255,0,0 | = |
| 3 | 0,1000,0 | 0,255,0 | 0,1000,0 | 0,255,0 | = |
| 4 | 0,0,1000 | 0,0,255 | 0,0,1000 | 0,0,255 | = |
| 5 | 0,1000,1000 | 0,255,255 | 102,796,733 | 26,203,187 | x |
| 6 | 1000,1000,0 | 255,255,0 | 1000,1000,0 | 255,255,0 | = |
| 7 | 1000,0,1000 | 255,0,255 | 902,200,600 | 230,51,153 | x |
| 8 | 666,666,666 | 170,170,170 | 851,851,851 | 217,217,217 | x |
| 9 | 333,333,333 | 85,85,85 | 502,502,502 | 128,128,128 | x |
| 10 | 1000,500,500 | 255,128,128 | 502,0,0 | 128,0,0 | x |
| 11 | 500,1000,500 | 128,255,128 | 0,502,0 | 0,128,0 | x |
| 12 | 500,500,1000 | 128,128,255 | 0,0,502 | 0,0,128 | x |
| 13 | 500,1000,1000 | 128,255,255 | 0,502,502 | 0,128,128 | x |
| 14 | 1000,1000,500 | 255,255,128 | 714,635,224 | 182,162,57 | x |
| 15 | 1000,500,1000 | 255,128,255 | 502,0,502 | 128,0,128 | x |
| 16 | 0,0,0 | 0,0,0 | 0,0,200 | 0,0,51 | x |
| 17 | 0,0,200 | 0,0,51 | 0,0,400 | 0,0,102 | x |
| 18 | 0,0,400 | 0,0,102 | 0,0,600 | 0,0,153 | x |
| 19 | 0,0,600 | 0,0,153 | 0,0,800 | 0,0,204 | x |
| 20 | 0,0,800 | 0,0,204 | 0,0,1000 | 0,0,255 | x |
| 21 | 0,0,1000 | 0,0,255 | 0,200,0 | 0,51,0 | x |
| 22 | 0,200,0 | 0,51,0 | 0,200,200 | 0,51,51 | x |
| 23 | 0,200,200 | 0,51,51 | 0,200,400 | 0,51,102 | x |
| 24 | 0,200,400 | 0,51,102 | 0,200,600 | 0,51,153 | x |
| 25 | 0,200,600 | 0,51,153 | 0,200,800 | 0,51,204 | x |
| 26 | 0,200,800 | 0,51,204 | 0,200,1000 | 0,51,255 | x |
| 27 | 0,200,1000 | 0,51,255 | 0,400,0 | 0,102,0 | x |
| 28 | 0,400,0 | 0,102,0 | 0,400,200 | 0,102,51 | x |
| 29 | 0,400,200 | 0,102,51 | 0,400,400 | 0,102,102 | x |
| 30 | 0,400,400 | 0,102,102 | 0,400,600 | 0,102,153 | x |
| 31 | 0,400,600 | 0,102,153 | 0,400,800 | 0,102,204 | x |
| 32 | 0,400,800 | 0,102,204 | 0,400,1000 | 0,102,255 | x |
| 33 | 0,400,1000 | 0,102,255 | 0,600,0 | 0,153,0 | x |
| 34 | 0,600,0 | 0,153,0 | 0,600,200 | 0,153,51 | x |
| 35 | 0,600,200 | 0,153,51 | 0,600,400 | 0,153,102 | x |
| 36 | 0,600,400 | 0,153,102 | 0,600,600 | 0,153,153 | x |
| 37 | 0,600,600 | 0,153,153 | 0,600,800 | 0,153,204 | x |
| 38 | 0,600,800 | 0,153,204 | 0,600,1000 | 0,153,255 | x |
| 39 | 0,600,1000 | 0,153,255 | 0,800,0 | 0,204,0 | x |
| 40 | 0,800,0 | 0,204,0 | 0,800,200 | 0,204,51 | x |
| 41 | 0,800,200 | 0,204,51 | 0,800,400 | 0,204,102 | x |
| 42 | 0,800,400 | 0,204,102 | 0,800,600 | 0,204,153 | x |
| 43 | 0,800,600 | 0,204,153 | 0,800,800 | 0,204,204 | x |
| 44 | 0,800,800 | 0,204,204 | 0,800,1000 | 0,204,255 | x |
| 45 | 0,800,1000 | 0,204,255 | 0,1000,0 | 0,255,0 | x |
| 46 | 0,1000,0 | 0,255,0 | 0,1000,200 | 0,255,51 | x |
| 47 | 0,1000,200 | 0,255,51 | 0,1000,400 | 0,255,102 | x |
| 48 | 0,1000,400 | 0,255,102 | 0,1000,600 | 0,255,153 | x |
| 49 | 0,1000,600 | 0,255,153 | 0,1000,800 | 0,255,204 | x |
| 50 | 0,1000,800 | 0,255,204 | 0,1000,1000 | 0,255,255 | x |
| 51 | 0,1000,1000 | 0,255,255 | 200,0,0 | 51,0,0 | x |
| 52 | 200,0,0 | 51,0,0 | 200,0,200 | 51,0,51 | x |
| 53 | 200,0,200 | 51,0,51 | 200,0,400 | 51,0,102 | x |
| 54 | 200,0,400 | 51,0,102 | 200,0,600 | 51,0,153 | x |
| 55 | 200,0,600 | 51,0,153 | 200,0,800 | 51,0,204 | x |
| 56 | 200,0,800 | 51,0,204 | 200,0,1000 | 51,0,255 | x |
| 57 | 200,0,1000 | 51,0,255 | 200,200,0 | 51,51,0 | x |
| 58 | 200,200,0 | 51,51,0 | 200,200,200 | 51,51,51 | x |
| 59 | 200,200,200 | 51,51,51 | 200,200,400 | 51,51,102 | x |
| 60 | 200,200,400 | 51,51,102 | 0,0,753 | 0,0,192 | x |
| 61 | 200,200,600 | 51,51,153 | 200,200,800 | 51,51,204 | x |
| 62 | 200,200,800 | 51,51,204 | 200,200,1000 | 51,51,255 | x |
| 63 | 200,200,1000 | 51,51,255 | 200,400,0 | 51,102,0 | x |
| 64 | 200,400,0 | 51,102,0 | 200,400,200 | 51,102,51 | x |
| 65 | 200,400,200 | 51,102,51 | 200,400,400 | 51,102,102 | x |
| 66 | 200,400,400 | 51,102,102 | 200,400,600 | 51,102,153 | x |
| 67 | 200,400,600 | 51,102,153 | 200,400,800 | 51,102,204 | x |
| 68 | 200,400,800 | 51,102,204 | 200,400,1000 | 51,102,255 | x |
| 69 | 200,400,1000 | 51,102,255 | 200,600,0 | 51,153,0 | x |
| 70 | 200,600,0 | 51,153,0 | 200,600,200 | 51,153,51 | x |
| 71 | 200,600,200 | 51,153,51 | 200,600,400 | 51,153,102 | x |
| 72 | 200,600,400 | 51,153,102 | 200,600,600 | 51,153,153 | x |
| 73 | 200,600,600 | 51,153,153 | 200,600,800 | 51,153,204 | x |
| 74 | 200,600,800 | 51,153,204 | 200,600,1000 | 51,153,255 | x |
| 75 | 200,600,1000 | 51,153,255 | 200,800,0 | 51,204,0 | x |
| 76 | 200,800,0 | 51,204,0 | 200,800,200 | 51,204,51 | x |
| 77 | 200,800,200 | 51,204,51 | 200,800,400 | 51,204,102 | x |
| 78 | 200,800,400 | 51,204,102 | 200,800,600 | 51,204,153 | x |
| 79 | 200,800,600 | 51,204,153 | 200,800,800 | 51,204,204 | x |
| 80 | 200,800,800 | 51,204,204 | 200,800,1000 | 51,204,255 | x |
| 81 | 200,800,1000 | 51,204,255 | 200,1000,0 | 51,255,0 | x |
| 82 | 200,1000,0 | 51,255,0 | 200,1000,200 | 51,255,51 | x |
| 83 | 200,1000,200 | 51,255,51 | 200,1000,400 | 51,255,102 | x |
| 84 | 200,1000,400 | 51,255,102 | 200,1000,600 | 51,255,153 | x |
| 85 | 200,1000,600 | 51,255,153 | 200,1000,800 | 51,255,204 | x |
| 86 | 200,1000,800 | 51,255,204 | 200,1000,1000 | 51,255,255 | x |
| 87 | 200,1000,1000 | 51,255,255 | 400,0,0 | 102,0,0 | x |
| 88 | 400,0,0 | 102,0,0 | 400,0,200 | 102,0,51 | x |
| 89 | 400,0,200 | 102,0,51 | 400,0,400 | 102,0,102 | x |
| 90 | 400,0,400 | 102,0,102 | 400,0,600 | 102,0,153 | x |
| 91 | 400,0,600 | 102,0,153 | 400,0,800 | 102,0,204 | x |
| 92 | 400,0,800 | 102,0,204 | 400,0,1000 | 102,0,255 | x |
| 93 | 400,0,1000 | 102,0,255 | 400,200,0 | 102,51,0 | x |
| 94 | 400,200,0 | 102,51,0 | 400,200,200 | 102,51,51 | x |
| 95 | 400,200,200 | 102,51,51 | 400,200,400 | 102,51,102 | x |
| 96 | 400,200,400 | 102,51,102 | 400,200,600 | 102,51,153 | x |
| 97 | 400,200,600 | 102,51,153 | 400,200,800 | 102,51,204 | x |
| 98 | 400,200,800 | 102,51,204 | 400,200,1000 | 102,51,255 | x |
| 99 | 400,200,1000 | 102,51,255 | 400,400,0 | 102,102,0 | x |
| 100 | 400,400,0 | 102,102,0 | 400,400,200 | 102,102,51 | x |
| 101 | 400,400,200 | 102,102,51 | 400,400,400 | 102,102,102 | x |
| 102 | 400,400,400 | 102,102,102 | 400,400,600 | 102,102,153 | x |
| 103 | 400,400,600 | 102,102,153 | 400,400,800 | 102,102,204 | x |
| 104 | 400,400,800 | 102,102,204 | 400,400,1000 | 102,102,255 | x |
| 105 | 400,400,1000 | 102,102,255 | 400,600,0 | 102,153,0 | x |
| 106 | 400,600,0 | 102,153,0 | 400,600,200 | 102,153,51 | x |
| 107 | 400,600,200 | 102,153,51 | 400,600,400 | 102,153,102 | x |
| 108 | 400,600,400 | 102,153,102 | 400,600,600 | 102,153,153 | x |
| 109 | 400,600,600 | 102,153,153 | 400,600,800 | 102,153,204 | x |
| 110 | 400,600,800 | 102,153,204 | 400,600,1000 | 102,153,255 | x |
| 111 | 400,600,1000 | 102,153,255 | 400,800,0 | 102,204,0 | x |
| 112 | 400,800,0 | 102,204,0 | 400,800,200 | 102,204,51 | x |
| 113 | 400,800,200 | 102,204,51 | 400,800,400 | 102,204,102 | x |
| 114 | 400,800,400 | 102,204,102 | 400,800,600 | 102,204,153 | x |
| 115 | 400,800,600 | 102,204,153 | 400,800,800 | 102,204,204 | x |
| 116 | 400,800,800 | 102,204,204 | 400,800,1000 | 102,204,255 | x |
| 117 | 400,800,1000 | 102,204,255 | 400,1000,0 | 102,255,0 | x |
| 118 | 400,1000,0 | 102,255,0 | 400,1000,200 | 102,255,51 | x |
| 119 | 400,1000,200 | 102,255,51 | 400,1000,400 | 102,255,102 | x |
| 120 | 400,1000,400 | 102,255,102 | 400,1000,600 | 102,255,153 | x |
| 121 | 400,1000,600 | 102,255,153 | 400,1000,800 | 102,255,204 | x |
| 122 | 400,1000,800 | 102,255,204 | 400,1000,1000 | 102,255,255 | x |
| 123 | 400,1000,1000 | 102,255,255 | 600,0,0 | 153,0,0 | x |
| 124 | 600,0,0 | 153,0,0 | 600,0,200 | 153,0,51 | x |
| 125 | 600,0,200 | 153,0,51 | 600,0,400 | 153,0,102 | x |
| 126 | 600,0,400 | 153,0,102 | 600,0,600 | 153,0,153 | x |
| 127 | 600,0,600 | 153,0,153 | 600,0,800 | 153,0,204 | x |
| 128 | 600,0,800 | 153,0,204 | 600,0,1000 | 153,0,255 | x |
| 129 | 600,0,1000 | 153,0,255 | 600,200,0 | 153,51,0 | x |
| 130 | 600,200,0 | 153,51,0 | 600,200,200 | 153,51,51 | x |
| 131 | 600,200,200 | 153,51,51 | 600,200,400 | 153,51,102 | x |
| 132 | 600,200,400 | 153,51,102 | 600,200,600 | 153,51,153 | x |
| 133 | 600,200,600 | 153,51,153 | 600,200,800 | 153,51,204 | x |
| 134 | 600,200,800 | 153,51,204 | 600,200,1000 | 153,51,255 | x |
| 135 | 600,200,1000 | 153,51,255 | 600,400,0 | 153,102,0 | x |
| 136 | 600,400,0 | 153,102,0 | 600,400,200 | 153,102,51 | x |
| 137 | 600,400,200 | 153,102,51 | 600,400,400 | 153,102,102 | x |
| 138 | 600,400,400 | 153,102,102 | 600,400,600 | 153,102,153 | x |
| 139 | 600,400,600 | 153,102,153 | 600,400,800 | 153,102,204 | x |
| 140 | 600,400,800 | 153,102,204 | 600,400,1000 | 153,102,255 | x |
| 141 | 600,400,1000 | 153,102,255 | 600,600,0 | 153,153,0 | x |
| 142 | 600,600,0 | 153,153,0 | 600,600,200 | 153,153,51 | x |
| 143 | 600,600,200 | 153,153,51 | 600,600,400 | 153,153,102 | x |
| 144 | 600,600,400 | 153,153,102 | 600,600,600 | 153,153,153 | x |
| 145 | 600,600,600 | 153,153,153 | 600,600,800 | 153,153,204 | x |
| 146 | 600,600,800 | 153,153,204 | 600,600,1000 | 153,153,255 | x |
| 147 | 600,600,1000 | 153,153,255 | 600,800,0 | 153,204,0 | x |
| 148 | 600,800,0 | 153,204,0 | 600,800,200 | 153,204,51 | x |
| 149 | 600,800,200 | 153,204,51 | 600,800,400 | 153,204,102 | x |
| 150 | 600,800,400 | 153,204,102 | 600,800,600 | 153,204,153 | x |
| 151 | 600,800,600 | 153,204,153 | 600,800,800 | 153,204,204 | x |
| 152 | 600,800,800 | 153,204,204 | 600,800,1000 | 153,204,255 | x |
| 153 | 600,800,1000 | 153,204,255 | 600,1000,0 | 153,255,0 | x |
| 154 | 600,1000,0 | 153,255,0 | 600,1000,200 | 153,255,51 | x |
| 155 | 600,1000,200 | 153,255,51 | 600,1000,400 | 153,255,102 | x |
| 156 | 600,1000,400 | 153,255,102 | 600,1000,600 | 153,255,153 | x |
| 157 | 600,1000,600 | 153,255,153 | 600,1000,800 | 153,255,204 | x |
| 158 | 600,1000,800 | 153,255,204 | 600,1000,1000 | 153,255,255 | x |
| 159 | 600,1000,1000 | 153,255,255 | 800,0,0 | 204,0,0 | x |
| 160 | 800,0,0 | 204,0,0 | 800,0,200 | 204,0,51 | x |
| 161 | 800,0,200 | 204,0,51 | 800,0,400 | 204,0,102 | x |
| 162 | 800,0,400 | 204,0,102 | 800,0,600 | 204,0,153 | x |
| 163 | 800,0,600 | 204,0,153 | 800,0,800 | 204,0,204 | x |
| 164 | 800,0,800 | 204,0,204 | 800,0,1000 | 204,0,255 | x |
| 165 | 800,0,1000 | 204,0,255 | 800,200,0 | 204,51,0 | x |
| 166 | 800,200,0 | 204,51,0 | 800,200,200 | 204,51,51 | x |
| 167 | 800,200,200 | 204,51,51 | 800,200,400 | 204,51,102 | x |
| 168 | 800,200,400 | 204,51,102 | 800,200,600 | 204,51,153 | x |
| 169 | 800,200,600 | 204,51,153 | 800,200,800 | 204,51,204 | x |
| 170 | 800,200,800 | 204,51,204 | 800,200,1000 | 204,51,255 | x |
| 171 | 800,200,1000 | 204,51,255 | 800,400,0 | 204,102,0 | x |
| 172 | 800,400,0 | 204,102,0 | 800,400,200 | 204,102,51 | x |
| 173 | 800,400,200 | 204,102,51 | 800,400,400 | 204,102,102 | x |
| 174 | 800,400,400 | 204,102,102 | 800,400,600 | 204,102,153 | x |
| 175 | 800,400,600 | 204,102,153 | 800,400,800 | 204,102,204 | x |
| 176 | 800,400,800 | 204,102,204 | 800,400,1000 | 204,102,255 | x |
| 177 | 800,400,1000 | 204,102,255 | 800,600,0 | 204,153,0 | x |
| 178 | 800,600,0 | 204,153,0 | 800,600,200 | 204,153,51 | x |
| 179 | 800,600,200 | 204,153,51 | 800,600,400 | 204,153,102 | x |
| 180 | 800,600,400 | 204,153,102 | 800,600,600 | 204,153,153 | x |
| 181 | 800,600,600 | 204,153,153 | 800,600,800 | 204,153,204 | x |
| 182 | 800,600,800 | 204,153,204 | 800,600,1000 | 204,153,255 | x |
| 183 | 800,600,1000 | 204,153,255 | 800,800,0 | 204,204,0 | x |
| 184 | 800,800,0 | 204,204,0 | 800,800,200 | 204,204,51 | x |
| 185 | 800,800,200 | 204,204,51 | 800,800,400 | 204,204,102 | x |
| 186 | 800,800,400 | 204,204,102 | 800,800,600 | 204,204,153 | x |
| 187 | 800,800,600 | 204,204,153 | 800,800,800 | 204,204,204 | x |
| 188 | 800,800,800 | 204,204,204 | 800,800,1000 | 204,204,255 | x |
| 189 | 800,800,1000 | 204,204,255 | 800,1000,0 | 204,255,0 | x |
| 190 | 800,1000,0 | 204,255,0 | 800,1000,200 | 204,255,51 | x |
| 191 | 800,1000,200 | 204,255,51 | 800,1000,400 | 204,255,102 | x |
| 192 | 800,1000,400 | 204,255,102 | 800,1000,600 | 204,255,153 | x |
| 193 | 800,1000,600 | 204,255,153 | 800,1000,800 | 204,255,204 | x |
| 194 | 800,1000,800 | 204,255,204 | 800,1000,1000 | 204,255,255 | x |
| 195 | 800,1000,1000 | 204,255,255 | 1000,0,0 | 255,0,0 | x |
| 196 | 1000,0,0 | 255,0,0 | 1000,0,200 | 255,0,51 | x |
| 197 | 1000,0,200 | 255,0,51 | 1000,0,400 | 255,0,102 | x |
| 198 | 1000,0,400 | 255,0,102 | 1000,0,600 | 255,0,153 | x |
| 199 | 1000,0,600 | 255,0,153 | 1000,0,800 | 255,0,204 | x |
| 200 | 1000,0,800 | 255,0,204 | 1000,0,1000 | 255,0,255 | x |
| 201 | 1000,0,1000 | 255,0,255 | 1000,200,0 | 255,51,0 | x |
| 202 | 1000,200,0 | 255,51,0 | 1000,200,200 | 255,51,51 | x |
| 203 | 1000,200,200 | 255,51,51 | 1000,200,400 | 255,51,102 | x |
| 204 | 1000,200,400 | 255,51,102 | 1000,200,600 | 255,51,153 | x |
| 205 | 1000,200,600 | 255,51,153 | 1000,200,800 | 255,51,204 | x |
| 206 | 1000,200,800 | 255,51,204 | 1000,200,1000 | 255,51,255 | x |
| 207 | 1000,200,1000 | 255,51,255 | 1000,400,0 | 255,102,0 | x |
| 208 | 1000,400,0 | 255,102,0 | 1000,400,200 | 255,102,51 | x |
| 209 | 1000,400,200 | 255,102,51 | 1000,400,400 | 255,102,102 | x |
| 210 | 1000,400,400 | 255,102,102 | 1000,400,600 | 255,102,153 | x |
| 211 | 1000,400,600 | 255,102,153 | 1000,400,800 | 255,102,204 | x |
| 212 | 1000,400,800 | 255,102,204 | 1000,400,1000 | 255,102,255 | x |
| 213 | 1000,400,1000 | 255,102,255 | 1000,600,0 | 255,153,0 | x |
| 214 | 1000,600,0 | 255,153,0 | 1000,600,200 | 255,153,51 | x |
| 215 | 1000,600,200 | 255,153,51 | 1000,600,400 | 255,153,102 | x |
| 216 | 1000,600,400 | 255,153,102 | 1000,600,600 | 255,153,153 | x |
| 217 | 1000,600,600 | 255,153,153 | 1000,600,800 | 255,153,204 | x |
| 218 | 1000,600,800 | 255,153,204 | 1000,600,1000 | 255,153,255 | x |
| 219 | 1000,600,1000 | 255,153,255 | 1000,800,0 | 255,204,0 | x |
| 220 | 1000,800,0 | 255,204,0 | 1000,800,200 | 255,204,51 | x |
| 221 | 1000,800,200 | 255,204,51 | 1000,800,400 | 255,204,102 | x |
| 222 | 1000,800,400 | 255,204,102 | 1000,800,600 | 255,204,153 | x |
| 223 | 1000,800,600 | 255,204,153 | 1000,800,800 | 255,204,204 | x |
| 224 | 1000,800,800 | 255,204,204 | 1000,800,1000 | 255,204,255 | x |
| 225 | 1000,800,1000 | 255,204,255 | 1000,1000,0 | 255,255,0 | x |
| 226 | 1000,1000,0 | 255,255,0 | 1000,1000,200 | 255,255,51 | x |
| 227 | 1000,1000,200 | 255,255,51 | 1000,1000,400 | 255,255,102 | x |
| 228 | 1000,1000,400 | 255,255,102 | 1000,1000,600 | 255,255,153 | x |
| 229 | 1000,1000,600 | 255,255,153 | 1000,1000,800 | 255,255,204 | x |
| 230 | 1000,1000,800 | 255,255,204 | 953,0,0 | 243,0,0 | x |
| 231 | 1000,1000,1000 | 255,255,255 | 902,0,0 | 230,0,0 | x |
| 232 | 0,0,0 | 0,0,0 | 753,0,0 | 192,0,0 | x |
| 233 | 0,0,1000 | 0,0,255 | 702,0,0 | 179,0,0 | x |
| 234 | 0,1000,0 | 0,255,0 | 502,0,0 | 128,0,0 | x |
| 235 | 0,1000,1000 | 0,255,255 | 302,0,0 | 77,0,0 | x |
| 236 | 1000,0,0 | 255,0,0 | 102,0,0 | 26,0,0 | x |
| 237 | 1000,0,1000 | 255,0,255 | 0,953,0 | 0,243,0 | x |
| 238 | 1000,1000,0 | 255,255,0 | 0,902,0 | 0,230,0 | x |
| 239 | 1000,1000,1000 | 255,255,255 | 0,753,0 | 0,192,0 | x |
| 240 | 1000,1000,1000 | 255,255,255 | 0,702,0 | 0,179,0 | x |
| 241 | 933,933,933 | 238,238,238 | 0,502,0 | 0,128,0 | x |
| 242 | 866,866,866 | 221,221,221 | 0,302,0 | 0,77,0 | x |
| 243 | 800,800,800 | 204,204,204 | 0,102,0 | 0,26,0 | x |
| 244 | 733,733,733 | 187,187,187 | 0,0,102 | 0,0,26 | x |
| 245 | 666,666,666 | 170,170,170 | 0,0,302 | 0,0,77 | x |
| 246 | 600,600,600 | 153,153,153 | 0,0,502 | 0,0,128 | x |
| 247 | 533,533,533 | 136,136,136 | 0,0,702 | 0,0,179 | x |
| 248 | 466,466,466 | 119,119,119 | 200,200,600 | 51,51,153 | x |
| 249 | 400,400,400 | 102,102,102 | 0,0,902 | 0,0,230 | x |
| 250 | 333,333,333 | 85,85,85 | 949,949,949 | 242,242,242 | x |
| 251 | 266,266,266 | 68,68,68 | 902,902,902 | 230,230,230 | x |
| 252 | 200,200,200 | 51,51,51 | 753,753,753 | 192,192,192 | x |
| 253 | 133,133,133 | 34,34,34 | 702,702,702 | 179,179,179 | x |
| 254 | 66,66,66 | 17,17,17 | 302,302,302 | 77,77,77 | x |
| 255 | 0,0,0 | 0,0,0 | 0,0,0 | 0,0,0 | = |

## Zusammenfassung (Deutsch)

Der Dump ist vollstaendig (2 x 256 Eintraege, je 1540 Bytes, Magic PA01). `gem.pal` ist exakt nach Formel erzeugt und in VDI-Stiftreihenfolge: Stifte 0-15 die 16 VDI-Farben (8-15 pastell), 16-231 ein 6x6x6-Farbwuerfel (Stufen 200), 232-239 die 8 Wuerfelecken, 240-255 Graurampe 1000 bis 0 (abgerundet). `nvdi.pal` hat in 16-229 denselben Wuerfel, aber um einen Stift verschoben (nvdi[p] = gem[p+1]), Stifte 60 und 248 scheinen vertauscht, 8-15 sind Halbintensitaetsfarben, 5/7/14 ungewoehnlich, 230-255 Rampen. Am gleichen Stift sind nur 7 von 256 Stiften gleich (0,1,2,3,4,6,255). Gegen EmuTOS `tt_palette2` stimmt in 16-255 nur Stift 255 ueberein (aus zweiter Hand). Herkunft und Lizenz sind aus den Daten nicht ersichtlich (Annahme des Eigners, ungeprueft: FreeMiNT/XaAES-Lizenz). Offen: Pixelwert gegen Stift oder Hardware-Register; WinDom nutzt Stift = Pixel + 1, was genau die Verschiebung zwischen beiden Dateien ist. Keine Bilder, da kein Werkzeug dafuer.
