# Colour G_CICON export, palettes and limits

This describes what the product does today (SPEC section 5 and section 11). Points marked
**unconfirmed** are not settled by the spec, the code or the test evidence; they are given only as
far as the code and SPEC section 11 state them.

## G_CICON (SPEC section 5, "Behaviour decisions")

- File names: `<rsc-name>_<object index>_cicon_<N>bit.png` for the normal image and
  `<rsc-name>_<object index>_cicon_<N>bit_sel.png` for the selected image, where the entry has one
  (its sel_data long is not 0). N = planes of the entry. An entry without a selected image gives
  only the normal PNG, without message.
- One pair per valid chain entry: all depths of a chain are exported, for example
  `icons_12_cicon_4bit.png` and `icons_12_cicon_8bit.png`.
- Size: width = `ib_wicon`, height = `ib_hicon` of the CICONBLK (each 1 to `CICON_MAX_SIDE` =
  2048, else the object is skipped). Rows are `((ib_wicon+15)/16)*2` bytes per plane.
- Chain: walked by the entry count of the CICONBLK; `next_res` is ignored. At most
  `CICON_MAX_ENTRIES` = 256 entries (`src/cicon.h`); a larger count is an object-level defect (the
  object is skipped, message `colour icon object <idx>: the entry count is too large, object
  skipped`, exit non-zero, other objects exported).
- Pixels: mask bit 0 gives a fully transparent pixel (0,0,0,0); mask bit 1 gives an opaque pixel
  (alpha 255) whose colour comes from the pixel value through the pixel-to-pen mapping (below) and
  the palette. The pixel value is read from the planes of the entry, plane k as bit k.
- Mask rule: the normal image uses the mask of the entry. The selected image uses the selected
  mask only if the sel_mask long of the entry is not 0; otherwise it uses the normal mask (the
  bytes in the selected-mask slot are then ignored).
- Planes 1 to 8 are supported.
  - An entry with more than 8 planes (or 0 planes) is an entry defect: that entry is skipped (no
    normal and no `_sel` PNG), exit non-zero, the other entries and objects are exported. Message:
    `rsc2png: colour icon object <idx>: entry <n> has <planes> planes (1 to 8 are supported),
    entry skipped`. The chain is followed with the size the plane count implies; if that size lies
    outside the file the whole G_CICON is skipped.
  - A plane count that repeats an earlier valid entry of the same chain is an entry defect: the
    first entry is kept and nothing is overwritten, exit non-zero, the other entries are
    exported. Message: `rsc2png: colour icon object <idx>: entry <n> repeats the plane count <p>
    of an earlier entry, entry skipped`. The check is per object: the same plane count in two
    objects is no defect (the object index differs in the file name). An invalid entry does not
    reserve its plane count, so a later valid entry with that count is exported.
  - `<n>` is the entry number in the chain, counted from 1.
- Colour icon table or extension array missing, truncated or outside the file, a CICONBLK outside
  the file, width or height 0 or above 2048: object-level defect of each G_CICON, message
  `rsc2png: colour icon object <idx>: <reason>, object skipped`, exit non-zero, mono objects are
  still exported.

## Palette option `-p` / `--pal` (SPEC section 5, "Palette for colour icons")

- `-p NAME` or `--pal NAME`, NAME is exactly `gem` or `nvdi` (case-sensitive), as a separate
  argument. Default: `gem`. Help text: `-p, --pal NAME palette for colour icons: gem (Atari TOS,
  default) or nvdi`.
- A missing or unknown NAME is an argument error: message, usage text, exit code 2, no PNG. Given
  more than once, the last one wins, without message. On a file without colour icons it is
  accepted and ignored.
- The palette has 256 entries (pen 0 to 255, RGB 0 to 255 per channel; `src/palette.h`,
  `src/palette.c`). It only matters for colour icons and only changes the colour of opaque pixels;
  size, alpha, file names and number of files are the same for both. The two palettes differ in
  pens 0 to 15 and in pens 16 to 254; pen 255 is identical.
- The palettes are built into the program as constant tables, no file is read. The values come
  from palette files supplied by the owner, converted by round-half-up of v*255/1000.
