# T-0010 test evidence (tester, verify)

Tested: commit ad44c91 (HEAD; implementer change is d735c22), tree clean except the ticket file.
Builds for the checks: `git archive HEAD` and `git archive d735c22~1` (parent) into scratch dirs, `make all san`
there; product under test = `cur/build/rsc2png-san` (ASan+UBSan, LeakSan on). Every run with timeout 10 s.
Driver: `.incipit/evidence/T-0010-driver.py BINARY SCRATCHDIR` (kept with the evidence, NOT in tests/; the
order said scratchpad but a write to the scratchpad was refused by the guard "tester writes only inside the
project", so the driver sits in the evidence dir). Expected listing computed from the generator
(`rscgen_cicon.entry_off`, `mono_len`), not from the product. A permanent parser test is NOT in tests/:
recommendation to the owner/architect, a separate tester ticket for a permanent `--list-objects` parser test
(the cicon/ciconsan stages cannot test the parser until T-0011 exports).

## Driver result: 111 cases, 0 FAIL (cur, san binary)
Cases: planes 1..8 x {distinct sel, sel with sel_mask long 0, no sel} (24); widths 1,8,15,16,17,31,32,33,100 (9);
chain 1/4/8 (3 entries, depths 1,4,8, extents exact); mixed chain 1,2,4,8 + mono icon + second G_CICON (sel flags
[yes,no,yes,yes], sel mask of the samemask entry == normal mask offset); 2048x1 and 16x2048; planes 0,9..15,16,24,32
alone and as middle entry of chain 4/N/8 (22 cases: message names "object 1"/"entry N", exit 1, other entries listed
and valid, extents as the generator's); entry size outside the file (planes 16/32 with cut data, planes field
65535/40000/32768: whole object skipped, exit 1); truncation of a two-entry file at EVERY byte position (no crash,
no sanitizer text; every cut inside the record area gives exit != 0 plus message); entry counts 255, 256 (parse), 257,
300 (object skipped with message); table faults (ext table offset 0x7FFFFFFF, 0xFFFFFFF0, 0, 0xFFFFFFFF, past end,
eof; rssize past end/0/0xFFFF; unterminated table; vrsn without bit 2; ob_spec index 1,2,5,0x7FFFFFFF,0xFFFFFFFF);
size 0x4, 16x0, 0x0, 2049x4, 16x2049, 65535x65535, 32768x32768, 65535x16; count 0xFFFFFFFF, 0x7FFFFFFF, 0x10000, 2,
1000 (file holds 1); count 0 (parses, 0 entries); cycles (self, two-entry) with a consistent count (parses, rc 0)
and with count too large / 0x10000 / 0xFFFFFFFF (error, no hang).
Mutation proof: removing the selected-mask fallback fails 20 cases; data offset +1 fails 63; accepting 9..16 planes
as valid fails 17. The driver detects wrong parsers.

## Criteria
1. Valid chains, expected count/planes/extents: PASS (driver, 24+9+chain+size cases exact match with the generator's offsets).
2. Cycles (self, two-entry): PASS. NOTE the product does not follow next_res at all; the walk is by the count long, each step
   moves >= 22 bytes. Count larger than file: error "object 1: entry N: entry header lies outside the file" in < 1 s; consistent
   count parses. No hang (driver total 3 s).
3. Beyond file end / overflow: PASS (truncation at every position, table faults, sizes, counts, planes field 65535): message
   with object (and entry), exit 1, no sanitizer finding.
4. Planes 9..15, 16, 24, 32 and 0 (A5): PASS as entry defect, message, exit 1, other entries kept; entry size outside file ->
   whole object skipped (matches SPEC section 5 and A5).
5. No struct overlay: PASS. `grep` of src/cicon.c for struct casts, memcpy, packed: none; all reads use rsc_be16/rsc_be32,
   rsc_range_ok (rsc.h). Arithmetic: every product/sum goes through mul_ok/add_ok/rsc_range_ok. Largest reachable values:
   mono plane m = ((w+15)/16)*2*h: head accepts w,h up to 65535 before the cap check: 8192*65535 = 536,862,720 (fits uint32);
   with caps (2048x2048) m = 524,288; entry size with 8 planes and sel = 2*(8+1)*524,288 + 22 = 9,437,206; unvalidated
   planes up to 65535: pb = 65535*536,862,720 = 3.5e13 exceeds uint32 and size_t on 32 bit, but mul_ok detects it (tested: 65535x65535,
   planes field 65535, pass). Entry loop bounded by 22 bytes/step and by file size; entry array bounded by the cap 256.
6. Builds: PASS. gcc and clang `-std=c99 -Wall -Wextra -Wpedantic -Werror` cicon.c and main.c clean; m68k-atari-mint-gcc
   `-std=c99 -Wall -Wextra -Werror -I/usr/m68k-atari-mint/include -c` cicon.c and main.c clean; cppcheck (lint.sh options) exit 0, no
   "Limiting analysis of branches"; gcc -fanalyzer and clang --analyze clean. scripts/check.sh: summary 15 passed, 0 skipped, 3 failed.
   Failing stages: cicon (150 failed), ciconsan (150 failed), realfiles. All three are independent of this ticket's change:
   cicon/ciconsan: still 150 failures all of the kind "not exported yet" (export is T-0011; the output shows 6 sample lines plus "... 144 more
   failures", and 150 of 150 runs fail, same as before the ticket). realfiles: output byte-identical with the parent commit's
   product (checked: `check_real.py` run in a git-archive copy of d735c22~1 with rsrc symlinked, diff empty, 14 FAIL both).
   Cause found: (a) colour icon files (icons/big, colortos, small: 388/103/387 PNG expected) and thing0/1/2/5/14 (expected 100, got 96)
   fail because G_CICON is not exported until T-0011; (b) the six rsrc/thgtxt/*.rsc files (no exportable object) fail because
   tests/check_real.py requires exit 0, while SPEC section 5 requires message + non-zero exit for such files (product exits 1,
   message "no exportable images or icons found"). (b) is a defect in the tester's own check_real.py (want 0 PNG must expect exit 1), to
   be fixed by a tester ticket; not a defect of this ticket. build, lint, selftest, be-env, cross, pngout, test, reader, icon, iconmore,
   freeimage, broken, brokensan, brokenself, ciconself all PASS.
   Reading of criterion 6 "check.sh runs clean": the stages that belong to the parser (build, lint, cross) are clean; the three red
   stages are caused by T-0011 (not yet implemented) and by the check_real bug. Flagged for the auditor/owner.
7. Chain entries exposed in order with depths: PASS (chain-1-4-8: three entries, planes 1,4,8, extents exact).
8. Selected image: PASS. Mixed chain (sel yes/no/yes/yes) lists "sel none" or sel data/mask extents; fallback when sel_mask long is 0
   (mask extent = normal mask) shown; truncated sel parts give object skip + message + exit 1; entries without sel parse without message.

## Real files (san binary, --list-objects, rc and stderr)
| file | rc | G_CICON | entries | planes histogram | defects | skips |
|---|---|---|---|---|---|---|
| icons/colortos/icons.rsc | 0 | 71 | 72 | 1:1, 4:71 | 0 | 0 |
| icons/big/icons.rsc | 0 | 388 | 776 | 4:388, 8:388 | 0 | 0 |
| icons/small/icons.rsc | 0 | 387 | 774 | 4:387, 8:387 | 0 | 0 |
| thing/thing0,1,2,5,14.rsc | 0 | 4 each | 8 each | 4:4, 8:4 | 0 | 0 |
| all other 24 rsc (thing.rsc, thingbw*, thgfnd*, thgicn*, b&w, STMID) | 0 (thgtxt*: 1, "no exportable", same as parent) | 0 | 0 | - | 0 | 0 |
No sanitizer text anywhere. colortos object 1: `cicon 32x32 entries 1`, entry 1 planes 4, data 7068+512 (= 7046+22, as the
research note) mask 7580+128, sel data 7708+512, sel mask 7580+128 (fallback to the normal mask: the real file names no selected mask).
The last extent of colortos ends at 90850 = file size, big at 1159404, small at 1093746 = file sizes, thing0 at 115922 (file 117970, a
non-icon tail). No real file triggers a defect or a skip: the parser and the note agree. All real widths are multiples of 16
(16,32,48,64,240).

## Export mode unchanged (cur vs parent d735c22~1, release binaries)
thingbw5.rsc: 103 files (100 PNG + out/err/rc), all bytes, stderr, exit identical; generator mono file (3 objects): identical,
exit 0; thing0.rsc (with G_CICON): PNGs, stderr ("not exported yet" notes) and exit 0 identical; `--help` and `--version` byte-identical;
`--list-objects` output identical for thingbw5, mono generator file and b&w/icons.rsc.

## Open choices of the implementer, for the owner
- Entry cap CICON_MAX_ENTRIES = 256 (implementer's own, not in SPEC): 256 parses, 257 skips the object with message, exit 1.
  Real files have 1 or 2 entries. Recommendation: acceptable; owner may want it in SPEC.
- Selected mask fallback: sel_mask long == 0 means the normal mask extent (matches SPEC section 5 "otherwise the normal mask");
  real colortos shows it is needed.
- Mono size formula ((w+15)/16)*2*h (SPEC G_ICON rule) vs research note (w/16)*2*h or w/8*h: identical when w is a multiple of 16
  (all generator default and real widths); they differ for w not a multiple of 16 (e.g. w=8: 2 bytes vs 1 byte per row; w=24: 4 vs 3).
  The generator and SPEC use the ceiling; fine for AC but real files with such widths do not exist in rsrc/ (unconfirmed for outside files).
- Table/extension faults (no vrsn bit 2, extension or table outside the file, unterminated table, index outside) are object-level
  skips of each G_CICON (message names the object, exit 1, other objects exported). SPEC section 5: a table "the reader needs"
  truncated/inconsistent/outside the file is file-level (whole file rejected, no PNG). Whether the colour icon table counts as such a
  table is not stated explicitly; the implementer's choice is defensible (mono objects stay exportable) but is an owner decision.
  Minor: after a broken record the later records have no known start, so their objects get the message "ob_spec is not an index of the
  colour icon table", which is misleading (cosmetic).

## Verdict: PASS (with the interpretation of criterion 6 flagged above). Ticket needs audit and security review before closing.
