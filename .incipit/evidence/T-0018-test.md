# T-0018 evidence (tester, order build)

State tested: HEAD ca58f47 plus the uncommitted tester files (committed afterwards with task_commit):
tests/be/{product_run.py, mstart.c, be_open.c, gen_synth.py}, scripts/check.sh (stages be-pself, be-product),
docs/test-plan.md (two rows). No src/ or SPEC.md change. A1 applied: T-0012 not used, no 16/24/32 bit colour icons.

Machine: Hatari 2.6.1, EmuTOS 1.4 (etos512de.img), m68k-atari-mint-gcc 4.6.4, libpng16/libz in /usr/m68k-atari-mint. Every Atari result below comes from a real Hatari run of the cross-built product; nothing is faked.

## Design
- `product_run.py` cross-builds src/*.c twice: PLAIN (unmodified) and SHIM. Both `-std=c99 -Wall -Wextra -Werror`, linked with `-lpng -lz -lm`.
- SHIM = the same sources, but src/png_out.c is compiled with `-Dopen=be_open` (tests/be/be_open.c): a path ending in .png becomes a unique 8.3 name `PNNNNN.PNG` in the same directory (long name logged in MAP.TXT). Reason, measured: GEMDOS/Hatari treats long names with the same 8.3 form as one file (see criterion 3 collision demo), and the product names colour icon PNGs `<stem>_<obj>_cicon_<N>bit[_sel].png`, which all collapse to `<stem>_<obj>_CI.PNG`. Without the shim the content of colour icon sets cannot be compared at all. Product logic, byte order handling and libpng calls are the unmodified ones; only the file name passed to open() differs. This is a test-side measure, src/ is untouched.
- `mstart.c` (AUTO program): reads JOBS.TXT (program, dir, args, stderr file per job), Dcreate, redirects stderr with Fforce(2), Pexec with Pascal command line, writes `job N exit X` and finally `done N`. One Hatari boot serves all jobs (`--fast-forward true`, run polled for the `done` line, then Hatari is terminated by pid; `--run-vbls` is only a far fallback, hard timeout `ATARI_TIMEOUT`, default 900 s).
- The same files run natively (build/rsc2png) in a fresh folder with the same relative arguments. Per job `judge()` compares: exit code, message presence on stderr (text equality is also reported), PNG set by content via pngset_cmp.py (sha256 of the bytes; if bytes differ, decoded RGBA pixels). Limit, stated: the ORDER of the PNG files and their names are not compared (sorted multiset), as in T-0017.

## Criteria

1. Builds on the Atari starter and T-0006, T-0007, T-0011, T-0013 (T-0012 dropped per A1): PASS.
   Starter chain from T-0017 (run_hatari.sh, Pexec starter, pngset_cmp.py) reused; the product features (mono icons, images, free images, chain/_sel colour icons, palette option, over-8-plane message) are all exercised in the jobs below. `scripts/check.sh` stages be-env, be-cmp, be-run (T-0017) still pass.

2. Cross build of src/ with `-std=c99 -Wall -Wextra -Werror`, links libpng from /usr/m68k-atari-mint: PASS.
   `product_run.py` output: `cross build: PLAIN and SHIM link libpng/libz, no warnings (-std=c99 -Wall -Wextra -Werror)`; output is an Atari executable (file: "Atari ST M68K contiguous executable", about 400 kB). The existing stage `cross` also passes.

3. All synthetic files: Atari PNG set equals Linux PNG set, no switch used: PASS.
   Full run (`python3 -I tests/be/product_run.py --keep ...`), 39 jobs in one boot, `hatari ran 128 s, finished`, `be-product: all 39 jobs equal on Atari and Linux`. Synthetic jobs (gen_synth.py; expected pixels of the generators are independent of the product, but here the oracle is the Linux run of the same product):
   - S01 mono icon, S02 partly masked icon, S03 image 20 px wide, S04 icon+image+icon, S05 free image only, S06 image plus free image (plain build): exit 0, equal.
   - S07 chain 1..8 planes with distinct selected images (16 PNG, incl. `_sel`), run with default palette and `-p nvdi`; S08 chain 1/4/8; S09 mono + chain 1/2/4/8 mixed + mono (9 PNG); S10 control pens, default and `-p nvdi`; S11 4 planes 32 px wide; S12..S19 single colour icon with 1,2,3,4,5,6,7,8 planes (shim build): exit 0, equal.
   - A1 cases (more than 8 planes): S20 chain 4/9/8 between two mono icons (default and `-p nvdi`), S21 chain 4/32/8, S22 only entry 16 planes: Atari exit 1 = Linux exit 1; PNG sets equal (6, 6, 6 and 0 PNG); stderr present on both and equal in text (`rsc2png: colour icon object 2: entry 2 has 9 planes (1 to 8 are supported), entry skipped`).
   - S23 object-less file: exit 1 on both, message on both, 0 PNG.
   - All PNG sets were equal byte for byte (no job printed "bytes differ, pixels equal"), no job printed "message text differs".
   - Collision demo (unmodified build): S07P: `16 PNG on Linux, 1 on Atari, 1 short names collide` (judge asserts the Atari count equals the number of distinct 8.3 names); R08P (real colortos file): `118 PNG on Linux, 103 on Atari, 13 short names collide`. So the product's colour icon file names are not 8.3 safe: on an 8.3 file system sets are merged. This is a defect of naming on such systems, not of byte order; reported, not a FAIL of this ticket (SPEC says nothing on 8.3). Owner decision whether it needs a ticket.

4. Real files incl. every depth class present in rsrc/: PASS.
   Selection (rsrc/ present; 11 of 39 files; classes found by a Linux survey of all 39 files: mono icons, images, colour icons with 1, 4 and 8 planes with and without selected image, no object):
   | job | file | class | PNG |
   | R01 | icons/STMID/ICONS.RSC | mono icons | 56 |
   | R02 | icons/b&w/icons.rsc | mono icons | 99 |
   | R03 | thgfnd/thgfnd.rsc | images + mono icons | 5 |
   | R04 | thgicn/thgicn.rsc | images + mono icons | 6 |
   | R05 | thing/thing.rsc | 98 mono icons + 2 images | 100 |
   | R06 | thing/thingbw0.rsc | same, b&w variant | 100 |
   | R07 | thing/thing0.rsc | mono, images, colour 4 and 8 planes | 104 |
   | R08 | icons/colortos/icons.rsc | mono, colour 1 and 4 planes, `_sel` | 118 |
   | R09 | icons/big/icons.rsc | colour 4 and 8 planes, `_sel` | 780 |
   | R10 | icons/small/icons.rsc | colour 4 and 8 planes, `_sel` | 778 |
   | R11 | thgtxt/thgtxt.rsc | no exportable object | 0 (exit 1 + message on both) |
   All `ok`: same exit code, message presence, PNG count and content (byte for byte). Not run: the other 28 files (variants thing1..14, thgfnd/thgicn/thgtxt 0..14) are same depth classes; the whole set was not run on the Atari. Depth class 1-plane colour only occurs in R08; no 2,3,5,6,7 plane colour icon occurs in rsrc/ (those are covered by S12..S19).
   Mono and image files use the plain build; colour icon files the shim build (collisions, see above). R08 additionally in the plain build as the collision demo.

5. Wired into scripts/check.sh as stage be-product, SKIPPED when tools are missing: PASS.
   Stages `be-pself` (selftest, no emulator) and `be-product` added; be-product is skipped when the build stage did not pass. Skip proofs (rc 77 -> SKIPPED by the existing stage function):
   - `RSC2PNG_TOS=/nonexistent` -> `no EmuTOS image: set RSC2PNG_TOS`, rc 77.
   - PATH without hatari -> `hatari is missing`, rc 77; PATH without m68k-atari-mint-gcc -> `m68k-atari-mint-gcc is missing`, rc 77.
   - build/rsc2png missing -> rc 77 (code inspection); libpng headers for m68k missing -> rc 77 (code inspection, not run).
   - rsrc/ missing: the synthetic jobs still run, a failure still gives rc 1, otherwise rc 77 `real files SKIPPED` (code inspection, rsrc/ is present here so it was not run).
   Full `scripts/check.sh` with the tree above: `be-product PASS`, `summary: 35 passed, 0 skipped, 0 failed`.

6. Negative case, byte-swapped data variant fails: PASS (shown in the real run, job S07S, 16 PNG).
   - `pixel byte-swapped Atari set is reported (CONTENT: Linux file S07_1_cicon_7bit.png has no equal on Atari)`: each Atari PNG decoded, the two bytes of every 16-bit word of the RGBA data swapped, re-encoded.
   - `file byte-swapped Atari set is reported (CONTENT: cannot decode a PNG ...)`: every pair of bytes of the PNG file swapped.
   - `one picture of the Atari set swapped is reported`, `one Atari file missing is reported (COUNT: 16 PNG files on Linux, 15 on Atari)`, `different exit code is reported (EXIT: Linux 0, Atari 1)`, `message presence flipped is reported (MESSAGE: ...)`.
   - The same variants run in `product_run.py --selftest` (stage be-pself, no emulator): `selftest ok`.

7. Timeouts bounded, Hatari stopped after the run: PASS.
   Hatari is started with Popen, polled for the `done` line and terminated by pid (terminate, then kill after 10 s); a hard timeout `ATARI_TIMEOUT` (default 900 s) applies. Native runs have a 60 s timeout. `ATARI_TIMEOUT=1` run: `Hatari did not finish the job list (no done line): raise ATARI_TIMEOUT`, rc 1, and `pgrep -x hatari` afterwards: none left. Also after the normal run no Hatari process was left.

## Runtime
- `be-product` alone: about 130 s (Hatari 128 s for 39 jobs in one boot, including 780 PNG files in one job; the cross build and the Linux runs take a few seconds); `be-pself`: under 1 s.
- `scripts/check.sh` total: 10 min 51 s (user 382 s). be-run (T-0017, nine boots) is the larger part.

## Findings and limits
- No product difference on the Atari was found: exit codes, messages, PNG sets are equal (bytes identical) for all 39 jobs.
- 8.3 collisions of colour icon names (above) are a real limit of the product on 8.3 file systems; the content comparison needs the shim build.
- The order of PNG files is not compared; names are not compared (shortened by GEMDOS).
- Hatari run is not retried if the boot is flaky; a cut-off run fails with the `done` line missing.
- Only 11 of 39 real files run on the Atari (every depth class covered).

## Verdict
All 7 criteria shown by real runs: PASS. The ticket has audit_required: the audit is pending, the ticket stays accepted.
