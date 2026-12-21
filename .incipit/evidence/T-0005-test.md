# T-0005 test evidence (tester, build order)

State tested: HEAD 7635320 plus working tree (tests/test_broken.py, tests/rscgen_broken.py, scripts/check.sh edited; src/ was being changed by the implementer: icon export present, G_IMAGE export not yet). Date 2026-12-22.
Note: my in-progress tests/test_broken.py and tests/rscgen_broken.py were swept into commit 8a950a3 / 91af1ba (T-0002) by the other tester's task_commit; no content was lost, later edits are committed here.

## Commands and observed output

### python3 -I tests/test_broken.py  (plain build/rsc2png)
```
rsc2png: 440 pass, 0 fail, 10 pending (of 450 cases)
  pending: control-valid-file, bitblk-wb-0, bitblk-hl-0, bitblk-wb-0xFFFF, bitblk-hl-0xFFFF, bitblk-wb-hl-0xFFFF, bitblk-wb-0x4000-data-past-end, bitblk-data-off-past-end ...
10 case(s) pending: the product does not detect the damage yet
exit=77
```
### python3 -I tests/test_broken.py --san  (build/rsc2png-san)
```
rsc2png-san: 440 pass, 0 fail, 10 pending (of 450 cases)
  pending: control-valid-file, bitblk-wb-0, bitblk-hl-0, bitblk-wb-0xFFFF, bitblk-hl-0xFFFF, bitblk-wb-hl-0xFFFF, bitblk-wb-0x4000-data-past-end, bitblk-data-off-past-end ...
10 case(s) pending: the product does not detect the damage yet
exit=77
```
### python3 -I tests/test_broken.py --list | head -5; count
```
control-valid-file                       control  valid file is exported
hdr-off-object-past-end                  reject   header offset beyond end
hdr-off-tedinfo-past-end                 reject   header offset beyond end
hdr-off-iconblk-past-end                 reject   header offset beyond end
hdr-off-bitblk-past-end                  reject   header offset beyond end
450
```
### python3 -I tests/test_broken.py --selftest (stub binaries)
```
PASS  selftest: case names are unique
PASS  selftest: every case has a mode
PASS  selftest: generator is deterministic
PASS  selftest: every broken file differs from the valid file
PASS  selftest: docstring covers every case
PASS  selftest: docstring names no case that does not exist
  ... 30 more failures
exit0: 32 pass, 35 fail, 0 pending (of 67 cases)
PASS  selftest: stub exit0 makes the suite fail
PASS  selftest: stub exit0 gives a FAIL (not only pending)
  ... 62 more failures
segv: 0 pass, 67 fail, 0 pending (of 67 cases)
PASS  selftest: stub segv makes the suite fail
PASS  selftest: stub segv gives a FAIL (not only pending)
always-fail-with-message: 65 pass, 2 fail, 0 pending (of 67 cases)
PASS  selftest: stub always-fail-with-message makes the suite fail
PASS  selftest: stub always-fail-with-message gives a FAIL (not only pending)
  ... 62 more failures
silent-fail: 0 pass, 67 fail, 0 pending (of 67 cases)
PASS  selftest: stub silent-fail makes the suite fail
PASS  selftest: stub silent-fail gives a FAIL (not only pending)
  ... 62 more failures
png-then-fail: 0 pass, 67 fail, 0 pending (of 67 cases)
PASS  selftest: stub png-then-fail makes the suite fail
PASS  selftest: stub png-then-fail gives a FAIL (not only pending)
skips-everything: 32 pass, 0 fail, 35 pending (of 67 cases)
  pending: control-valid-file, hdr-off-imdata-past-end, hdr-off-object-straddles-eof, hdr-count-nbb-0xFFFF, obj-spec-icon-straddles-eof, icon-mask-off-0xFFFFFFFF, bitblk-hl-0xFFFF, trunc-006 ...
PASS  selftest: stub skips-everything makes the suite fail
PASS  selftest: stub hang is failed by the timeout
  ... 62 more failures
exit-139: 0 pass, 67 fail, 0 pending (of 67 cases)
PASS  selftest: stub exit-139 makes the suite fail
PASS  selftest: stub exit-139 gives a FAIL (not only pending)
  ... 62 more failures
sanitizer-text: 0 pass, 67 fail, 0 pending (of 67 cases)
PASS  selftest: stub sanitizer-text makes the suite fail
PASS  selftest: stub sanitizer-text gives a FAIL (not only pending)
selftest passed
```

## Per criterion

1. Corrupted field classes, deterministic: PASS. `--list` gives 450 cases: every RSHDR offset (object, tedinfo, iconblk, bitblk, frstr, string, imdata, frimg, trindex: `hdr-off-*-past-end`), counts (nobs, ntree, nted, nib, nbb, nimages), object ob_spec (icon and image), icon width/height/data/mask offsets, bitblk wb/hl/data offset, truncation at every length 0..183, odd size, overlapping tables, 200 seeded fuzz cases. Fixed seed 0x52534332 (FUZZ_SEED in tests/rscgen_broken.py, named in the docstring); selftest checks the generator is byte-identical on two runs and that every broken file differs from the valid file.
2. Each case asserts exit 1..127, non-empty stderr, no PNG (searched recursively in the work directory), no sanitizer text, 10 s timeout: PASS. Implemented in `judge()`; shown to bite by the stubs below (signal, exit 139, silent failure, PNG written, hang, sanitizer text).
3. Sanitizer run via option: PASS. `--san` runs build/rsc2png-san (output above: 440 pass, 0 fail, 10 pending); `--binary PATH` runs any binary.
4. Fails against stubs: PASS. exit0 stub: 35 of 67 sampled cases FAIL; SIGSEGV stub (`kill -SEGV $$`, Python returncode -11): 67 of 67 FAIL; also exit-139, silent-fail, png-then-fail, sanitizer-text, hang (timeout) all FAIL; an always-fail-with-message stub fails the control case; a stub that skips everything with "not exported yet" and exit 0 gives no PASS on reject cases (pending).
5. Docstring lists each case and its aspect: PASS. Selftest expands the brace groups and checks both directions (every case named, no named case missing).

## Open item (not a defect of the tool)

Against the current product, 10 cases are PENDING and the runner exits 77 (SKIPPED in scripts/check.sh): the control case and the 9 bitblk cases, because G_IMAGE export is not implemented yet ("object 2: type 23 is not exported yet, skipped", exit 0). PENDING is deliberately not PASS. Once the image export exists they become PASS or FAIL without any test change. No case FAILs against the product: no crash, signal, hang or sanitizer report in 440 cases on both binaries.
scripts/check.sh gained stages `broken`, `brokensan`, `brokenself` (lines added after `test`); other stages' failures in that run (test, realfiles) come from product state in flux (G_IMAGE) and are not part of this ticket.
