# T-0026 audit (auditor)

Basis: SPEC.md section 5 'Command line' (line 53), 'Palette for colour icons' (line 59), AC-7 (line 34), AC-8 (35), AC-9 (36), section 11 (lines 126-129). Not built, not run.

## Scope (read via git)
- `git show --stat c0ef07a`: src/main.c, src/palette.h, .incipit/{decisions.json, proposals/P-0011.json, tasks/T-0026.json}. Nothing else. read.
- `git diff c0ef07a HEAD -- src` empty: src unchanged since the tester's verdict. read. `git diff c0ef07a HEAD --stat -- src SPEC.md tests scripts` shows only SPEC.md (P-0011 applied in 59474cb, owner/architect path, outside the implementer's ticket). No tests/ or scripts/ change. read.

## Spec against code, word for word
- NAME exactly `gem` or `nvdi`, case-sensitive: take_pal() (src/main.c:105-120) uses strcmp against "gem" / "nvdi" only. read.
- No path: the value is never opened, copied or passed on. read.
- Default gem: `opt.pal = PAL_GEM` in main() (diff hunk at old line 258) and enum value 0. read.
- Last wins, no message: each successful take_pal overwrites opt->pal and returns -1 (continue) without output. read.
- Ignored on files without colour icons: the enum is stored and not read by any exporter; so no effect. read. Behavioural proof is the tester's run (not repeated).
- Unknown or missing value: parse_option (153-157) calls fail_usage(...) which prints message, usage(stderr), returns 2 (80-85). Same function as every other argument error (unknown option, -o without value), so AC-7 behaviour (message, non-zero exit; section 5 adds usage text, exit 2, no PNG) is the same as the existing errors. read. No PNG: the error aborts parsing before any export. read (derived from parse flow; tester ran it).
- File name taken as value (`--pal f.rsc`): not gem/nvdi, so error 2. read.
- --help text names `-p, --pal NAME`, gem, nvdi (usage(), lines 23-33 of diff); exit 0 via parse_flag. read. --version branch untouched (parse_flag unchanged). read.

## Tester findings judged against SPEC
1. `--pal foo --help` exits 2, `--help --pal foo` exits 0. SPEC (AC-8, section 5) is silent on precedence. Left-to-right parsing with immediate stop is identical to how an `-o` error before `--help` already behaves (parse_args loop returns on first rc). Consistent with existing behaviour; not a SPEC violation. Note only. Recommended wording if the owner wants it fixed: "Arguments are processed left to right; the first --help, --version or argument error ends parsing."
2. Message `option needs the value gem or nvdi: --pal` does not name the bad value. SPEC requires only "message to stderr, usage text, exit 2"; naming the value is not required. Note. `--pal=gem` and `-pgem` give "unknown option": SPEC says NAME is a separate argument (`-p NAME`, `--pal NAME`); the `=` and attached forms are not specified, so rejecting them is within SPEC (and `-o` attached form works only because the existing code allows it; SPEC silent for -p). Note. A possible recommended wording: "`-p NAME` and `--pal NAME` only; `--pal=NAME` and `-pNAME` are not accepted."

## Further checks
- palette.h: include guard RSC2PNG_PALETTE_H, plain C99 enum `pal_id { PAL_GEM = 0, PAL_NVDI }`, no dependencies; T-0027 can add src/palette.c including it. Ready. read. Note: if T-0027 needs a count constant it must add it; the ticket scope limited the header to the enum.
- Options struct holds the enum; exporters do not receive it. The ticket scope says "store the choice in the options struct handed to the exporters (no palette data, no colour export yet)". main.c does not hand the struct to exporters today (derived: the exporters take other parameters; I did not trace each call). Acceptable for scope because colour export is T-0011; not a defect, but the hand-over to exporters is still to be done in T-0011/T-0027. Note.
- Size/lint: take_pal and the new branch in parse_option are small; parse_option has grown by one branch with a nested if. The tester reports cppcheck ran clean in scripts/check.sh (no "Limiting analysis of branches"). Cited from evidence, not verified by me.
- Tests: no test in the repository exercises --pal / -p (grep for `--pal` in tests/ and scripts/ finds nothing, read). The behaviour is shown only by the tester's ad-hoc shell runs in scratch dirs. This is as the ticket allows; T-0028 must add tests. AC-9 stays unproven.
- Test evidence honesty: the tester states the enum value cannot be observed on a mono file and states it was by review; that is honest. realfiles FAIL is stated and shown identical to the parent by hash; I cannot re-verify (derived: plausible since the exporters do not use the option).
- Bit polarity note of the project: not relevant to this ticket (no image output change).

## Could not verify without running
Compile with gcc/clang/m68k, check.sh results, cppcheck output, exit codes and stderr of the invocations, hash identity of the outputs, sanitizer results. All taken from the tester's evidence.

## Verdict
PASS. No read finding breaks the spec. Notes: message does not name the bad value; option-order with --help left-to-right; `=`/attached forms rejected; no test in repo yet (T-0028); exporters do not yet receive the enum.
