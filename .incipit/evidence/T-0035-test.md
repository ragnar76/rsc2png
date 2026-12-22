# T-0035 test evidence (verify): docs/colour-icon-export.md

Tested state: HEAD ba45df4 (doc added in c020b0d, ticket commit 7372f91); working tree clean except
.incipit/tasks/T-0035.json (ticket file, not mine). Product built with `make all` (build/rsc2png).
Scratch files and scratch builds in the session scratchpad only; no file of src/, tests/, docs/ changed.
Method: every concrete statement of the doc read against src/ and SPEC.md sections 5 and 11, and where
observable run with generator files (tests/rscgen_cicon.py, imported read-only).

## Criteria

1. PASS. File exists, English, headings and bullet lists, SPEC section references, same style as
   docs/mono-icon-export.md. `git show --stat c020b0d 7372f91`: c020b0d adds only
   docs/colour-icon-export.md (112 lines); 7372f91 changes only .incipit/tasks/T-0035.json.
2. PASS. Run: chain [4 with sel, 8 with sel (sel_mask 0)] gives `a_1_cicon_4bit.png`,
   `a_1_cicon_4bit_sel.png`, `a_1_cicon_8bit.png`, `a_1_cicon_8bit_sel.png`; an entry without sel gives only the
   normal PNG, no message (chain [4,8]/[4] cases). Two objects with one 4-plane entry each give
   `f_1_cicon_4bit.png` and `f_2_cicon_4bit.png`. Source: cicon_export.c make_path, has_sel.
3. PASS. Mask: decoded the PNGs of the 8-plane entry with sel_mask long 0: alpha of `_sel` equals alpha of normal
   (code cicon.c:108 sel_mask_off = mask_off); 4-plane entry with own selected mask: alpha differs. Transparent
   pixel values found in the PNG: only (0,0,0,0).
   Entry defect >8 planes, chain [9,4]: stderr
   `rsc2png: colour icon object 1: entry 1 has 9 planes (1 to 8 are supported), entry skipped`, exit 1, only
   `c_1_cicon_4bit.png` written. 0 planes: same message with "has 0 planes", exit 1, other object exported.
   Repeat, chain [4,4]: `rsc2png: colour icon object 1: entry 2 repeats the plane count 4 of an earlier entry, entry
   skipped`, exit 1, one `b_1_cicon_4bit.png`. Same count in two objects: exit 0, both written (no defect).
   Texts byte-identical to the doc (apart from the doc's line wrapping inside backticks). The "invalid entry does not
   reserve" rule: [9,4] case exports the 4. Object-level count: count 257 gives
   `rsc2png: colour icon object 1: the entry count is too large, object skipped`, exit 1, mono icon still exported.
   Source check of the table/extension/size defects: cicon.c:235 text `... <reason>, object skipped`, check_size
   (2048, 0). The whole-G_CICON-skip rule when the implied size lies outside the file is SPEC 5 and cicon.c
   entry_scan (read, not run).
4. PASS. `-p gem|nvdi`, `--pal`: 8-plane icon (pixels 16..31) and 4-plane icon (pixels 0..15) give different PNGs for gem and nvdi
   (so 1..4 planes differ too, as SPEC 5 says); no option = gem (cmp identical); `-p nvdi -p gem` = gem (last wins, no message).
   Mono-only file with `-p nvdi`: exit 0, accepted. Argument errors (`-p foo`, `-p` without value, `-p GEM`, `--pal=gem`,
   `-pgem`): exit 2 with usage text, no PNG. Help text in the doc equals usage() in main.c. Palette tables: 256 entries; differing pens per
   tests/cicon_pal.py: 5,7..15 below 16, up to 254, pen 255 not in the list (doc and SPEC 5 agree). Pen 1 black in both.
   Origin/licence unverified: flagged as in SPEC section 11 and the palette.c header.
5. PASS. cicon_pen.c/.h read: contiguous layout, interleaved alternative unused, pixel 2^N-1 = pen 1, pixel 0..14 table
   `0,2,3,6,4,7,5,8,9,10,11,14,12,15,13` (identical to reg_to_pen), pixel 15 (planes >= 5) and 16..254 = pixel.
   Flags: provisional, unconfirmed layout, mapping, contested pixel 15 at 5..8 and 2^N-1 at 5..7 (cicon_pen.h), WinDom
   candidate for 8 planes (SPEC 129), no rule for 3 and 5..7 planes (SPEC 128), pen versus register and T-0016 (SPEC 128/129),
   nvdi pens 60/248 (palette.c; values checked: nvdi 60 = (0,0,192), 248 = (51,51,153)). No claim found stronger than SPEC or code.
   Loose flag (not WRONG): the doc marks the palette labels (gem = Atari TOS, nvdi = NVDI) "Unconfirmed"; SPEC 129 states them
   as "Labels by the owner" without an unconfirmed flag. The doc's second half (tied to the open mapping) is what SPEC says. The flag is weaker
   in content than it looks but is conservative, not a stronger claim.
6. PASS. png_out.h: PNG_LIMIT 10000ul, MAX_PIXELS 8388608ull; cicon.h CICON_MAX_ENTRIES 256u. Scratch build
   -DPNG_LIMIT=2 on a 4-PNG file: stderr `rsc2png: output limit of 2 PNG files reached, remaining objects skipped (first
   skipped: 'l3/a_1_cicon_8bit.png')`, exit 1, two PNGs stay, rest skipped; a 2-PNG file with the same build: exit 0, no message
   (exact limit is no hit). Scratch build -DMAX_PIXELS=100: `rsc2png: output limit MAX_PIXELS of 100 pixels would be exceeded
   by 16x16, remaining objects skipped (first skipped: 'l2/a_1_cicon_4bit.png')`, exit 1. Texts match the doc templates.
   F1: file with only a count-0 G_CICON: `rsc2png: 'd.rsc': no PNG written, nothing exportable`, exit 1 (single message);
   count-0 G_CICON plus mono icon: exit 0 (no defect on its own). After a defect (chain [9] alone is not needed: main.c:319
   prints only when rc == 0) no second message: source check; in the [9,4] run only the entry message appeared.
   `no exportable images or icons found` text matches main.c:311.
7. PASS. Every statement of the doc was traced to SPEC/code above; the unconfirmed points are marked and match SPEC 11.
   The implementer's source list in the ticket comment is present. Line numbers in it are partly approximate (the png_out.h
   entry is garbled: "file lines 385-393 of listing; header lines 27-34"; the real lines are 25-35); contents correct.
8. PASS. `scripts/check.sh`: `summary: 27 passed, 0 skipped, 0 failed` (realfiles PASS, rsrc present). Commit diff: doc + ticket file only.

## Spec gap (owner question)
Transparent colour-icon pixels are (0,0,0,0) in the product (cicon_export.c decode: channels 0 when mask bit is 0; verified in a PNG).
SPEC section 5 gives a value only for mono pixels ((255,255,255,0)); for colour icons it says nothing about the colour channels
of alpha 0. The doc says (0,0,0,0) plainly ("fully transparent pixel (0,0,0,0)"). Recommend the owner decide whether the spec should
state it, or whether colour icons should use (255,255,255,0) like mono icons (a product change, out of scope for this ticket).

## Result
No statement WRONG. Loosely flagged: palette labels marked "Unconfirmed" (see 5). Verdict PASS. Audit pending (audit_required).
