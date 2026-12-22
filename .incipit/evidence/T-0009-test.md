# T-0009 test evidence (tester, order build)

State tested: base commit e92fa9a plus the working tree of this ticket (new files
`tests/cicon_pal.py`, `tests/cicon_map.py`, `tests/rscgen_cicon.py`, `tests/cicon_model.py`,
`tests/test_cicon.py`; changed `scripts/check.sh`, `docs/test-plan.md`). Committed with task_commit.
No file of `src/`, `SPEC.md` or `docs/research/` was touched.

## What was built

| File | Role |
|---|---|
| `tests/cicon_pal.py` | Own parser of `docs/research/palettes-8plane-dump.txt` (gem, nvdi, 256 pens each, 0..255 column as dumped). `check_dump()` proves: rounding equals round-half-up(raw*255/1000) for all 512 entries; the dump equals the table in `docs/research/palettes-8plane.md` row by row (256 rows, identical-mark too); the note carries the "confirmed" marker (A7: stop otherwise). 249 pens differ, 7 equal (0,1,2,3,4,6,255). Nothing from `src/palette.c`. |
| `tests/cicon_map.py` | THE ONE PLACE for the two provisional rules (see below). |
| `tests/rscgen_cicon.py` | Generator of vrsn 4 files: header, objects, mono G_ICON objects, extension array at rsh_rssize, colour icon table (-1 terminated), variable-size CICONBLK records with chains, selected data and mask. `expected(cf, pal)` gives {png name: RGBA grid} from the generator's own pixel grids. |
| `tests/test_cicon.py` | 99 cases (17 valid, 74 defect, 8 safe), judge, selftest. Stages `cicon`, `ciconsan`, `ciconself` added to `scripts/check.sh` in the existing format; no stage weakened. |
| `tests/cicon_model.py` | Stub "model product" in Python (own byte reader, own planar decoder), used ONLY by the selftest to prove generator, grids and judge agree, and to host deliberate bugs (mutants). |

## Provisional rules (one place: tests/cicon_map.py, both open points)

1. Pixel to pen (SPEC section 11 open point, P-0010, T-0016): default `emutos` = hardware register
   number inverted through MAP_COL_ROM for pixels 0..14, last pixel (2^N-1) = pen 1, 8 planes pixels
   16..254 = pen = pixel; alternative `windom` (8 planes pen = pixel + 1). Switch: `RSCGEN_PEN_MAPPING=windom`.
   **Assumptions recorded (no source rule):** 3 planes use the same rule as 1, 2, 4 planes (pixel 7 = pen 1);
   5..7 planes: pixels 16..2^N-2 = pen = pixel. Contested pixel values (N>=5 and pixel 15; 5<=N<=7 and pixel
   2^N-1) raise in `pen_for()` and are kept out of the visible pixels by the mask (mask 0), so no expectation
   depends on an invented rule there. Plane counts 1 and 2 cannot show the palette choice under this mapping
   (pens 0,2,3,1 are identical in both palettes); the grids are equal and the selftest states it.
   Synthetic references are valid only for this mapping (SPEC section 11 says so too).
2. Plane layout (unchecked against a picture): default `contiguous` (research section 4: plane 0 whole image,
   then plane 1, MSB leftmost, value = sum of bit << plane); alternative `interleaved` (old legacy reading:
   per row all planes). Switch: `RSCGEN_PLANE_LAYOUT=interleaved`.
   Both switches were exercised: `--selftest` passes with the default, with `RSCGEN_PEN_MAPPING=windom` and with
   `RSCGEN_PLANE_LAYOUT=interleaved` (the mutant checks then use the opposite value).

## Criteria

Commands: `python3 -I tests/test_cicon.py --selftest` (87 PASS lines, 0 FAIL, "selftest passed"; about 30 s),
`python3 -I tests/test_cicon.py --list` (99 cases), `python3 -I tests/test_cicon.py` and `--san`,
`scripts/check.sh`.

1. Generator, planes 1..8, known grid, partly set mask: PASS. 16/24/32 bit dropped (A5, P-0008), no such
   case. Cases `valid-planes-{1..8}-sel`; selftest checks per N: normal and _sel expected, alpha 0 and 255 occur.
2. 9..15 planes (and 16, 24, 32 per A5/A6): PASS (cases exist, proven with model and stubs). `over8-{9..15,16,24,32}-alone`:
   exit 1..127, message naming object/planes, no PNG at all.
3. Faulty chains: PASS with one interpretation to state. The format has NO next pointer (research finding 3: the
   chain is walked by the count, next_res is a marker 1/0). A "cyclic chain" therefore cannot loop in a count-driven
   reader. Cases: next_res pointing to itself / the other entry with count too large for the file
   (`fault-cycle-self-count2`, `fault-cycle-two-count3`) assert non-zero exit, message, no signal, no hang (10 s);
   the same pointers with a consistent count (`fault-cycle-self-count1`, `fault-cycle-two-count2`) are "safe"
   (no signal, no hang, exact PNG if any), because a reader that follows the count legitimately exports them.
   Next pointer past the file end, 0xFFFFFFFF, 0x7FFFFFFF, 0x80000000 (negative/huge) in both variants;
   huge counts (0xFFFFFFFF, 0x7FFFFFFF, 0x10000, one too many); colour table offset 0x7FFFFFFF, 0xFFFFFFF0,
   past end, at EOF, 0, -1; rsh_rssize past end / 0 / 0xFFFF; ob_spec index outside the table; planes 0; icon
   size overflow (65535x65535, 32768x32768, 2064x16, 16x65535, 65535x16, 0x4, 16x0, 16x2049, 2049x16); size cap
   exceeded with data present (2064x1, 16x2049); truncation of a 4+8 plane chain with selected images at 16
   named positions. Report to the owner: T-0009 criterion 3 and T-0010 criterion 2 assume a pointer chain; the
   research says count-driven. If the owner wants a cycle to be an error even with a consistent count, the
   spec must say so.
