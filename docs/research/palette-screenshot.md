# Palette screenshot (Hatari, Falcon, EmuTOS 1.4.0): what it shows

Researcher note, 2026-12-22. Spec: SPEC.md section 11. Follows `docs/research/palettes-8plane.md` and `colour-icons.md`.

## Question

Using `ref/Bildschirmfoto.png` (owner's Hatari screenshot, icon editor of the program INTERFACE, 8-plane icon FARBICON, floppy with normal and selected image, 16-column palette grid bottom left):

1. Does the grid show `gem` or `nvdi` (cell-by-cell comparison)?
2. Does grid order equal pen order (row*16+column)?
3. Which pens do the icon pixel colours have?
4. Does a file in `rsrc/` contain this icon? Which object, how many planes, first raw pixel rows, contiguous or interleaved?
5. What does this imply for SPEC section 11 and the gem/nvdi choice?

## Answer (short)

- Method limit: I have no shell and no image-processing tool. I can only VIEW the PNG (shown downscaled, 2576 px wide of 3854). Everything about colours is read BY EYE; I have no pixel values. No cell was compared numerically.
- (1) The grid shows NEITHER candidate. By eye, row 1 (pens 16-31) is a ramp from white to black, and rows 2 to 7 are bright saturated hue ramps. `gem.pal` pens 16-31 are black and dark blues, `nvdi.pal` pens 16-31 are dark blues and greens. The structure matches the EmuTOS table `tt_palette2` described in `palettes-8plane.md` section 6. [derived, by eye]
- (2) The grid is in pen order, 16 columns, 16 rows. [derived, by eye; strongest evidence: row 0 is the VDI order of pens 0-15, the last two cells are white and black like pens 254 and 255 of `tt_palette2`]
- (3) The icon colours can be matched to colour NAMES (blue, cyan, dark cyan, black, greys, white) and to pens 0-15 of the grid at best. Exact pen numbers for the greys cannot be given by eye. [unconfirmed beyond the names]
- (4) No file in `rsrc/` contains the string FARBICON. Open. [confirmed, with limits below]
- (5) The screenshot shows the screen palette of the running system, not a palette file. It cannot decide between `gem` and `nvdi`, and says nothing about the pixel-to-pen mapping of a file. [derived]

## Sources and versions

| Id | Source | Version |
|---|---|---|
| S | `ref/Bildschirmfoto.png`, 3854 x 2174 px, viewed downscaled | owner's file, working tree; status bar text: "32MHz/060(CED)/060(SF)/MMU 14/256MB Falcon, EmuTOS 1.4.0, VGA" (read) |
| N | `docs/research/palettes-8plane.md` (tables of gem and nvdi, EmuTOS `tt_palette2` structure) | committed note, 2026-12-22; the EmuTOS part is second-hand and master unpinned |
| R | `rsrc/**/*.rsc` searched with the Grep tool | working tree |

## Findings

### 1. Which palette does the grid show

Grid geometry (read in S, displayed coordinates; multiply by 1.5 for the original): about x 447-803, y 798-1158, 16 columns of about 22 px and 16 rows of about 22 px. Row 0 centre y about 808, row 1 about 831, row 15 about 1145.

Cells compared: I looked at all 256 cells as 16 rows, but compared by eye, never by value. What I can say per block:

| Block (pens) | What S shows (by eye) | gem.pal (N) | nvdi.pal (N) | Verdict |
|---|---|---|---|---|
| Row 0, pens 0-15 | white, black, red, green, blue, cyan, yellow, magenta, light grey, dark grey, then six DARK colours (dark red, dark green, dark blue, dark cyan, olive, dark magenta) | 0-7 same colours; 8-9 greys 170/85; 10-15 PASTEL (light) | 0-4, 6 same; 5 teal-green, 7 pink; 8-9 greys 217/128; 10-13, 15 dark half-intensity, 14 olive | gem rejected for 10-15 (pastel versus dark). nvdi plausible for 10-15 but pens 5 and 7 look like pure cyan and magenta in S, which nvdi does not have. Pens 8-9 grey levels cannot be told apart by eye. |
| Row 1, pens 16-31 | a ramp from white (cell 0) over light greys to black (cell 15) | black and blues | dark blues and greens | neither |
| Rows 2-7, pens 32-121 | bright, saturated colours in hue order (red, magenta, blue, cyan, green, yellow, towards red) | a cube, dark/pastel mix, not in hue order | a cube shifted by one pen, same | neither |
| Rows 8-14 | the same hue rings, getting darker row by row | cube | cube / ramps | neither |
| Row 15, cells 14 and 15 | white (pen 254), black (pen 255) | 254 grey 17, 255 black | 254 grey 77, 255 black | neither at pen 254 |

Counts: of 256 cells, 0 could be matched to gem.pal by value (none compared numerically); the visible pattern contradicts gem.pal in 16 + 216 cells (pens 10-15 and the whole block 16-255) and nvdi.pal in the whole block 16-255 (240 cells). By eye I can not state "k of 256 match" as a number. [derived, by eye]

What it matches instead: the structure of EmuTOS `tt_palette2` as described in N section 6 (pens 16-31 grey ramp, 32-121 bright hue ring, then darker rings, 254 white, 255 black) and the EmuTOS pens 0-15. I did not compare values with that table and the table in N is itself second-hand. [derived, by eye; unconfirmed in values]

What the grid is: the editor shows the palette of the screen it runs on. The Falcon in this screenshot uses the EmuTOS 256-colour palette; the status line says EmuTOS 1.4.0. [derived: the grid matches that structure; that the editor reads it from the screen (for example with `vq_color`) is my assumption, the source of INTERFACE is not available. unconfirmed]

### 2. Pen order

- Row 0 is the VDI order of pens 0-15 (white, black, red, green, blue, cyan, yellow, magenta, grey, grey, dark colours): this is the order named in `ref/gemlib/mt_gem.h.in` and N section 5, not the hardware order (hardware order would have red at index 1). [derived, by eye]
- Reading order is left to right, then next row, so cell (row r, column c) is pen 16 r + c. The ramp at pens 16-31, the hue rings and the white/black pair at the end are consistent with that reading. [derived, by eye]
- Not confirmed: it is the order of the cells, not proof that the editor's internal index equals the VDI pen number. [unconfirmed]
- A number "8" in a spin box right of the grid (about x 868, y 887) is visible; I read it as the number of planes, but the screenshot does not say. [unconfirmed]

### 3. Icon pixel colours

The editor shows each icon pixel as a cell, on the display palette of the screen. By eye:

| Colour in the pixel grid | Nearest grid cell | Pen (by eye) |
|---|---|---|
| strong blue (body of the floppy) | row 0, column 4 | 4 |
| bright cyan (highlight on the left edge and top) | row 0, column 5 | 5 |
| darker teal (second edge line) | row 0, column 13 (dark cyan) | 13, uncertain |
| black (outline) | row 0, column 1 or the pen 255 cell | 1 or 255; cannot be told apart |
| light grey (label area), mid grey (shutter, edge) | row 0 column 8, or one of 16 ramp cells in row 1 | not determinable |
| white with a black "x" | row 0, column 0 or row 1, column 0 | 0 or 16; see below |

- Cells with an "x" on a white ground (top left of the shutter, edge of the label, top right) look like the editor's mark for "mask not set" (transparent). [unconfirmed: reading of the editor's convention, no source]
- The icon pen numbers are the pens of the DISPLAY palette. They are not the raw pixel values of the file, because the editor translates file pixels to screen pens in an unknown way. [derived]
- I cannot say which grey levels are used: that needs pixel values.

