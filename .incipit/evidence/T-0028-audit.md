# T-0028 audit (auditor)

Verdict: PASS. Not run by me: python3 and the build are not available to this role, so I did not re-run test_palopt.py or the selftest. The run results below are the tester's, read from T-0028-test.md. All code findings are from reading files and git.

## Findings
1. Expected values (read, tests/test_palopt.py). Exit code 2 is the spec constant (expect_error, line 87). File names come from g.expected(FILE_OBJS[key], "gem") (line 200), not from product output. The version text is the constant VERSION (line 32). It equals the "rsc2png 0.1.0" that T-0026 evidence line 13 records as byte-identical to the parent build. No expected value is taken from the product.
2. Argument vectors (read, lines 96-128). ERR_ARGS has 24 vectors, each run on mono and c8. That makes 48 cases, plus 7 other cases, which gives the 55 in the evidence. All requested vectors are present:
   - unknown values foo, GEM, NVDI, empty and two paths;
   - `--pal` and `-p` last, and as the only argument;
   - `--pal F` and `-p F`;
   - `--pal=gem` and `-pgem`;
   - `--pal foo --help` (exit 2) and `--pal --help` (exit 2);
   - `--pal foo --version` (exit 2).
   Each vector asserts exit 2, non-empty stderr and no PNG. sanbad also fails a case on timeout, signal, rc above 127 or sanitizer text. `--help --pal foo` is asserted as exit 0 with the same help text in help_text (line 227).
3. Mono-only identity (read, mono_unchanged, lines 136-148). It compares no option against `-p`/`--pal` with gem and nvdi, and against combinations. sig() covers rc, stderr, PNG names and the sha256 of every PNG. It also requires empty stderr and a baseline that exits 0 with exactly one PNG.
4. Criterion 6 (read, name_sets, lines 196-211). It is a real check, not PENDING. It covers c1, c4, c8 and the 1/4/8 chain. It asserts that gem equals nvdi and that both equal the generator's names. Criterion 4 (last_wins) covers mono, c8 and chain with exit 0, empty stderr and the same file list as no option. The tests also cover `-p`/`--pal` equivalence by bytes and default equals gem by bytes.
5. Stub proofs (read, selftest, lines 274-327). The stubs are plausible from the code:
   - ignores-option strips the option and its value;
   - rejects-option exits 2 for any option;
   - accepts-any-value, exit0, sigsegv, hang and sanitizer-text;
   - a suffix stub renames the PNGs when nvdi is selected.
   Each stub has a list of cases that must fail (`miss`), and `check` fails if any of them passes. So the selftest does fail when a stub passes. The check on the real binary also requires zero failures. The "26 of 55" figure for ignores-option is consistent with the code: a product that ignores the option passes all 7 non-error cases and the 22 error vectors that need no option rejection. I did not recount it, and I could not run it.
6. Version (read). `version_text` compares the full stdout to the constant, with and without options, and requires that no PNG is written.
7. scripts/check.sh (read, `git show ec5aeb1 -- scripts/check.sh`). The diff is +3 lines: stages palopt, paloptsan and paloptself, with the same `"$b"` gating as the neighbouring stages. Nothing is removed or weakened.
8. src/ and SPEC.md (read). `git diff ec5aeb1 --stat -- src SPEC.md` is empty. The tester commit ec5aeb1 touches only tests, check.sh, evidence, the ticket and decisions.
9. Circularity (derived). The tests do not use product output as expected values. A product that adds a palette suffix is caught by name_sets (against the generator names) and by mono_unchanged. A product that ignores `-p`/`--pal` or accepts `--pal=gem`, `-pgem` or other values is caught by the 48 error cases. A product that rejects the option is caught by last_wins, equivalence and the others.

## Notes (not a FAIL)
- The unknown-value message does not name the bad value. SPEC section 5 (line 53) requires only a message to stderr, usage text and exit 2. It does not require naming the value. Cosmetic.
- Error cases assert a non-empty stderr but not the usage text that SPEC line 53 also mentions. This is a minor gap. AC-9 asks only for "a message".
- Pixel mapping per palette is out of scope (T-0016).
