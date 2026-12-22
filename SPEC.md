# Specification

Filled in by the grill session (`/incipit:grill`). Section numbers are stable:
tickets refer to them as `SPEC.md#<number>`.

## 1. Context and goal

Context: standalone tool for Atari GEM resource files (`.rsc`). Not part of a larger project; no neighbouring projects to work with.

Goal: a tool that exports every image and icon contained in an Atari GEM `.rsc` file, of any colour depth, to PNG: one PNG file per image or icon in the resource. Intended users: the owner and other people (public-use tool). Replaces the old single-file `rsc2png` (see section 10).

## 2. Non-goals

- Rendering dialogs, menus or texts.
- Writing or modifying `.rsc` files (no PNG-to-RSC direction).
- A graphical user interface.
- Input formats other than `.rsc` (for example `.icn`, `.img`).

## 3. Acceptance criteria

Each criterion is checkable by a command, a measurement or an inspection of a
named artifact. "Check path" says whether a concrete way to run the check in
this environment is known: `proven` or `unproven`. The toolchain phase tries
every unproven one.

| Id | Criterion | How it is checked | Check path |
|---|---|---|---|
| AC-1 | For every G_ICON and G_IMAGE in an `.rsc` exactly one PNG file is written; for every G_CICON one PNG file per colour depth in its chain of CICON entries, plus one further PNG file for each chain entry that has a selected image. Free images are additional (section 5). | Compare the PNG count with the independently counted objects (G_ICON, G_IMAGE, chain entries of every G_CICON, selected images of chain entries that have one) plus free images of a test file. | unproven |
| AC-2 | Mono icons and mono images are exported pixel-exact as black/white RGBA (section 5, mono pixels), independent of ib_char / bi_color. | Compare PNGs with reference images fixed beforehand. | unproven |
| AC-3 | Colour icons with 1 to 8 planes are exported pixel-exact. Colour icon entries with more than 8 planes (9 to 15 planes, 16, 24 and 32 bit) are not supported (section 5, 'Error classes and exit code'). | Compare PNGs with reference images. | unproven |
| AC-4 | Transparency follows the icon's mask. | Check the alpha channel of the reference PNGs. | unproven |
| AC-5 | The result is identical on little-endian and big-endian hosts, without a switch. | Build the tool with `m68k-atari-mint-gcc` (libpng from `/usr/m68k-atari-mint`), run it on an emulated Atari ST (Hatari with an EmuTOS image) and compare its PNGs with the Linux run. | proven |
| AC-6 | A damaged or truncated `.rsc` gives an error message and a non-zero exit code, never a crash or endless loop. A file-level defect (header or object table, section 5 'Error classes') exports nothing; an object-level defect skips only that object (no PNG for it) while the other valid objects are exported, and the exit code is non-zero. | Corrupted test files, run under a timeout and sanitizers; for object-level cases: no PNG for the defective object, PNGs of the valid objects allowed, non-zero exit, message. | proven |
| AC-7 | A missing file or wrong arguments give a message and a non-zero exit code. | Shell invocation. | proven |
| AC-8 | The tool builds without warnings under `-Wall -Wextra` and offers `--help` and `--version`. `--help` lists the option `--pal`/`-p` and both its values. | Build command and invocation. | proven |
| AC-9 | Palette option (section 5, 'Palette for colour icons'): with `--pal gem` and with `--pal nvdi` (also `-p`) the PNGs of colour icons with 1 to 8 planes follow the respective palette pixel-exact (frozen reference PNGs per palette); without the option the output equals `--pal gem`; an unknown or missing value, and a missing value before the file name, give a message and exit code 2; the option on a file without affected colour icons is accepted and changes nothing; the output file names are the same for both values. | Compare PNGs with frozen references per palette (synthetic generator grids; real files only after the owner approved them); shell invocation for the argument cases. | unproven |

## 4. Reference and oracle

