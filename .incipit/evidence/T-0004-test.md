# T-0004 test evidence (tester)

Tested state: commit f6203f2 (HEAD, clean tree) plus new tests/test_reader.py (committed with this evidence).
Debug hook used: `RSC2PNG_LIST=1` (prints `objects: N`, then `index type` lines). Oracle: tests/count_objects.py.

## Summary of scripts/check.sh
build PASS, lint PASS, selftest PASS, be-env PASS, test FAIL (2 failed), realfiles FAIL.
- `test` failures: only "AC-1 rsc2png / rsc2png-san: one PNG for one G_ICON: exit 1, 0 png" (PNG export, later tickets). The AC-6 truncation cases (0, 10, 36, 69 bytes) and AC-7/AC-8 all PASS on both binaries. None of the 2 failures belongs to T-0004.
- `realfiles` failure: "rsrc/thing/thingbw5.rsc: expected 100 png, got 0 (exit 1)": missing PNG output, not T-0004. (Reading and listing of that file is verified below.)

## Criteria

1. Header fields range-checked, message names the field, non-zero exit: PASS.
   Inspection of src/rsc.c: `range_ok` is overflow-safe (count > ULONG_MAX/unit test, then `bytes > size - off`); `validate_header` checks object, tedinfo, iconblk, bitblk, trindex, frimg (offset+count*unit), frstr, string, imdata (offset <= size), file size (>= 36 bytes). Fields are 16-bit, counts used as unsigned long.
   Run (tests/test_reader.py, both binaries): each of rsh_object, rsh_tedinfo, rsh_iconblk, rsh_bitblk, rsh_frstr, rsh_string, rsh_imdata, rsh_frimg, rsh_trindex set to 0xFFF0, and each count rsh_nobs/ntree/nted/nib/nbb/nimages set to 65535: exit 1, stderr names the field, no sanitizer report. Also offset 0xFFFF + nobs 0xFFFF, ob_spec 0xFFFFFFF0 and an ob_spec structure straddling EOF: clean message, exit 1. All 120 checks pass (60 per binary).
   Remark (not a failure): ob_spec chains inside ICONBLK/BITBLK (mask/data pointers) are not checked here; they belong to the decoding tickets.
2. Byte accessors only: PASS.
   Inspection: rsc_be16/rsc_be32 in src/rsc.h are byte shifts; grep for pointer casts to short/int/long/struct in src/*.c, src/*.h finds none; the file buffer is `unsigned char *`.
   UBSan: built `gcc -fsanitize=alignment,undefined -fno-sanitize-recover=all` and ran it with RSC2PNG_LIST=1 over all 29 rsrc/*/*.rsc: 0 reports. The san binary of check.sh (ASan+UBSan, includes alignment) also passes every test_reader.py case.
3. Zero exportable objects -> message, non-zero exit: PASS.
   test_reader.py: nobs=0, header-only (36 bytes), and a file whose only object is a G_BOX (no image/icon): each exit 1 with message "no exportable images or icons found" (both binaries). The real object-less files rsrc/thgtxt/*.rsc (oracle count 0) also exit 1. (rscgen.py has no object-less generator; the variants were derived from the generator file by patching the header.)
4. Truncated/zero-length/header-only/oversized counts, clean within 10 s under ASan/UBSan: PASS.
   test_reader.py: every truncation length 0..137 of the synthetic file on both binaries: exit 0 or 1, no crash, no hang (10 s timeout), no sanitizer output; lengths 0, 1, 10, 35 exit 1 with message; an all-0xFF 4096-byte file and 300 random byte mutations of the valid file per binary: no crash/hang/sanitizer output. Existing run_tests.py truncation cases pass (see above).
5. Valid files accepted, count equals expected: PASS.
   Synthetic mono icon: `objects: 1`, equals oracle (1). All rsrc/**/*.rsc, both binaries: product `objects:` equals tests/count_objects.py total for every file with a non-zero count (56 comparisons, 0 mismatches), and the object-less files are rejected.
6. Allocation bounded by file length, documented: PASS.
   Inspection: read_file malloc is the real file size, capped by RSC_MAX_FILE (64 MiB), commented; items array is nobs*sizeof(item) with nobs <= size/24 guaranteed by the object table range check, comment at the site. No other allocation from file data.
7. Warning-free gcc, clang, m68k; check.sh/lint clean: PASS (within T-0004's scope).
   `make` (gcc -std=c99 -Wall -Wextra -Wpedantic -Werror) builds both binaries; clang with the same flags builds; `m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror -c` compiles src/rsc.c and src/main.c without warnings (that old cross gcc does not know -Wpedantic, so it was omitted for the cross compiler only). lint stage PASS. check.sh is not fully clean only because of the PNG-output failures of later tickets named above.

## Test proves it can fail
A copy of the source with the table range check disabled (`if (0)` in check_table) was built with ASan/UBSan and run through the same test_reader.py: 16 FAIL (heap-buffer-overflow in rsc_be16 for header-only file, truncations 36.., rsh_object out of range, ...). The real binary: 120 PASS, 0 FAIL.

## Reproduce
`scripts/check.sh`; `python3 -I tests/test_reader.py` (not yet wired into check.sh; check.sh edits are outside tester paths, recommend adding it as a stage).

## Not run
Hatari/EmuTOS run of the reader (belongs to AC-5 of the project, later tickets).