### 4. FARBICON in `rsrc/`

- The Grep tool, run over the directory, skips binary files after the first NUL byte (it did not list `rsrc/icons/colortos/icons.rsc` for FLOPPY, though a search on that single file found FLOPPY four times). A directory search is therefore not valid for `.rsc` files. [read: tool behaviour seen in this session]
- Searched one file at a time for FARBICON (case-sensitive): `rsrc/icons/colortos/icons.rsc`, `big/icons.rsc`, `small/icons.rsc`, `b&w/icons.rsc`, `STMID/ICONS.RSC`, `rsrc/thing/thing.rsc`, `thing0`, `thing1`, `thing2`, `thing5`, `thing14`, `rsrc/thgicn/thgicn.rsc`, `rsrc/thgfnd/thgfnd.rsc`, `rsrc/thgtxt/thgtxt.rsc`: 0 matches. A case-insensitive search for FARB on `colortos/icons.rsc` also found nothing. [confirmed for these 14 files]
- Not searched one by one: `thingbw*.rsc`, and the numbered variants of thgicn, thgfnd, thgtxt (`*0, *1, *2, *5, *14`). They are the same families as the searched files. [unconfirmed for these 16 files]
- The text `FARB` occurs only in `rsrc/icons/colortos/icons.inf` as the German word "Farbe" in a comment (lines 13 and 14). Not an icon name. [read]
- `rsrc/icons/colortos/icons.rsc` contains the names FLOPPY and DISK (found by single-file search; offsets not read). That it is the same floppy picture as FARBICON is NOT established. [unconfirmed]
- Consequence: question 4 is open. No object index, no plane count, no raw rows from a file. I cannot say whether contiguous or interleaved planes reproduce the picture. FARBICON appears to be an icon the owner made or loaded in INTERFACE from a file outside `rsrc/`. [unconfirmed]

### 5. Implications for SPEC section 11 and gem versus nvdi

- Pixel-to-pen mapping (2^N-1 at 5..7 planes, pixel 15 at 5..8 planes): nothing in S decides this. The screenshot gives no pixel values from a file. [derived]
- Plane layout (contiguous or interleaved): not answered, because no file is known. [derived]
- gem versus nvdi: the grid shows the EmuTOS screen palette. At pens 16-255 it differs from both candidates, and gem.pal is contradicted at pens 10-15 as well. So the screenshot is not evidence for the origin or correctness of either file. It also shows that the colours a user sees for an 8-plane icon depend on the screen palette of the system, not on a file. [derived]
- What the findings rule out: "the editor displays gem.pal" and "the editor displays nvdi.pal" (at pens 16-255, by eye). They do not rule out that the file's pixel values index a palette like the VDI pens, only that these two files are not the one on screen.
- Possible reading, not a recommendation: the screenshot gives the owner a reference for a visual check of one real icon, if the file of FARBICON can be provided. With the file, the tester can compare a rendered PNG with the editor picture.

## Open

1. Numeric comparison of the grid cells: needs pixel values (a tool that reads the PNG). Not possible for me.
2. The FARBICON file: not in `rsrc/`. Ask the owner for the RSC or icon file shown in the screenshot.
3. Whether `rsrc/icons/colortos/icons.rsc` FLOPPY is the same picture, and its plane count: not read, as binary content cannot be inspected with the tools I have.
4. Whether the editor reads the screen palette or defines its own display palette.
5. EmuTOS values are second-hand (see N, Open 4).