Test material: `rsrc/` holds 34 real `.rsc` files (about 3.6 MB) in folders `thgfnd`, `thing`, `thgicn`, `thgtxt` and `icons/{small,big,colortos,b&w,STMID}`, in different colour depths and sizes. Five `.inf` files sit next to the icon sets and are not input. No reference images exist.

Documentation folder: `ref/` (about 127 MB, 3862 files, read-only reference): `tos.hyp/tos_hyp.pdf`, `atariprofibuch/` (ATARI Profibuch ST-STE-TT), `gemlib/` (GEM library sources; structures in `gemlib/mt_gem.h.in`), `windom-2.0.1/` (resource loading in `src/rsrc_xload.c`, colour icons in `src/cicon.c`), `mintlib/`, `fdlibm/`. Windom and gemlib are LGPL: reading is fine, copying code into this project carries licence obligations.

Oracle decisions:
- Authoritative for the format: `ref/tos.hyp/tos_hyp.pdf`, the ATARI Profibuch and the structures in `ref/gemlib/mt_gem.h.in`. Windom is a cross-check only: it is read, not copied.
- Correctness is checked with (1) synthetic `.rsc` files with known pixels built by the tester, and (2) frozen PNGs of the real `rsrc/` files, which the owner looks at once and approves. No third-party converter is used as oracle.

## 5. Constraints

