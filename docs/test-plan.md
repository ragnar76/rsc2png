# Test plan

One row per acceptance criterion of `SPEC.md` section 3. Run everything with `scripts/check.sh`.
Stages (one summary line each, `PASS`, `SKIPPED (reason)` or `FAIL (last line) -> log`; the final line counts them; exit status is non-zero if any stage FAILED, a SKIPPED stage does not fail):

| Stage | What it runs | Supports |
|---|---|---|
| `build` | `scripts/build.sh`: release and ASan+UBSan binaries (`build/rsc2png`, `build/rsc2png-san`) with `-std=c99 -Wall -Wextra -Wpedantic -Werror` | AC-8 |
| `lint` | `scripts/lint.sh`: cppcheck, `gcc -fanalyzer`, `clang --analyze`; SKIPPED if a tool is missing | quality |
| `selftest` | `tests/run_tests.py --selftest`: harness and oracle, no product | oracle |
| `be-env` | `tests/be/selftest.sh`: big-endian mechanism, no product; SKIPPED without Hatari/EmuTOS | AC-5 |
| `be-cmp` | `tests/be/test_pngset_cmp.py`: `pngset_cmp.py` compares two PNG folders by content (sha256 or `--pixels`), not by name; fails for a differing pixel, count difference, 8.3 name collision; no emulator | AC-5, T-0017 |
| `be-run` | `tests/be/run_selftest.sh`: cross-built `starter.c` (Pexec, Pascal command line, mkdir) and probes in Hatari/EmuTOS: arguments echoed, non-zero exit, absent program, directory creation, real 8.3 collision; SKIPPED without Hatari, EmuTOS image or `m68k-atari-mint-gcc` | AC-5, T-0017 |
| `be-pself` | `tests/be/product_run.py --selftest`: the judge passes equal results and reports a byte-swapped set, a swapped picture, a missing file, a different exit code and a flipped message presence; no emulator | AC-5, T-0018 |
| `be-product` | `tests/be/product_run.py`: product cross-built (plain and 8.3-name shim `be_open.c`), libpng from /usr/m68k-atari-mint, 39 jobs in one Hatari boot via `mstart.c` (synthetic files S01..S23 incl. colour 1 to 8 planes, chain with `_sel`, over 8 planes; 11 real files of rsrc/ covering every depth class); per job exit code, message presence and PNG set by content equal to the Linux run (PNG order and names are not compared); a negative run with a byte-swapped Atari set must fail; SKIPPED without Hatari, EmuTOS image, `m68k-atari-mint-gcc`, libpng for m68k or `build/rsc2png` | AC-5, T-0018 |
| `cross` | `tests/cross_compile.sh`: every `src/*.c` with `m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror -c` (headers from `/usr/m68k-atari-mint/include`, no `-Wpedantic`); SKIPPED if the compiler or the headers are missing | AC-5, T-0021 |
| `pngout` | `tests/test_png_out.py`: PNG writer and output names | T-0003 |
| `test` | `tests/run_tests.py`: product cases on release and sanitizer binary | AC-1 to AC-8 |
| `reader` | `tests/test_reader.py`: reader, truncation, mutations, real files | T-0004 |
| `icon` | `tests/test_icon.py`: icon cases | T-0006 |
| `iconmore` | `tests/test_icon_more.py`: limits, naming, hook, real files | T-0006 |
| `freeimage`, `broken`, `brokensan`, `brokenself` | free images; damaged files on release and sanitizer binary; mutant self-test of `test_broken.py` | T-0007 and others |
| `chain`, `chainsan`, `chainself`, `chainmut` | `tests/test_chain.py`: exit code and messages when nothing is exported (F1), loop stop at the output limit on scratch `-DPNG_LIMIT` builds (L1), repeated plane count in a chain (F3), generator files only (independent of `rsrc/`, `pal/`); `--san` on the sanitizer binary; `--selftest` oracle and stub binaries; `--mutants` nine deliberate bugs of `src/` in scratch copies, each must be caught | AC-1, AC-3, AC-6, T-0034 |
| `realfiles` | `tests/check_real.py`: AC-1 on `rsrc/`, every file under the release and the sanitizer binary (10 s each), counts compared with `count_objects.py`; the six `thgtxt` files expect message, non-zero exit, no PNG; SKIPPED where `rsrc/` is missing | AC-1, T-0015 |
| `realmut` | `tests/check_real.py --mutate`: AC-6 on 12 real files under the sanitizer binary: truncations and byte flips, fixed seed (20261222), defaults 40 flips + 12 fixed + 12 random truncations per file (`--seed`, `--flips`, `--truncs` raise it); exit 0 or non-zero with message, never a signal, timeout or sanitizer report | AC-6, T-0015 |
| `realself` | `tests/check_real.py --selftest`: judge cases, mutants of the check logic, stub binaries (noop, PNG for thgtxt, SIGSEGV, hang, no message, sanitizer text) | T-0015 |

A test program exits 0 (pass), 1 (fail) or 77 (skipped, with the reason as last output line). The sanitizer binary runs every test program that takes `BINS`; a sanitizer report (non-zero exit or `runtime error`/`Sanitizer` on stderr) fails the case.

Timeouts: every product invocation goes through `subprocess.run(..., timeout=N)`, which kills the process and fails the case. Default 10 s (`run_tests.py`, `test_reader.py`, `test_broken.py`, `test_objects.py`); longer, deliberately, in `test_icon.py` (20 s), `test_icon_more.py` (30 s), `test_freeimage.py` (and `check_real.py`: 10 s, also on whole real files).

| AC | Check | Kind | Tool or command | Status | Evidence |
|---|---|---|---|---|---|
| AC-1 | One PNG per G_ICON and G_IMAGE; per G_CICON one PNG per colour depth of its chain of CICON entries, plus one further PNG per chain entry that has a selected image; free images are additional (SPEC.md#3, #5). Synthetic file: one icon gives one PNG. Real files: PNG count equals the independent count (`tests/count_objects.py`: icons, images, chain entries, selected images, free images) for all 34 files in `rsrc/`. | automated | `tests/run_tests.py` (synthetic), `tests/check_real.py` (real) | planned | Oracle: `count_objects.py --selftest` (hand-known totals, error cases) and `count_objects.py` (table of all 34 files). Product check runs once `build/rsc2png` exists. |
| AC-2 | Mono icon and mono image pixel-exact against a grid known from the generator; real files against frozen PNGs approved by the owner. | automated | `tests/rscgen.py` + `tests/pngcmp.py`; frozen PNGs in `tests/golden/` (to do) | planned | Compare mechanism proven by selftest (detects a one-pixel and a size difference). Mono icon case exists; G_IMAGE case, frozen PNGs and owner approval are to do. |
| AC-3 | Colour icons 1-8 planes pixel-exact against generator grids (palettes gem and nvdi, AC-9) and frozen PNGs; entries with more than 8 planes are object-level defects. | automated | `tests/rscgen_cicon.py` (generator), `tests/test_cicon.py` (99 cases; stage `cicon`, `ciconsan`, `ciconself` in `scripts/check.sh`), `tests/cicon_pal.py` (palette dump parser), `tests/cicon_map.py` (the one place for the provisional pixel-to-pen mapping and the plane layout), `tests/cicon_model.py` (stub model product for the selftest) | built (T-0009) | Fails against the product until T-0010 and T-0011 export G_CICON; 'not exported yet' is a FAIL, never PENDING. Pen mapping and plane layout are open points (SPEC section 11, T-0016). |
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