- **Unconfirmed:** the origin and licence of both tables are not determined (SPEC section 11).
  The owner assumes, unverified, that FreeMiNT/XaAES ship both files. The files carry no text.
- **Unconfirmed:** nvdi pens 60 and 248 look swapped in the source file; they are embedded as in
  the file, not corrected (comment in `src/palette.c`).
- **Unconfirmed:** the labels (`gem` = Atari TOS palette, `nvdi` = NVDI palette) are the owner's;
  which palette fits which pixel-to-pen mapping is tied to the open mapping point below.

## Pixel-to-pen mapping and plane layout: PROVISIONAL, unconfirmed

Nothing in this section is confirmed with a real file (SPEC section 11; `src/cicon_pen.h`).
Colour output of real files may therefore be wrong.

- Plane layout (**provisional, unconfirmed**): contiguous. Plane 0 holds the whole image, then
  plane 1, and so on; each plane is `((w+15)/16)*2` bytes per row times the height. An interleaved
  layout (per row all planes) exists in the source as an alternative and is not used.
- Pixel value to pen (**provisional, unconfirmed**), as `cicon_pen_for` does it:
  - pixel value 2^N-1 (all bits set) for an icon with N planes is pen 1 (black);
  - other pixel values 0 to 14 go through a table, pixel value 0..14 = pen
    0, 2, 3, 6, 4, 7, 5, 8, 9, 10, 11, 14, 12, 15, 13 (the inverse of the EmuTOS register table,
    as read from the research note, not checked against a real file);
  - pixel value 15 (only reached at 5 or more planes) and 16 to 254 are pen = pixel value.
- **Contested, unconfirmed:** pixel value 15 at 5 to 8 planes, and pixel value 2^N-1 at 5 to 7
  planes (as named in `src/cicon_pen.h`). For 8 planes SPEC section 11 names a second candidate
  (pen = pixel + 1 for pixels 16 to 254, pixel 15 = pen 16); the mapping is open.
- **Open (SPEC section 11):** the mapping for 1 to 7 planes has only a derived rule; no rule is
  known for 3 planes and for 5 to 7 planes. The mapping applies to all plane counts 1 to 8 and
  decides which palette entries are used, so `gem` and `nvdi` can differ for 1 to 4 planes as well
  as for 5 to 8 planes.
- **Open (SPEC section 11):** whether a pixel value is a pen number or a hardware register number
  (pen versus register) is not settled. It is to be answered with a real file of each plane count
  before real-file references are frozen (T-0016).

## Limits and exit codes (SPEC section 5, "Global output limits")

- Per run, over all objects and images (normal, `_sel`, every chain entry, free images):
  - `PNG_LIMIT` = 10000 PNG files (`src/png_out.h`);
  - `MAX_PIXELS` = 8388608 (2^23), the sum of width x height over all PNGs written;
  - `CICON_MAX_ENTRIES` = 256 entries kept per CICONBLK (`src/cicon.h`).
- On the first refusal one message is printed, all remaining objects are skipped, and the exit
  code is non-zero. The PNGs already written stay. Messages:
  - `rsc2png: output limit of <PNG_LIMIT> PNG files reached, remaining objects skipped (first
    skipped: '<path>')`
  - `rsc2png: output limit MAX_PIXELS of <MAX_PIXELS> pixels would be exceeded by <w>x<h>,
    remaining objects skipped (first skipped: '<path>')`
- Exactly reaching a limit with nothing further attempted is no limit hit.
- Exit code: 0 only if no defect occurred and at least one PNG was written. Any entry or object
  defect (more than 8 planes, repeated plane count, unusable chain, limit) gives a non-zero exit.
- Nothing exportable: a valid file where nothing was written and no defect occurred gives the
  single message `rsc2png: '<file>': no PNG written, nothing exportable` and a non-zero exit. A
  G_CICON with entry count 0 is no defect on its own; if it is the only thing in the file, this
  message follows. After a defect there is no second "nothing exportable" message, because the
  defect already makes the exit code non-zero.
- A file without any exportable object gives
  `rsc2png: '<file>': no exportable images or icons found` and a non-zero exit.
