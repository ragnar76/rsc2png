# T-0007 test evidence (tester, verify)

State tested: commit 8a15681 (implementer work d06cc47, P-0006 applied in c9e4a34) plus my uncommitted
test changes in tests/ (committed with this evidence): tests/rscgen_broken.py, tests/test_broken.py,
tests/test_icon_more.py. No file in src/ was touched by me. Binaries: build/rsc2png (release),
build/rsc2png-san (ASan+UBSan), rebuilt by scripts/check.sh.

Precondition: SPEC.md section 5 contains 'Error classes and exit code' (P-0006 applied): present, checked first.

## Test changes for A9 (a)-(f)

- rscgen_broken.py: every case is now (name, aspect, mode, bytes, defect). Modes: `reject` (file-level, no PNG at
  all), `object` (object-level; `defect` = list of (index, type) whose `case_<i>_<type>.png` must be absent), `safe`, `control`.
- test_broken.py judge(): object cases need exit 1..127, non-empty stderr, no timeout/signal/sanitizer text, and the
  defective object's file absent; other PNGs allowed. Safe cases now allow PNGs with any exit (partial export,
  no defective object is named). File-level cases unchanged (no PNG anywhere). Control case unchanged (exit 0, 2 PNG).
  Name check is for the host run only (stem "case", names not shortened); documented in the docstring.
- Self-test (`--selftest`) gained: mutant `writes-defective-png` (writes both PNGs, exit 1) FAILs all 52 object cases;
  mutants `valid-only-exit0` and `valid-only-exit0-silent-skip` (valid PNGs only, exit 0) FAIL all 52 object cases;
  `skips-image-writes-icon` / `skips-icon-writes-image` (correct partial export of one object) PASS exactly where the
  other object is the defective one and FAIL otherwise; a partial export FAILs all 184 file-level cases. All PASS.
- test_icon_more.py: 'mixed file' fixed (valid mixed file: 3 exact PNGs, exit 0; defective variants below); new
  `partial_check` and `cap_cases`.

## Per criterion

1. G_IMAGE pixel-exact, width not a multiple of 16 (AC-2): `python3 -I tests/run_tests.py` lines
   "G_IMAGE 20 px wide (bi_wb 4): pixel-exact incl. alpha" PASS on rsc2png and rsc2png-san. PASS.
2. Range checks, zero and oversize dimensions: tests/test_broken.py bitblk-* cases (9, see 8) and test_icon_more.py
   partial cases (hl 0, wb 0, pdata past end, 0xFFFFFFFF, hl 2049, wb 0xFFFF): message "image object 2: ...", exit 1,
   no PNG for it. PASS (release and sanitizer).
3. PNG count equals object count: run_tests.py "G_IMAGE 20 px wide: PNG count equals object count" PASS; mixed file
   (icon, image, icon) gives t_1_icon, t_2_image, t_3_icon pixel-exact; real files rsrc/thgfnd*, thgicn*, thingbw* count
   PASS in check_real.py (20 PASS lines). The 4 free-image counting cases of run_tests.py FAIL: they belong to T-0013
   (free images), not to a G_IMAGE object. PASS for T-0007's scope.
4. Warnings, sanitizers, check.sh: gcc and clang `-std=c99 -Wall -Wextra -Wpedantic -Werror` build warning-free
   (also clang ASan/UBSan build; test_broken passes 450/450 on it). `scripts/check.sh`: build, lint, selftest, be-env,
   pngout, reader, icon, iconmore, broken, brokensan, brokenself PASS. NOT clean, by later tickets only:
   - `test`: 4 failures, all "free image ... gives 1 additional PNG" (run_tests.py AC-1 free-image cases, release and
     san): T-0013.
   - `realfiles`: tests/check_real.py. The log line the implementer saw ("expected 100 png, got 100 (exit 0)",
     thingbw5) is a PASS line: check.sh prints the LAST line of the log, not the failing one. The real failures (13):
     rsrc/icons/big/icons.rsc (388 expected, 0 written), rsrc/icons/small/icons.rsc (387, 0), rsrc/icons/colortos/icons.rsc
     (103, 32), rsrc/thing/thing{0,1,2,5,14}.rsc (100 expected, 96 written, 4 G_CICON skipped "type 33 is not exported
     yet"): colour icons, T-0011; and rsrc/thgtxt/thgtxt{,0,1,2,5,14}.rsc (0 expected, 0 written, exit 1 because
     tests/check_real.py demands exit 0, but SPEC section 5 requires exit non-zero for a file without exportable
     object): expectation of check_real.py, T-0015. None is a G_IMAGE or G_ICON defect; every G_IMAGE and G_ICON of
     the real files is written (counts match except the cicons).
   Judged on that basis (handover): criterion 4 PASS for T-0007; check.sh as a whole is not exit 0 until T-0011,
   T-0013, T-0015. See note for the lead.
