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
| AC-3 | Colour icons with 1 to 8 planes and with 16, 24 and 32 bit are exported pixel-exact. | Compare PNGs with reference images. | unproven |
| AC-4 | Transparency follows the icon's mask. | Check the alpha channel of the reference PNGs. | unproven |
| AC-5 | The result is identical on little-endian and big-endian hosts, without a switch. | Build the tool with `m68k-atari-mint-gcc` (libpng from `/usr/m68k-atari-mint`), run it on an emulated Atari ST (Hatari with an EmuTOS image) and compare its PNGs with the Linux run. | proven |
| AC-6 | A damaged or truncated `.rsc` gives an error message and a non-zero exit code, never a crash or endless loop. A file-level defect (header or object table, section 5 'Error classes') exports nothing; an object-level defect skips only that object (no PNG for it) while the other valid objects are exported, and the exit code is non-zero. | Corrupted test files, run under a timeout and sanitizers; for object-level cases: no PNG for the defective object, PNGs of the valid objects allowed, non-zero exit, message. | proven |
| AC-7 | A missing file or wrong arguments give a message and a non-zero exit code. | Shell invocation. | proven |
| AC-8 | The tool builds without warnings under `-Wall -Wextra` and offers `--help` and `--version`. | Build command and invocation. | proven |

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
- Command line: `rsc2png [-o OUTPUT_DIR] file.rsc`. Without `-o` the PNGs go to the current directory. The output directory is created if missing. File names: `<rsc-name>_<index>_<type>.png`, for example `icons_12_cicon_8bit.png`; `<rsc-name>` is the input file name without extension and keeps names of several files from colliding; `<index>` is the object index. Types: `icon`, `image`, `cicon_<N>bit` (N = planes of the entry, or 16, 24, 32 for true colour) and `cicon_<N>bit_sel` for the selected image of that entry. The old switches `--noswap`, `--debug` and `--log` are dropped.
- Error classes and exit code. File-level defects: the header (RSHDR) or an object table, free-image table or other table the reader needs is truncated, inconsistent or outside the file. The whole file is rejected before any export: one message, non-zero exit, no PNG at all. Object-level defects: one object (G_ICON, G_IMAGE, G_CICON or one of its chain entries, free image) has width or height 0, exceeds the size cap below, has data, mask or chain lying outside the file, or is a colour icon with 9 to 15 planes. That object is skipped: a message naming it, no PNG for it, and the other valid objects of the file are still exported (partial export). The exit code is non-zero if any defect occurred (file-level or object-level), and 0 only if no defect occurred and at least one PNG was written. An unusable chain entry of a G_CICON skips only that entry's PNGs where the chain can still be followed safely, otherwise the whole G_CICON object. Size cap: width and height of every exported image (icon, image, colour icon entry, free image) are each at most 2048 pixels, so the RGBA buffer is at most 2048*2048*4 = 16 MiB; larger is an object-level defect.
- Behaviour decisions: an `.rsc` file without any exportable object gives a message and a non-zero exit (also when every object was skipped as defective). A colour icon with 9 to 15 planes (at most 8 planes are expected) gives a message and a non-zero exit. For a G_CICON with several colour depths (chain of CICON entries) all depths are exported: one PNG per chain entry, named with its depth, for example `icons_12_cicon_4bit.png` and `icons_12_cicon_8bit.png`; for each entry the normal image and, if the entry has a selected image, the selected image is exported too, for example `icons_12_cicon_8bit.png` and `icons_12_cicon_8bit_sel.png`; the selected image uses the selected mask if the entry has one, otherwise the normal mask; an entry without a selected image yields only the normal PNG, without message or error. Free images (`rsh_frimg`, not referenced by an object) are exported for now, named `<rsc-name>_<k>_freeimage.png`; k is the position of the entry in the free-image table counted from 0, and an entry that is skipped leaves a gap in the numbering. Several table entries pointing to the same BITBLK, and entries pointing to a BITBLK that a G_IMAGE object uses, are exported once, at the first position (the object's PNG counts as first); two BITBLKs are the same only if they start at the same file offset. At most FREEIMAGE_MAX = 4096 table entries are processed; more is an object-level defect (one message, the remaining entries are skipped, exit code non-zero). A free-image pointer outside the file or a damaged BITBLK is an object-level defect (the table itself lying outside the file stays file-level). The owner may remove this feature later.
- Global output limit: at most PNG_LIMIT = 100000 PNG files are written per run, across objects, chain entries and free images. When the limit is reached the tool prints one message, skips all remaining objects and exits non-zero (object-level defect rule: the PNGs already written stay).
- Mono pixels (G_ICON and G_IMAGE): the colour in ib_char / bi_color is ignored; the PNG is RGBA with fixed black and white. G_ICON: data bit 1 and mask bit 1 gives opaque black (0,0,0,255); data bit 0 and mask bit 1 gives opaque white (255,255,255,255); mask bit 0 gives a fully transparent pixel (alpha 0) whatever the data bit is, with colour channels 255,255,255. G_IMAGE has no mask: data bit 1 gives opaque black, data bit 0 opaque white, every pixel alpha 255. Bits are read most significant bit first; width is the pixel width from the structure (padding bits to the 16-bit row boundary are not output). A mono object with width or height 0 or above the size cap, or whose data or mask lies outside the file, is an object-level defect (see 'Error classes and exit code'): message, no PNG for it, non-zero exit, other valid objects still exported.
- Mono pixel size (refines 'Mono pixels'): the PNG size comes from the data structure, never from the object. G_IMAGE: width = bi_wb*8 pixels (all stored bits; bi_wb is the row width in bytes, normally even; an odd bi_wb is accepted as long as the data bi_wb*bi_hl lies inside the file), height = bi_hl; ob_width, ob_height, bi_x, bi_y are ignored. G_ICON: width = ib_wicon, height = ib_hicon (pixels; padding bits to the 16-bit row boundary are not output); data and mask rows are ((ib_wicon+15)/16)*2 bytes; ob_width, ob_height and ib_xicon, ib_yicon are ignored.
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
| Palette | legacy/main.c:26-30 | rewrite | Colours 16-255 must match the real VDI palette, not a grey ramp. |
| PNG writer | legacy/main.c:32-45 | adopt | Complete; gets error handling and passes the same checks as new code. |
| Mono export | legacy/main.c:47-68 | rewrite | Reads unchecked; G_IMAGE not covered. |
| Colour export | legacy/main.c:70-109 | rewrite | Missing 9-15 and 24/32 planes; row buffer handling faulty. |
| Main / parser | legacy/main.c:111-207 | rewrite | Offsets unchecked, CICON chain can loop forever, hand-written JSON. |

Findings from the survey that stay valid as reference until the format specification says otherwise: mask bit 1 = opaque; mono data bit 1 = black; output names `icon_<i>_mono.png` and similar. The CICONBLK offset formula (`rss + spec*sizeof(CICONBLK)`) is unconfirmed.

Licence: owner states `legacy/` is their own code; it is not versioned (ignored in git).

## 11. Open points

Points that came up and are not settled. One line each; a line is removed
when it is settled. Empty, or explicitly deferred by the owner, before the
spec is approved.

- Mono icon: data bits set where the mask is 0. Proposed: transparent (section 5). Alternative: show them (as EmuTOS does). Owner to confirm.
- Output limits and odd bi_wb (section 5): PNG_LIMIT = 100000 and FREEIMAGE_MAX = 4096 are recommendations; dedup by BITBLK content instead of start offset is not adopted; accepting an odd bi_wb is not yet decided. Owner to confirm.
