# T-0028 test evidence (tester, build)

Tested: HEAD fd598a0 plus working tree changes of this ticket: new `tests/test_palopt.py`, `scripts/check.sh` (three stages added before `realfiles`, nothing removed or weakened). `src/` untouched. Product build: `build/rsc2png` and `build/rsc2png-san` (ASan+UBSan).

Tool: `tests/test_palopt.py [--san] [--selftest] [--list]`, 55 cases, synthetic inputs only (tests/rscgen.py mono icon; tests/rscgen_cicon.py single(1), single(4), single(8), chain 1/4/8). Expected file names come from `rscgen_cicon.expected()`, not from the product. Every call under a 10 s timeout; timeout, signal, rc > 127 or sanitizer / "runtime error" text fails a case. Wired as check.sh stages `palopt`, `paloptsan` (sanitizer binary), `paloptself`. Existing coverage checked first: test_cparse.py only uses `--list-objects`, test_chain.py covers nothing-exported exits, run_tests.py has no --pal case; no duplication.

## Runs
- `python3 -I tests/test_palopt.py`: 55 cases, 0 failed.
- `python3 -I tests/test_palopt.py --san`: 55 cases, 0 failed (on build/rsc2png-san).
- `python3 -I tests/test_palopt.py --selftest`: passed (below).
- `scripts/check.sh`: build, lint, selftest, be-env, cross, pngout, palette, test, reader, icon, iconmore, freeimage, broken, brokensan, brokenself, cicon, ciconsan, ciconself, chain, chainsan, chainself, chainmut, cparse, cparsesan, cparsemut, palopt, paloptsan, paloptself, realfiles, realmut, realself all PASS; `summary: 31 passed, 0 skipped, 0 failed`.

## Criteria
1. P-0009 / P-0010 / P-0012 applied, CLI ticket T-0026 closed (SPEC.md line 53, 59 read; ticket history). PASS.
2. Argument errors: 24 argument vectors x 2 inputs (mono, 8-plane) = 48 cases `error-*`: unknown value `foo`, `GEM`, `NVDI`, empty, paths (`/x/gem.pal`, `./nvdi`), `--pal`/`-p` as last argument and as only argument, `--pal F`/`-p F` (input name taken as value), `--pal=gem`, `-pgem`, `-p gem` with no input, bad after good and bad before good, `--pal -o o F`, `-o o --pal F`, `--pal foo --help`, `--pal --help`, `--pal foo --version`, `--palette`. Each asserts exit 2, non-empty stderr, no PNG, no signal/timeout/sanitizer text. All pass on both binaries. PASS.
3. `mono-unchanged-by-option`: no option vs `-p gem`, `--pal gem`, `-p nvdi`, `--pal nvdi`, and combinations: PNG names, sha256 of every PNG, exit code and stderr identical (stderr empty). PASS.
4. `last-one-wins-accepted`: `-p nvdi --pal gem`, `--pal gem -p nvdi` (and repeated same values) on mono, 8-plane and the 1/4/8 chain: exit 0, empty stderr, same file list as without option. PASS. (Pixels: T-0016.)
5. `help-names-option-and-values`: `--help` exit 0, output contains `--pal`, `-p`, `gem`, `nvdi`, no PNG; `-p nvdi --help`, `--help --pal foo`, `--help -p` give the same text and exit 0 (left-to-right rule, P-0012). `version-unchanged`: `--version`, `-p nvdi --version`, `--version --pal foo` print exactly `rsc2png 0.1.0\n` (equals the pre-option text recorded in T-0026 evidence, parent build), exit 0. PASS.
6. `colour-file-names-equal` is a real PASS (T-0009, T-0011, T-0026 closed): for 1-plane, 4-plane, 8-plane files and the 1/4/8 chain, the file name set with `--pal gem` equals the set with `--pal nvdi` and equals the names the generator expects (no palette suffix; e.g. `cic_1_cicon_8bit.png`, `cic_1_cicon_8bit_sel.png`). Also `short-long-equivalent` (-p and --pal byte-identical for both values on mono and colour files) and `default-equals-gem` (no option byte-identical to `--pal gem`, on 1/4/8-plane and chain). PASS.
7. Stub proof (`--selftest`, run output):
   - real binary passes: PASS
   - stub ignores-option (strips `--pal/-p` and value, runs the product; `--pal foo` exits 0): 26 of 55 cases fail, including error-unknown-foo-mono, error-last-arg-long-mono, error-bad-before-good-c8: PASS
   - stub rejects-option (exit 2 for any `--pal`/`-p`): 7 fail incl. last-one-wins-accepted, short-long-equivalent: PASS
   - stub accepts-any-value (accepts `GEM`): 26 fail incl. error-upper-GEM-mono: PASS
   - stub exit0-no-output: 55 of 55 fail: PASS
   - stub sigsegv, hang (timeout 1 s), sanitizer-text: each caught: PASS
   - stub nvdi-name-suffix (renames PNGs when nvdi): caught by colour-file-names-equal / mono-unchanged: PASS
   Cases run inside `scripts/check.sh` (stages palopt, paloptsan, paloptself): PASS.

## Notes
- During the build of the selftest one stub bug (shell `shift` error exiting 2 by accident) was found and fixed in the stub, not in a case.
- `--pal foo --version` and `--help --pal -p` orderings follow SPEC section 5 (left to right); the product agrees. No contradiction with SPEC found.
- Cosmetic (not tested): message for an unknown value does not name the value.
- Pixel mapping per palette is not tested here (T-0016, T-0009). `rsrc/` not used.

## Verdict
All criteria PASS. Audit pending (audit_required).