4. Expected PNGs are grids written by the generator and compared with `tests/pngcmp.py` (exact, alpha counted): PASS.
5. Cases fail against stub binaries: PASS, shown by the selftest (output below).
6. Multi-depth chain: PASS (case structure). `valid-chain-1-4-8`: three PNGs `cic_1_cicon_{1,4,8}bit.png`, total
   count asserted by exact name-set equality; `valid-chain-mixed-objects`, `valid-two-cicons` (names with object index).
7. Selected variants: PASS. `valid-planes-N-sel` (distinct selected data and mask), `valid-planes-5-sel-samemask`
   (selected data, mask slot = normal mask, header sel_mask long 0: _sel uses the normal mask), `valid-planes-3-nosel`
   (no _sel file, empty stderr, exit 0), mixed chain (1 or 2 PNGs per entry). Assumption: an entry "without a
   selected mask" is modelled as sel_mask long 0 with the normal mask bytes in the slot (the format has no
   other way: bytes of the selected mask always follow when sel_data != 0); the case where the long is 0 but the
   bytes differ is NOT asserted (ambiguous).
8. More than 8 planes: PASS (case structure). `over8-N-alone`, `over8-N-in-chain` (chain 4, N, 8 planes between two mono
   icons, N with and without a selected image of filler bytes): exit non-zero, message that names object or
   planes, exact set of PNGs = the 4 and 8 plane entries (normal and _sel) and both mono icons, no PNG for entry N;
   `over8-{9,16,32}-size-outside`: entry size outside the file, whole G_CICON skipped (mono icon still exported).
   The message check is loose (the regex needs the object index or the plane count as a number): the spec does
   not fix a wording.
A7/A8. Palettes: PASS. Every valid case runs four times (no option, `--pal gem`, `--pal nvdi`, `-p nvdi`); expected grid
   per palette; default = gem; same names for both. Selftest proves: planes 3..8 grids differ between gem and nvdi
   (pens 5,7,8..15 in 0-15; 8 planes use >= 1 differing pen in 0-15 and >= 12 in 16-255 under both mapping rules);
   `valid-control-equal-pens` (pixels 0,1,2,3,4,255, pens equal in both palettes) gives equal grids. The option's argument
   errors are not here (T-0028).

## Selftest results (`python3 -I tests/test_cicon.py --selftest`, last line "selftest passed", 87 PASS, 0 FAIL)

- Oracle sound: dump equals the confirmed note table, rounding exact, 249/7 pens; mapping literals of the
  research (4 planes pens 0,2,3,6,4,7,5,8,9,10,11,14,12,15,13,1); contested pixels raise; both switches change the output.
- Model product (own reader of the bytes) passes all 150 runs of 99 cases: generator, grids and judge agree.
- Mutants of the oracle side, each caught (failing runs in brackets): plane-order (66), plane-layout (66), palette (58),
  ignore-pal option (24), no-sel (62), name `cicon_N` without `bit` (70), pen off-by-one (70), sel-normal-mask (58),
  sel-normal-data (62), mask-inverted (70), alpha-opaque (70), over8-exported (20), exit0 on defects (25), silent
  stderr (25), first-entry-only (22), mono-part exported (70), index-off (73); a product using the other pen mapping
  is caught (26 failing runs), a product using the other plane layout is caught (66).
- Stubs: `exit0`, `segv`, `not-exported-exit1`, `not-exported-exit0`, `exit-139`, `sanitizer-text`, `png-then-fail`: every valid and
  defect case fails (132 of 132 runs; "safe" cases accept exit 0 and no PNG by definition); `silent-fail` and `msg-fail`: every valid
  case fails; `hang`: failed by the 10 s timeout.
- "Not exported yet" is a FAIL, never PENDING or SKIPPED (T-0011 clarifications), also for the defect cases, so a fault
  case cannot pass only because nothing is exported.

## Product run (expected FAIL until T-0010 and T-0011)

`python3 -I tests/test_cicon.py` and `--san`: "0 pass, 150 fail", every failure "G_CICON reported as not exported yet"; no crash,
no signal, no hang. `scripts/check.sh`: stages `cicon` and `ciconsan` FAIL, `ciconself` PASS; all others as before; `realfiles` FAILs
as before (not caused by this ticket, real colour icons are not exported).
This ticket's checks are the tool; the product is expected to turn the stages green with T-0010/T-0011
(their criteria name this generator).

## Not covered here (reported)

- PNG_LIMIT / MAX_PIXELS cuts inside a chain: T-0024 / T-0011 criterion 9.
- `--pal` argument errors: T-0028. Real-file references (`rsrc/`): T-0016; the pen mapping is confirmed there.
- Atari 8.3 shortened names: the cases use host names (`cic_1_cicon_4bit.png`).

Verdict: PASS for the built tool (criteria 1-8, A7, A8). Audit required: the ticket stays `accepted`, not closed.
