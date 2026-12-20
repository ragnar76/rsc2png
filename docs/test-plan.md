# Test plan

One row per acceptance criterion of `SPEC.md` section 3. Run everything with `scripts/check.sh`.
Stages: `build`, `lint`, `selftest` (harness, needs no product), `be-env` (big-endian mechanism, needs no product), `test` (product), `realfiles` (AC-1 on `rsrc/`).

| AC | Check | Kind | Tool or command | Status | Evidence |
|---|---|---|---|---|---|
| AC-1 | One PNG per G_IMAGE/G_ICON/G_CICON. Synthetic file: one icon gives one PNG. Real files: PNG count equals the independent object count (`tests/count_objects.py`) for all 34 files in `rsrc/`. | automated | `tests/run_tests.py` (synthetic), `tests/check_real.py` (real) | planned | Oracle proven: `check_real.py --count-only` counts all 34 files. Product check runs once `build/rsc2png` exists. |
| AC-2 | Mono icon and mono image pixel-exact against a grid known from the generator; real files against frozen PNGs approved by the owner. | automated | `tests/rscgen.py` + `tests/pngcmp.py`; frozen PNGs in `tests/golden/` (to do) | planned | Compare mechanism proven by selftest (detects a one-pixel and a size difference). Mono icon case exists; G_IMAGE case, frozen PNGs and owner approval are to do. |
| AC-3 | Colour icons 1-8 planes and 16/24/32 bit pixel-exact against generator grids and frozen PNGs. | automated | extend `tests/rscgen.py` with a G_CICON generator | planned | Generator for colour icons is to do; it needs the CICONBLK layout from the researcher. |
| AC-4 | Transparency follows the mask. | automated | part of the AC-2 cases (partly masked icon, alpha compared) | planned | Mono case with checkerboard mask exists; colour case to do. |
| AC-5 | Result identical on little- and big-endian hosts. Cross build with `m68k-atari-mint-gcc` (libpng in `/usr/m68k-atari-mint`), run in Hatari/EmuTOS, compare the PNGs byte for byte with the Linux run. | automated | `tests/be/run_hatari.sh`, `tests/be/selftest.sh` (mechanism), product run to do | planned | Mechanism proven: a probe built with `m68k-atari-mint-gcc` ran in Hatari 2.6.1 with EmuTOS and reported `big` (stage `be-env`); a run without the program produced no result file. A libpng program also cross-links. The product run needs a launcher that passes arguments (Pexec) and must cope with GEMDOS 8.3 file names. |
| AC-6 | Damaged or truncated `.rsc`: message, non-zero exit, no crash or hang. | automated | `tests/run_tests.py` (truncated files, `timeout` 10 s, run on release and ASan/UBSan binary) | planned | Truncation cases exist and were run against a fake binary to see them fail correctly. Corrupted-offset and cyclic-chain cases are to do. |
| AC-7 | Missing file or wrong arguments: message, non-zero exit. | automated | `tests/run_tests.py` | planned | Cases exist. |
| AC-8 | Builds without warnings under `-std=c99 -Wall -Wextra -Wpedantic -Werror`; `--help` and `--version` exit 0 with output. | automated | `scripts/build.sh` (Makefile flags), `tests/run_tests.py` | planned | Cases exist. |

## Tools and where they are

- `Makefile`: `make all san test clean`; binaries in `build/`.
- `scripts/build.sh`, `scripts/lint.sh` (cppcheck 2.17.1, `gcc -fanalyzer`, `clang --analyze`), `scripts/check.sh`.
- `tests/rscgen.py`: synthetic `.rsc` generator (mono icon so far). `tests/pngcmp.py`: exact PNG comparison. `tests/count_objects.py`: independent object counter. No third-party code; Pillow 11.1.0 (system Python) is used by the test scripts.

## Observations and open points

- Lint was proven on a probe file with a real defect: cppcheck and clang found it, `gcc -fanalyzer` did not. The probe was removed.
- Six `rsrc/thgtxt*.rsc` files hold no objects: expected result is zero PNGs. Whether the tool exits 0 or reports "nothing to export" is a decision for the architect and owner.
- Images that are not referenced by an object (free images, `rsh_frimg`) are not counted by the oracle. Whether they must be exported is a question for the researcher and owner.
- Bit polarity (mask 1 = opaque, data 1 = black) and the mono icon colour come from the legacy code; the researcher must confirm them against `ref/tos.hyp/tos_hyp.pdf` before the golden images are frozen.
- Atari run: GEMDOS shortens long names to 8.3, so the AC-5 comparison must match PNGs by content and order, not by name. Text files get `\r\n` line ends there; the product writes binary. The EmuTOS image is the owner's own (not in the repository); `be-env` is SKIPPED when it or Hatari is missing.
- `rsrc/` is not in git: `realfiles` runs only where that folder exists.
