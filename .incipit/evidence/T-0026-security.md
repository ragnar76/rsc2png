# T-0026 security review

Scope: commit c0ef07a (read with `git show c0ef07a -- src`), src/main.c lines 73-198, 281-297, src/palette.h.

## Result: PASS, no high or medium findings

## Checks
- argv bounds (read, main.c:109): take_pal checks `*idx + 1 >= argc` before `argv[*idx + 1]`. idx and argc are int; idx is >= 1 and < argc, so no overflow or negative. idx advances (line 118) only on success. `-p` or `--pal` as last argument returns -1, exit 2. No other argv access in the new code. parse_option is entered only with argv[i][0]=='-' and argv[i] is a valid pointer.
- Value use (read, 112-117): only exact strcmp against "gem" and "nvdi". The value is never used as path, format string, or in a system call. No getenv, no file opened for the option.
- Error message (read, 155): `fail_usage("...", a)` with constant format "%s %s". `a` is argv[idx] that matched exactly "-p" or "--pal", so only a constant string is echoed; the user-supplied value is not printed at all (no control character echo).
- Enum (read, palette.h, main.c:112-117): only values 0 and 1 are ever stored; initialised to PAL_GEM in main (line 288). Not used as an index in this ticket.
- Interplay with -o (read): `-p -o d f.rsc` gives value "-o", unknown, exit 2. `-o -p`: existing -o behaviour takes next argument as directory (outdir "-p"), unchanged by this ticket; `-o --pal gem f.rsc` same, outdir "--pal", then "gem" and f.rsc are two inputs, exit 2. `-pgem` and `--pal=gem` fail at `strncmp(a,"-o",2)` as unknown option, exit 2. Empty value: strcmp fails, exit 2. `--pal --help`: "--help" is consumed as value, unknown, exit 2 (not help). `--help` before `--pal` exits 0 at once. Neither value can be taken as the -o directory or vice versa.
- `--list-objects` with `-p`: parse_flag sets list_only only; independent of pal; no interaction.
- Exit codes (read): all parse errors go through fail_usage, return 2. Filesystem actions (check_input, prepare_outdir, export) happen in main only after parse_args returns -1 (lines 290-296); nothing is created or removed during parsing, so symlink handling in the exporters is not reached on an argument error.
- Dependencies, secrets: none added.

## Notes (low, no follow-up needed in this ticket)
- T-0027 should check the enum range (`pal == PAL_GEM || pal == PAL_NVDI`, or a bounds check against a count) before using it as a table index; today it is always 0 or 1.
- Pre-existing, unchanged: `-o` accepts any following argument as directory, including option-like strings (`-o -p`).
- Not run: no dynamic test performed; conclusions from code reading only.