- Language: C (C99).
- Platforms: Linux as the main platform; the code must be portable, including big-endian hosts (AC-5).
- Dependencies: libpng only; nothing else required.
- Command line: `rsc2png [-o OUTPUT_DIR] [-p|--pal NAME] file.rsc`. Without `-o` the PNGs go to the current directory. `--pal NAME` and `-p NAME` select the palette for colour icons (see 'Palette for colour icons'); NAME is exactly `gem` or `nvdi`, case-sensitive, no file path. The value is given as a separate argument only: `-p NAME` and `--pal NAME`; `--pal=NAME` and `-pNAME` are not accepted (unknown option, message, usage text, exit code 2). An unknown NAME, or a missing NAME, is a wrong argument: message to stderr, usage text, exit code 2, no PNG (like the other argument errors, AC-7). If the option is given more than once the last one wins, without message (architect's choice, the owner may prefer an error). The option on a file that has no affected colour icons is accepted and ignored, without message. `--help` names the option and both values; `--version` is unchanged. Arguments are processed left to right; the first `--help`, `--version` or argument error ends parsing (so `--pal foo --help` is an argument error with exit code 2, and `--help --pal foo` prints the help with exit code 0; the same as for `-o`). The output directory is created if missing. File names: `<rsc-name>_<index>_<type>.png`, for example `icons_12_cicon_8bit.png`; `<rsc-name>` is the input file name without extension and keeps names of several files from colliding; `<index>` is the object index. Types: `icon`, `image`, `cicon_<N>bit` (N = planes of the entry, 1 to 8) and `cicon_<N>bit_sel` for the selected image of that entry. The old switches `--noswap`, `--debug` and `--log` are dropped.
- Error classes and exit code. File-level defects: the header (RSHDR) or an object table, free-image table or other table the reader needs is truncated, inconsistent or outside the file. The extension array and the colour icon table are not tables the reader needs in this sense: only G_CICON objects use them, so their faults are object-level defects (see below) and mono objects stay exportable. The whole file is rejected before any export: one message, non-zero exit, no PNG at all. Object-level defects: one object (G_ICON, G_IMAGE, G_CICON or one of its chain entries, free image) has width or height 0, exceeds the size cap below, has data, mask or chain lying outside the file, or is a colour icon entry with more than 8 planes (9 to 15 planes, or 16, 24, 32 bit, which are not supported). That object is skipped: a message naming it, no PNG for it, and the other valid objects of the file are still exported (partial export). The exit code is non-zero if any defect occurred (file-level or object-level), and 0 only if no defect occurred and at least one PNG was written. An unusable chain entry of a G_CICON skips only that entry's PNGs where the chain can still be followed safely, otherwise the whole G_CICON object. A chain entry with more than 8 planes is such an unusable entry: one message naming it, no PNG for it (neither normal nor _sel), exit code non-zero; the entry size is computed from its plane count, so the chain is followed with that size when it lies inside the file, and the other entries of the chain and the other objects are still exported; if the size lies outside the file the whole G_CICON is skipped. Size cap: width and height of every exported image (icon, image, colour icon entry, free image) are each at most 2048 pixels, so the RGBA buffer is at most 2048*2048*4 = 16 MiB; larger is an object-level defect. Colour icon table and extension array: if the extension array (at rsh_rssize) or the colour icon table is missing, truncated, inconsistent or outside the file, or the CICONBLK record of a G_CICON object cannot be found or lies outside the file, then each G_CICON object is an object-level defect (one message naming it, no PNG for it, the other objects of the file are still exported, exit code non-zero); the file is not rejected as a whole. A chain is walked by the entry count of its CICONBLK; there is no pointer chain in the format and next_res is ignored. A count larger than the data present is an object-level defect of that G_CICON. Repeated plane count in one chain: within one G_CICON chain, the second and every later entry whose plane count equals that of an earlier VALID entry of the same chain is an entry-level defect (the file name would be the same): one message naming the object index and the entry number, no PNG for that entry (neither normal nor _sel), exit code non-zero; the first valid entry with that plane count is exported, and the other entries and objects of the file are still exported. 'Earlier entry' means an earlier valid entry: an invalid entry (more than 8 planes, a truncated or otherwise unusable one) was not exported and does not reserve the name, so a later valid entry with that plane count is exported. The file names are unchanged (`<rsc-name>_<index>_cicon_<N>bit[_sel].png`).
- Behaviour decisions: an `.rsc` file without any exportable object gives a message and a non-zero exit (also when every object was skipped as defective). A colour icon entry with more than 8 planes (9 to 15 planes, or 16, 24, 32 bit; at most 8 planes are supported) gives a message and a non-zero exit, see 'Error classes and exit code'. For a G_CICON with several colour depths (chain of CICON entries) all depths are exported: one PNG per chain entry, named with its depth, for example `icons_12_cicon_4bit.png` and `icons_12_cicon_8bit.png`; for each entry the normal image and, if the entry has a selected image, the selected image is exported too, for example `icons_12_cicon_8bit.png` and `icons_12_cicon_8bit_sel.png`; the selected image uses the selected mask only if the sel_mask long of the entry is non-zero, otherwise the normal mask (the bytes in the selected-mask slot are then ignored); an entry without a selected image yields only the normal PNG, without message or error. Free images (`rsh_frimg`, not referenced by an object) are exported for now, named `<rsc-name>_<k>_freeimage.png`; k is the position of the entry in the free-image table counted from 0, and an entry that is skipped leaves a gap in the numbering. Several table entries pointing to the same BITBLK, and entries pointing to a BITBLK that a G_IMAGE object uses, are exported once, at the first position (the object's PNG counts as first); two BITBLKs are the same only if they start at the same file offset. At most CICON_MAX_ENTRIES = 256 chain entries per CICONBLK are accepted; a larger entry count is an object-level defect of that G_CICON (one message, the object is skipped, no PNG for it, other objects exported, exit code non-zero). At most FREEIMAGE_MAX = 4096 table entries are processed; more is an object-level defect (one message, the remaining entries are skipped, exit code non-zero). A free-image pointer outside the file or a damaged BITBLK is an object-level defect (the table itself lying outside the file stays file-level). The owner may remove this feature later.
- Global output limits, per run and across objects, chain entries (normal and _sel) and free images: at most PNG_LIMIT = 10000 PNG files, and at most MAX_PIXELS = 8388608 (2^23) pixels in total, the sum of w*h over all PNG files written. MAX_PIXELS is 512 icons of 128x128 pixels; the largest real test file has 388 icons, 512 is the headroom; it is also at least two images of the maximum size 2048x2048 (4194304 pixels each), so the size cap above never rejects a legal single image. The tool refuses the next PNG when PNG_LIMIT files are already written, or when the pixel total so far plus w*h of that image would exceed MAX_PIXELS. w*h is computed without overflow and checked before the RGBA buffer is allocated or the image is decoded. On the first refusal the tool prints one message, skips all remaining objects and exits non-zero (object-level defect rule: the PNGs already written stay). Writing exactly PNG_LIMIT files, or reaching exactly MAX_PIXELS, with nothing further attempted is not a limit hit: no message and exit code 0 (if no other defect occurred). A PNG whose write fails is not counted. PNG_LIMIT and MAX_PIXELS may be changed at build time (-DPNG_LIMIT=N, -DMAX_PIXELS=N) for tests only; the released values are 10000 and 8388608. PNG_LIMIT is 10000 (was 100000) because the many-small-objects case of a hostile file (about 69,600 1x1-pixel objects fit under 100000 files and MAX_PIXELS, about 280 MB and as many inodes) is not bounded well by the pixel cap; the largest real file has 388 icons, and a colour icon file with chain entries (1 to 8 planes, up to about 4 depths) and _sel images gives at most about 8 PNGs per icon, so a 388-icon colour file would give about 3100 PNGs: 10000 is about three times that. Colour icon files in rsrc/ have not yet been counted (open point, section 11).
- Mono pixels (G_ICON and G_IMAGE): the colour in ib_char / bi_color is ignored; the PNG is RGBA with fixed black and white. G_ICON: data bit 1 and mask bit 1 gives opaque black (0,0,0,255); data bit 0 and mask bit 1 gives opaque white (255,255,255,255); mask bit 0 gives a fully transparent pixel (alpha 0) whatever the data bit is, with colour channels 255,255,255. Colour icons (G_CICON, normal and _sel images) differ: a pixel with mask bit 0 is fully transparent with all four channels 0, (0,0,0,0), whatever the pixel value is. G_IMAGE has no mask: data bit 1 gives opaque black, data bit 0 opaque white, every pixel alpha 255. Bits are read most significant bit first; width is the pixel width from the structure (padding bits to the 16-bit row boundary are not output). A mono object with width or height 0 or above the size cap, or whose data or mask lies outside the file, is an object-level defect (see 'Error classes and exit code'): message, no PNG for it, non-zero exit, other valid objects still exported.
- Mono pixel size (refines 'Mono pixels'): the PNG size comes from the data structure, never from the object. G_IMAGE: width = bi_wb*8 pixels (all stored bits; bi_wb is the row width in bytes, normally even; an odd bi_wb is accepted as long as the data bi_wb*bi_hl lies inside the file), height = bi_hl; ob_width, ob_height, bi_x, bi_y are ignored. G_ICON: width = ib_wicon, height = ib_hicon (pixels; padding bits to the 16-bit row boundary are not output); data and mask rows are ((ib_wicon+15)/16)*2 bytes; ob_width, ob_height and ib_xicon, ib_yicon are ignored.
- Palette for colour icons: colour icon pixel values are mapped to RGB through a 256-entry palette. Two palettes are built into the program as constant tables, so users need no palette files: `gem` (the Atari TOS palette, the default when no option is given) and `nvdi` (the NVDI palette). They are selected with `--pal`/`-p` (section 5, 'Command line'). The choice changes only the colour of opaque pixels; size, alpha, file names and the number of files are the same for both. Affected plane counts: colour icons with 1 to 8 planes (the palette option changes the RGB of every opaque pixel whose pen the palettes give differently). The two palettes differ in pens 0 to 15 (10 of 16 entries; pens 0, 1, 2, 3, 4 and 6 are identical) and in pens 16 to 254 (pen 255 is identical), so icons with 1 to 4 planes, which use only pens 0 to 15, can differ between the palettes as well as 5 to 8 plane icons. The table values come only from the confirmed tables of `docs/research/palettes-8plane.md` (exact source: `docs/research/palettes-8plane-dump.txt`); they are not stated in this spec. Rounding rule: the 0..255 channel values of the embedded tables are round-half-up of v*255/1000 from the 0..1000 values of the source files; the 9 tie values (palette `gem`, raw value 500) are 128, as in the owner's dump. Which pen a pixel value of a 1 to 8 plane icon means is an open point (section 11); it is answered before reference PNGs of real files are frozen.
- Licence of this project: GPL-3.0-or-later. LGPL code from `ref/` may be adapted into a GPL-3.0-or-later project only by owner decision (see section 9).

## 6. Repository layout and version control

- `src/`: source code.
- `tests/`: tests, generators for synthetic `.rsc` files, frozen reference PNGs.
- `docs/`: documentation.
- `rsrc/` (test input) and `ref/` (documentation): read-only for all roles.
- `legacy/`: read-only reference copy of the old `main.c`; not versioned.
- Not in the repository (`.gitignore`): `legacy/`, `rsrc/`, `ref/`, build output (`build/`, object files, binary), PNGs produced by test runs. Frozen reference PNGs in `tests/` are versioned.
- Consequence: tests that use `rsrc/` only run where that folder exists; the synthetic tests must run everywhere.
- Branches and commits: no special rules.
- The duplicate `main.c` in the project root was deleted (identical copy kept in `legacy/`).

## 7. Toolchain

- Build: `make` with gcc or clang, flags `-std=c99 -Wall -Wextra -Werror`.
- Lint: cppcheck plus compiler warnings (toolchain phase supplies an alternative if cppcheck is missing).
- Tests: shell and C test runner in `tests/`, plus runs under AddressSanitizer and UBSan.
- Check command: `scripts/check.sh` runs build, lint and tests.
- Big-endian check (AC-5): cross build with `m68k-atari-mint-gcc` 4.6.4 and run in Hatari 2.6.1 with an EmuTOS image (`RSC2PNG_TOS`, default `~/Schreibtisch/emutos-512k-1.4/etos512de.img`). The source must therefore compile with that compiler. Not in the repository: the EmuTOS image and the cross toolchain.
- Symlinks at output names: An existing symlink at an output name is removed and never followed where the C library defines O_NOFOLLOW (Linux). On the Atari target (mintlib; plain TOS has no symlinks) the flag is not available with the feature set used, and a link created by another process between the removal and the open is not detected.

## 8. Team, ticket backend, audit and security policy

- Ticket backend: `files`.
- Audit policy: every ticket needs an auditor PASS before it can be closed.
- Roles: lead, architect, implementer, tester, auditor, plus the optional roles security reviewer and researcher.
- Security reviewer: chosen because the tool reads untrusted binary files whose offsets and sizes come from the file itself. Security policy: every ticket that reads data from an `.rsc` file or allocates memory based on it needs a security review before it can be closed.
- Researcher: chosen because `ref/` is a reference the team keeps consulting and the extended RSC format has open points (for example CICONBLK offsets).

## 9. Owner decisions

The team always brings these to the owner:

1. Changes of scope (sections 1 to 3).
2. New dependencies other than libpng.
3. Adopting code from `ref/` (LGPL) or from `legacy/` into the source tree.
4. Approval of the frozen reference PNGs.
5. Changes of the licence (GPL-3.0-or-later) or of output formats and file names that users see.

## 10. Existing work

Only for projects with an imported `legacy/`. One row per component of
`docs/legacy-survey.md`.

| Component | Path under legacy/ | Decision | Notes |
|---|---|---|---|
| Struct definitions | legacy/main.c:13-19 | rewrite | Header layout unverified; BITBLK (G_IMAGE) and variable-size CICONBLK missing. |
| Byte swap | legacy/main.c:23-24 | rewrite | Must work on big-endian hosts without a `--noswap` switch. |
| Palette | legacy/main.c:26-30 | rewrite | Colours of 1 to 8 plane icons (pens 0-255) must match the selected built-in palette (`gem` or `nvdi`, section 5 'Palette for colour icons'), not a grey ramp. |
| PNG writer | legacy/main.c:32-45 | adopt | Complete; gets error handling and passes the same checks as new code. |
| Mono export | legacy/main.c:47-68 | rewrite | Reads unchecked; G_IMAGE not covered. |
| Colour export | legacy/main.c:70-109 | rewrite | Missing handling of more than 8 planes (16/24/32 bit are dropped, section 5); row buffer handling faulty. |
| Main / parser | legacy/main.c:111-207 | rewrite | Offsets unchecked, CICON chain can loop forever, hand-written JSON. |

Findings from the survey that stay valid as reference until the format specification says otherwise: mask bit 1 = opaque; mono data bit 1 = black; output names `icon_<i>_mono.png` and similar. The CICONBLK offset formula (`rss + spec*sizeof(CICONBLK)`) is unconfirmed.

Licence: owner states `legacy/` is their own code; it is not versioned (ignored in git).

## 11. Open points

Points that came up and are not settled. One line each; a line is removed
when it is settled. Empty, or explicitly deferred by the owner, before the
spec is approved.

- Palette option (section 5): owner's assumption, unverified: both palettes come from files that FreeMiNT/XaAES also ship; their origin and licence are not determined (the files carry no text), and the product licence stays GPL-3.0-or-later. Owner to confirm, or to supply sources, before the tables are released in a public version.
- Palette option (section 5): the option given twice (last one wins, chosen by the architect) and the option on files without colour icons (ignored, no message) are to be confirmed by the owner.
- Palette option (section 5), pixel value to pen for 1 to 7 planes: `docs/research/colour-icons.md` section 5 gives only a derived rule, read from EmuTOS (pixel values are hardware register numbers, pen = inverse of MAP_COL_ROM: 1 plane pixel 0 white, 1 black; 2 planes 0 white, 1 red, 2 green, 3 black; 4 planes pixel 0..15 = pens 0,2,3,6,4,7,5,8,9,10,11,14,12,15,13,1). WinDom's table agrees for pixels 0 to 14 and differs at pixel 15 (pen 16). The note gives no rule for 3 planes and none for 5 to 7 planes. Open, unconfirmed: no mapping is fixed here; it must be answered with a real file of that plane count before real-file references are frozen (tester ticket T-0016).
- Palette option (section 5), pixel value to palette entry for 8 planes: VDI pen = pixel (EmuTOS: pens 16..254 as pixel, pixel 255 = pen 1 black, register 15 = pen 255) or pen = pixel + 1 for pixels 16..254 (WinDom, pixel 255 = pen 1, pixel 15 = pen 16). The two palettes differ by exactly this one-pen shift: nvdi[p] = gem[p+1] for p = 16..229 except p = 60, so the choice of mapping and of palette are tied. Labels by the owner: gem = Atari TOS palette, nvdi = NVDI palette. The mapping is OPEN; it is decided with a real 8-plane file (candidates in the research note: rsrc/thing/thing{0,1,2,5,14}.rsc, rsrc/icons/colortos/icons.rsc) and confirmed by the owner before real-file references are frozen. Synthetic references use the mapping chosen in the tester's generator (same as the product) and stay valid only for it.
- Mono icon: data bits set where the mask is 0. Proposed: transparent (section 5). Alternative: show them (as EmuTOS does). Owner to confirm.
- Output limits and odd bi_wb (section 5): PNG_LIMIT = 10000, MAX_PIXELS = 8388608, FREEIMAGE_MAX = 4096 and CICON_MAX_ENTRIES = 256 are decided (section 5); dedup by BITBLK content instead of start offset is not adopted; accepting an odd bi_wb is not yet decided. Owner to confirm.
- PNG_LIMIT = 10000 against real colour icon files (section 5): the PNG count (normal, _sel and every chain entry) of each colour icon file in rsrc/ has not been counted yet. The tester of T-0015 counts them; if any real file would exceed 10000 PNGs, PNG_LIMIT must be raised again by a new owner decision.
