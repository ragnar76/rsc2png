# T-0014 test evidence (tester, build order)

Tested state: HEAD 1f9e6a7 plus uncommitted working tree (tests/count_objects.py, tests/check_real.py, docs/test-plan.md); committed with this evidence.

## Criteria

1. PASS. `python3 -I tests/count_objects.py` prints per file: icons, images, chainent (valid cicon chain entries), sel (selected images), free, unexp (unexportable entries), dupdep (duplicate-depth entries, reported only, not subtracted), TOTAL = icons+images+chainent+sel+free. See table below.
2. PASS. `python3 -I tests/count_objects.py --selftest`: 25 cases, 0 failed. Hand-known totals: T-0002 one icon = 1 (rscgen.mono_icon_rsc); T-0009 mixed_three = 3, odd_width_image = 1, free_image_only = 1, image + free image = 2, object-less = 0; free image whose BITBLK is a G_IMAGE object's = counted once (object); two free-table entries with the same BITBLK offset = 1; chain 1,4,8 without sel = 3; mixed chain (1 sel, 4, 8 sel) + mono icon = 6 (1 icon + 3 entries + 2 sel); two cicons (2,3sel) and (1sel,5sel,7) + 2 icons = 10; single 8 plane with sel = 2; duplicate depth (4sel,4,8) = 4 with dupdep 1 (not subtracted); entries with planes 9 and 0 = unexportable 2, not counted (total 3 = 2 valid + 1 sel).
3. PASS. Cases in the same selftest: entry count larger than data (2 entries present, count 3), count 0xFFFFFFFF, count 257, G_CICON index out of range (spec 5 with 1 record), colour icon table offset outside file, extension array (rsh_rssize) outside file, table without -1 terminator, file shorter than header, object table outside file: each raises CountError with a clear message, none loops. Cyclic chain: next_res of each entry pointing at its own offset: terminates, counted by count (2 entries). The walk is by count and bounded by the file length; no pointer is followed.
4. PASS. All 34 files of rsrc/ counted, 0 errors (table below). Cross-check against the product (scripts/check.sh stage realfiles = tests/check_real.py, now using count_png): all 34 files PASS, PNG count of build/rsc2png equals the oracle.
5. PASS. docs/test-plan.md AC-1 row now reads as SPEC.md#3 AC-1 (chain entries per colour depth, plus selected images, free images additional); inspected by diff.
6. PASS. count_objects.py imports only os, struct, sys and, in the selftest only, the tests/ generators; no ref/ or legacy/ code, no product call (grep: no subprocess, no rsc2png, no --list-objects).

## Mutants of the counter (scratch copy, selftest run on each; all caught)

| mutant | selftest result |
|---|---|
| selected images not counted | 5 failed |
| invalid entry counted (planes 0..9 accepted) | 1 failed |
| free images ignored | 4 failed |
| duplicate free BITBLK offsets counted twice | 2 failed |
| free image equal to a G_IMAGE object's BITBLK counted again | 1 failed |
| duplicate-depth entries subtracted | 2 failed |
| CICON_MAX_ENTRIES check removed | 2 failed |

## Other changes and findings

- count_objects.count_objects() keeps its old meaning (type counter, used by test_broken, test_cicon, test_reader and others); the new oracle is count_png(). check_real.py now compares with count_png()["total"].
- check_real.py had a latent defect: for the 6 thgtxt files (no objects, expected 0 PNG) it demanded exit 0, but SPEC.md section 5 requires a message and non-zero exit. Fixed: expected 0 PNG requires non-zero exit and a message.
- scripts/check.sh full run: 18 passed, 0 skipped, 0 failed (check.sh unchanged).
- Difference to the product counts: none. Oracle gives big 780, small 778, colortos 118, thing0/1/2/5/14 104, as the product. icons/big and small have no G_ICON, all chain entries (776 and 774) are 1..8 planes, unexportable 0, duplicate-depth 0 in all 34 files.
- Largest total of a real file: rsrc/icons/big/icons.rsc = 780 PNGs (PNG_LIMIT 10000: about 12.8 times headroom). Sum over all 34 files: 3017.
- Free-image count of rsrc/ is 0 for every file; the real files never exercise free images or dedup (only synthetic cases do).

## Table (python3 -I tests/count_objects.py)

```
file                          icons images chainent    sel   free   unexp  dupdep  TOTAL
rsrc/icons/STMID/ICONS.RSC       56      0        0      0      0       0       0     56
rsrc/icons/b&w/icons.rsc         99      0        0      0      0       0       0     99
rsrc/icons/big/icons.rsc          0      0      776      4      0       0       0    780
rsrc/icons/colortos/icons.rsc     32      0       72     14      0       0       0    118
rsrc/icons/small/icons.rsc        0      0      774      4      0       0       0    778
rsrc/thgfnd/thgfnd.rsc            2      3        0      0      0       0       0      5
rsrc/thgfnd/thgfnd0.rsc           2      3        0      0      0       0       0      5
rsrc/thgfnd/thgfnd1.rsc           2      3        0      0      0       0       0      5
rsrc/thgfnd/thgfnd14.rsc          2      3        0      0      0       0       0      5
rsrc/thgfnd/thgfnd2.rsc           2      3        0      0      0       0       0      5
rsrc/thgfnd/thgfnd5.rsc           2      3        0      0      0       0       0      5
rsrc/thgicn/thgicn.rsc            3      3        0      0      0       0       0      6
rsrc/thgicn/thgicn0.rsc           3      3        0      0      0       0       0      6
rsrc/thgicn/thgicn1.rsc           3      3        0      0      0       0       0      6
rsrc/thgicn/thgicn14.rsc          3      3        0      0      0       0       0      6
rsrc/thgicn/thgicn2.rsc           3      3        0      0      0       0       0      6
rsrc/thgicn/thgicn5.rsc           3      3        0      0      0       0       0      6
rsrc/thgtxt/thgtxt.rsc            0      0        0      0      0       0       0      0
rsrc/thgtxt/thgtxt0.rsc           0      0        0      0      0       0       0      0
rsrc/thgtxt/thgtxt1.rsc           0      0        0      0      0       0       0      0
rsrc/thgtxt/thgtxt14.rsc          0      0        0      0      0       0       0      0
rsrc/thgtxt/thgtxt2.rsc           0      0        0      0      0       0       0      0
rsrc/thgtxt/thgtxt5.rsc           0      0        0      0      0       0       0      0
rsrc/thing/thing.rsc             98      2        0      0      0       0       0    100
rsrc/thing/thing0.rsc            94      2        8      0      0       0       0    104
rsrc/thing/thing1.rsc            94      2        8      0      0       0       0    104
rsrc/thing/thing14.rsc           94      2        8      0      0       0       0    104
rsrc/thing/thing2.rsc            94      2        8      0      0       0       0    104
rsrc/thing/thing5.rsc            94      2        8      0      0       0       0    104
rsrc/thing/thingbw0.rsc          98      2        0      0      0       0       0    100
rsrc/thing/thingbw1.rsc          98      2        0      0      0       0       0    100
rsrc/thing/thingbw14.rsc         98      2        0      0      0       0       0    100
rsrc/thing/thingbw2.rsc          98      2        0      0      0       0       0    100
rsrc/thing/thingbw5.rsc          98      2        0      0      0       0       0    100
files 34, errors 0, sum of totals 3017, largest rsrc/icons/big/icons.rsc = 780
```
