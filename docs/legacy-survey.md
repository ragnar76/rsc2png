# Legacy survey

Source: single file `legacy/main.c` (207 lines, ~9 KB). Read in full. Nothing was built or run.

## Purpose
A command-line tool `rsc2png` (VERSION "1.5.1") that reads an Atari/GEM resource file (`.rsc`) and exports its icons (G_ICON, G_CICON) as PNG files. Stated only in the code (usage string, German); there is no README.

## Context
Not stated in the files. Format names (RSHDR, OBJECT, ICONBLK, CICONBLK, big-endian byte swap) point to the GEM resource format. Open question: target platform and which resource files are meant.

## Stack
- C (C99 features: VLA `png_bytep rows[h]`, declarations in `for`), single file.
- libpng (`<png.h>`), no version pinned. No build system, no Makefile.
- Host byte order is assumed little-endian; `--noswap` disables the swap.

## Licence
No licence file or header found. Owner says: own code. Decision: `legacy/` is not versioned (in `.gitignore`).

## Components
| Component | Path | What it does | State | Basis | Notes |
|---|---|---|---|---|---|
| Struct defs | legacy/main.c:13-19 | RSHDR, ICONBLK, CICONBLK, CICON, OBJECT, packed | partial | read | RSHDR field list differs slightly in grep vs. intended layout; verify against the GEM spec |
| Byte swap | main.c:23-24 | `s16`/`s32` | complete | read | global `opt_swap` |
| Palette | main.c:26-30 | 16 fixed GEM colours, rest greyscale | partial | read | colours 16-255 are not the real VDI palette |
| PNG writer | main.c:32-45 | RGBA 8-bit via libpng | complete | read | returns silently if file cannot be opened; prints "Exportiert" |
| Mono export | main.c:47-68 | 1-plane icon + mask to RGBA | complete | read | size limit 2048; reads are unchecked |
| Colour export | main.c:70-109 | 1-8 plane and 16-bit icons | partial | read | planes 9-15 and 24/32 are silently skipped; 16-bit path ignores line padding of the mask |
| Main / parser | main.c:111-207 | CLI, header, object loop, JSON debug log, CICON chain | partial | read | JSON output written by hand with fprintf |

## Tests
None.

## Decisions and knowledge worth keeping
- CICONBLK offset is computed as `h.rss + sp*sizeof(CICONBLK)` (main.c:168). This is a guess; real files may use another layout (variable-size CICONBLK).
- Mask/data bit layout: mask bit 1 = opaque; mono data bit 1 = black.
- Output files go to the current directory as `icon_<i>_mono.png`, `cicon_<i>_mono.png`, `cicon_<i>_col_<n>_pl<planes>.png`.
- CLI: `--noswap`, `--debug` (JSON to stdout), `--log` (JSON to `<file>.json`).

## Unfinished and known problems
- No TODO/FIXME markers.
- `fread`/`fseek` results are never checked; `calloc` results are never checked.
- `fopen` failure of the input returns 1 without a message.
- Fixed-size buffers: `ofn[64]`, `logname[512]`.
- Bounds checks are partial: header offsets and `nobs` are not validated against file size; the CICON chain loop can run forever on a cyclic `next`.
- `calloc(wb*pl, h)` and `w*h*4` may overflow for hostile input (size limited to 2048, so low risk).
- Typo-level issue: the mono image for a G_CICON uses mask/data of the mono part only.
- User-facing text is German, JSON `name` strings are English.
- `exp_mono` early return leaves no output and no message.

## Risks for a restart
- Behaviour was never verified against real resource files (no samples in the folder).
- Format assumptions (see above) may be wrong.
- No licence file; owner states it is their own code.

## Not read in depth
Everything was read; the GEM format itself was not checked against a specification.

## Open questions for the owner
1. Which platform and which `.rsc` variants (plain GEM, XRSRC, extended colour icons) must be supported?
2. Do you have sample `.rsc` files with known expected PNGs?
3. Should the rewrite stay a single C file with libpng, or may it change language or structure?
4. Should the output directory and file names be configurable?
5. Should other object types (images G_IMAGE, text, dialogs) be exported, or icons only?
6. The root `main.c` is a duplicate of `legacy/main.c`: delete it, keep it, or move it?