5. Security (read against src/image.c and src/rsc.c): BITBLK 14 bytes checked with rsc_range_ok(size, spec, 1,
   RSC_BITBLK_SIZE) before reading; wb or h 0 rejected; cap 2048 per side (wb*8 compared) before malloc of w*h*4 (at
   most 16 MiB); data extent rsc_range_ok(size, pdata, stride*h, 1) with unsigned long and the division overflow guard
   in rsc_range_ok; fields read byte-wise. Behaviour: bitblk-data-off-0xFFFFFFFF, straddles-eof, 0xFFFF sizes PASS
   under ASan/UBSan. PASS.
6. Shared policy: src/image.c and src/icon.c both call png_out_join (src/outname.c); `grep RSC2PNG_LIST src` finds
   nothing (hook removed); policy cases in tests/test_icon.py / test_icon_more.py (symlink, existing file, hook) PASS
   on both binaries. PASS.
7. Pixel size rule: run_tests.py case with ob_width 20 and bi_wb 4 gives 32 px wide PNG, pixel-exact. PASS.
8. Classification of the 9 bitblk cases (SPEC section 5 'Error classes and exit code': object-level = "has width or
   height 0, exceeds the size cap (2048), has data ... lying outside the file"; the object table and BITBLK table are
   intact in each case, so none is file-level; AC-6 'object-level defect skips only that object'). All 9 must be
   rejected AS AN OBJECT (message, exit non-zero, no `case_2_image.png`); "must not reject the file as a whole" is not
   required nor forbidden. Defective object = index 2, type image.
   - bitblk-wb-0: object-level (width 0)
   - bitblk-hl-0: object-level (height 0)
   - bitblk-wb-0xFFFF: object-level (width 524280 px > 2048)
   - bitblk-hl-0xFFFF: object-level (height > 2048)
   - bitblk-wb-hl-0xFFFF: object-level (both over the cap, memory bomb)
   - bitblk-wb-0x4000-data-past-end: object-level (131072 px over the cap, data past end)
   - bitblk-data-off-past-end: object-level (data outside file)
   - bitblk-data-off-0xFFFFFFFF: object-level (data outside, 32-bit wrap)
   - bitblk-data-off-straddles-eof: object-level (data starts inside, ends past EOF)
   Safe cases (may be accepted or rejected, no crash): bitblk-wb-odd-3 (spec gap: odd bi_wb is not specified beyond
   "even row width"; reported, not decided), bitblk-data-off-into-header.
   Other classifications changed in tests/: icon-* (reject cases, 16, plus obj-spec-icon-{far-outside,0x7FFFFFFF,
   straddles-eof}) -> object-level (1, icon); obj-spec-image-* -> object-level (2, image) (judgement: ob_spec
   structure outside the file is "that object's data lies outside the file", the object table itself is fine);
   trunc-160..175 object-level, both objects named (mask and data cut), trunc-176..183 object-level (2, image) (only
   the image data cut); trunc-000..159, empty-file, all hdr-* cases stay file-level (RSHDR or table cut/outside).
   No case was misclassified in the sense of "must reject / must not reject"; the only correction is the harness rule
   (file-level vs object-level). Spec gap, not decided: none blocking.
   Result: `python3 -I tests/test_broken.py` and `--san`: 450 pass, 0 fail, 0 pending each. PASS.
9. The 10 formerly PENDING cases (control + 9 bitblk): all PASS, none PENDING, release and sanitizer
   (450/450, "0 pending"). The product no longer prints 'not exported yet' for G_IMAGE (only for type 33). PASS.
10. Partial export, 2048 cap, on release and sanitizer (python3 -I tests/test_icon_more.py: "all passed", 50 T-0007 checks over both binaries)
   checks per run set):
   - mixed (icon, image, icon) with defective G_IMAGE (6 variants), with defective first or second G_ICON (6 variants),
     icon + image base file in both directions and both defective: exit 1, message "image|icon object N: ...", no PNG
     for the defective object, the other PNGs present and pixel-exact, exact file count. PASS.
   - 2048 x 2048 G_ICON and G_IMAGE (hand-built file, 16 MiB RGBA): exit 0, empty stderr, 2048x2048 PNG byte-exact. PASS.
   - complete icon 2049x1, 1x2049, 2049x2049 and image 2064x1 (wb 258), 16x2049, 2064x2049: exit 1, message names
     object 1 and 2048, no PNG. PASS.
   - Mutation proof: with a wrapper that deletes t_1_icon.png after the run, 20 checks FAIL; with a wrapper that
     creates the defective t_2_image.png, 33 checks FAIL. test_broken mutants as above. PASS.
   - test_broken.py PASS 450/450 on release and sanitizer. PASS.

## Observations for the lead (not criteria of T-0007)

- A file whose only exportable objects are G_CICON (rsrc/icons/big, small) currently writes 0 PNG and exits 0 with
  "type 33 is not exported yet, skipped" per object; SPEC section 5 says exit 0 only if no defect and at least one PNG
  written, and "an .rsc file without any exportable object gives a message and non-zero exit". Provisional until T-0011;
  check_real.py for thing0 etc. (exit 0, 96 of 100) likewise. Suggest T-0011 covers it.
- tests/test_broken.py name checks are not valid for the Atari run (name shortening); the be/ run does not use them.

Verdict: PASS (criterion 4 judged on the stated basis).
