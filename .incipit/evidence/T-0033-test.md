# T-0033 test evidence (tester, verify)

Tested state: HEAD 57d0037 (implementation commit; working tree unchanged except the ticket file).
Parent for comparisons: 57d0037~1, both extracted with git archive into scratch dirs and built with the
Makefile. All scratch work (harness scripts, mutants, trace copies) lives in the session scratchpad; nothing
was added to tests/ (T-0034 holds the permanent cases; the case list is at the end). rsrc/ present (34 files).

Method: files from tests/rscgen_cicon.py (chain(), entry_n(), Entry, CIcon, build()); expected PNG set and
pixels computed from the generator grids (first VALID entry per plane count per object; later duplicates
nothing), PNGs decoded with tests/pngcmp.py (PIL), compared pixel-exact; stderr repeat messages compared
literally against the expected text; exit code checked.

## Criterion 1 (precondition P-0014 / T-0032). PASS
SPEC.md contains P-0014 wording; T-0032 closed (receipt c846128 in git log, ticket history). Implementer's first
comment states both.

## Criterion 2 (repeat = one message, no PNG, exit non-zero, first entry unchanged). PASS
Exact message text observed: `rsc2png: colour icon object <idx>: entry <n> repeats the plane count <p> of an
earlier entry, entry skipped`. <n> is 1-based (k+1), same base as the existing 9-planes message
('entry 1 has 9 planes ...') and the parser messages ('entry %lu' with k + 1).
Cases (all: PNG set and pixels == oracle, repeat messages == expected list, rc 1):
- A [4,8,4,8] each with sel: 4bit,4bit_sel,8bit,8bit_sel; messages for entry 3 (pc 4) and 4 (pc 8).
- B [4,4]: 4bit,4bit_sel; message entry 2.
- C [4,4,4]: messages entry 2 and 3.
- D [8,4,8,1,4]: 1,4,8 (+_sel); messages entry 3 (pc 8), entry 5 (pc 4).
- E [1..8,1..8]: 16 PNGs, 8 messages entries 9..16 (pc 1..8), every second entry repeats.
- F [4 nosel, 4 sel]: only 4bit, NO 4bit_sel (the duplicate's sel image is not exported either); G [4 sel, 4 nosel]: 4bit + 4bit_sel.
- Control [4,8] (no duplicate): rc 0, no message, 4 PNGs.
First entry "equals the single-entry case":
- [4,4] vs single(4) (same generator, same size): 4bit.png and 4bit_sel.png byte-identical.
- [4,8,4,8]: the 4bit PNG is 16x16, the single(4) file is 16x4: the generator sizes a chain by its deepest entry (h = 16)
  so the entry data are different, this is a generator property, not a product defect. Compared to the same generator chain
  without duplicates [4,8]: all four PNGs (4bit, 4bit_sel, 8bit, 8bit_sel) byte-identical to those of [4,8,4,8]. Pixel
  comparison against the oracle also passes. PASS.

## Criterion 3 (invalid entries do not reserve). PASS (one note)
- [9pl, 4]: 4bit+_sel exported, only the 9-planes message, rc 1.
- [0pl, 4, 4]: 0-planes message (entry 1), repeat message entry 3, 4bit(+_sel) once.
- [9, 4, 9, 4]: 9-planes messages entries 1, 3; repeat message entry 4 only; [4, 9, 4]; [4, 12pl, 4, 4]: same pattern.
  Invalid entries (planes 0 or >8) are skipped before plane_repeat and never set a bit.
- Truncated entry ([trunc 4, 4] and [4, trunc 4], cut body): the parser skips the WHOLE object ("entry 2: entry size lies
  outside the file, object skipped"), no PNG, same as the parent build (old: identical). This is existing behaviour of the
  parser (outside T-0033), so there is no "invalid entry followed by valid" case reachable with a truncated entry. Not a defect of T-0033;
  noted for the owner/T-0034 (no case for it).
- Other objects and mono icons of the file are exported (2-3 object cases below); file names unchanged
  (cic_<idx>_cicon_<N>bit[_sel].png, same as parent).

## Criterion 4 (per object; no accounting for skipped entries). PASS
- two objects [4] and [4] : 4 PNGs, no message, rc 0. Objects [4], mono icon, [4,8]: all exported, rc 0.
  3 objects [4,4],[4,4],[4]: each object's 4bit(+_sel) exported, repeat message in objects 1 and 2 only (object index in message).
- Trace copy of the new source (fprintf in export_one, before make_path / png_out_reserve / build_lut), run on [4,4,8] and
  [4,4,4,8,8]: the skipped entries (2, 3, 5) produce NO "export_one", reserve or build_lut line; only the repeat message.
  Count of calls for skipped entries: 0.
- -DPNG_LIMIT=2 on [4,4,8] (new): 4bit and 4bit_sel written, then message "entry 2 repeats the plane count 4 ..." (not counted),
  then the 8bit entry is refused by the limit: ONE limit message (first skipped ...8bit.png), rc 1, no further trace
  (loops stopped). Order of stderr lines: repeat message first, then the limit message. Old build with PNG_LIMIT=2:
  4bit, 4bit_sel, limit message at the duplicate (the duplicate was counted: it wanted to overwrite).
- -DMAX_PIXELS=520 (each image 16x16 = 256 px, so two fit, a third does not): [4,4] new: 4bit, 4bit_sel, repeat message, NO limit
  message, rc 1 (old: rc 0, but the duplicate overwrote); [4,4,8]: repeat message then the MAX_PIXELS refusal at 8bit, 2 PNGs.
  -DMAX_PIXELS=768: [4,4,8] gives 4bit, 4bit_sel, 8bit, then limit at 8bit_sel: a skipped duplicate charged nothing (otherwise 8bit would have been refused).

## Criterion 5 (fixed storage, no allocation). PASS (code review)
`unsigned seen` local in cicon_export, passed by pointer to the static plane_repeat; one flag bit per plane count; no malloc, no arithmetic on file values.
Guard order: `if (!c.entries[k].valid) continue;` (valid = planes 1..8, cicon.c:125) comes before plane_repeat, so planes is 1..8 there;
shift is `1u << (planes & 15u)` so the shift count is always < 16 < width of unsigned even if the guard were removed. Mask fits in unsigned (bits 1..8).
Interaction with T-0032 (criterion not numbered): [4,4] as the only chain: 1 object, 2 PNGs, one stderr line (the repeat message), rc 1, NO
'nothing exportable' line. Refusal stop: after the limit message the trace shows no further export calls (png_out_refused still ends the loops).

## Regression (parent vs new). PASS
Own harness, every file run with the parent build and the new build in fresh dirs, normal and `--list-objects`: exit code, stdout, stderr
(temp paths normalised), names and sha256 of all PNGs. Files: 99 cases of tests/test_cicon.py cases(), 449 of tests/rscgen_broken.py cases(),
34 real files of rsrc/ = 582 files, 1164 runs: 0 differences. No file of rsrc/ has a repeated plane count (no difference, no repeat message).

## Criterion 6 (builds, check). PASS
- gcc and clang, -std=c99 -Wall -Wextra -Wpedantic -Werror, each src/*.c compiled: no error, no warning.
- m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror -I/usr/m68k-atari-mint/include -c on all src/*.c: ok.
- scripts/check.sh: summary 23 passed, 0 skipped, 0 failed. Stages (all PASS): build, lint, selftest, be-env, cross, pngout, test, reader, icon,
  iconmore, freeimage, broken, brokensan, brokenself, cicon, ciconsan, ciconself, cparse, cparsesan, cparsemut, realfiles, realmut, realself.
  ASan/UBSan stages (brokensan, ciconsan, cparsesan) green. The sanitizer build (-fsanitize=address,undefined) of new/ also built with -Werror.

## Mutants (scratch copies of the new source, own checks c6.py with 8 cases). All caught.
- no check (condition made constant false): caught by A, B, E, [9,4,4], [33pl,1,1], 2 objects [4,4],[4,4].
- bit set also for invalid entries (plane_repeat before the valid test): caught only by [17pl,1] and [33pl,1,1]: because `planes & 15` maps
  17 and 33 to bit 1. Note for T-0034: include these cases (invalid entry with 17 or 33 planes then a valid 1-plane entry), the 9-planes cases do not detect this mutant.
- set global instead of per object (static): caught by 2 objects [4],[4] (rc 0 expected) and [4,4],[4,4].
- test inverted: caught by nearly every case (A, B, E, [9,4,4], [17,1], [33,1,1], both two-object cases).
Unmutated build: all 8 cases pass.

## Case list for T-0034 (generator tests/rscgen_cicon.py; chains with g.chain(spec), spec (planes, "distinct"|None))
1. [4,8,4,8] sel: PNG set 4,8 (+_sel); messages entries 3 (pc 4), 4 (pc 8); rc 1.
2. [4,4], [4,4,4], [8,4,8,1,4], [1..8,1..8] (messages entries 9..16); [4 nosel, 4 sel] (no _sel PNG at all).
3. [9,4,4], [0 planes,4,4], [4,9,4], [9,4,9,4], [4,12,4,4]; [17 planes,1] and [33 planes,1,1] (needed against a mutant that records invalid entries).
4. Two objects each [4]: rc 0, no message; [4,4],[4,4],[4]: message per object; objects with a mono icon between.
5. [4,4] alone: one stderr line (no 'nothing exportable'), rc 1.
6. Limits (scratch builds): -DPNG_LIMIT=2 on [4,4,8]; -DMAX_PIXELS=520 on [4,4] and [4,4,8]; -DMAX_PIXELS=768 on [4,4,8].
7. Byte compare of the first entry: [4,4] vs single(4); [4,8,4,8] vs [4,8].
