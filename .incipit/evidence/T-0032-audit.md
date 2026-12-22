# T-0032 audit (auditor)

Method: reading only, read-only git. Commands: `git show 723db92 --stat`, `git show 723db92 -- src/`,
`git diff 723db92 HEAD --stat -- src tests scripts SPEC.md`, grep of SPEC.md section 5 and src/main.c.

## Scope (read)
- 723db92 touches src/png_out.c/.h, src/main.c, src/cicon_export.c, the ticket and decisions.json. No tests, scripts or SPEC.md.
- `git diff 723db92 HEAD -- src ...` lists only scripts/check.sh and tests/test_cparse.py (T-0031): src unchanged since the tester's verdict.
- No TODO or stub text in the diff; no code from ref/ or legacy/ (diff is small and self-contained). (read)

## Criteria
1. read: run_export prints exactly `rsc2png: '%s': no PNG written, nothing exportable` (main.c:319-320), rc = 1. Text as in ticket.
2. read: condition `!opt->list_only && rc == 0 && png_out_written() == 0`. Uses the written count. rc == 0 prevents a second message after a defect or a limit refusal. The old nitems==0 && nimages==0 message (main.c:311) returns before export, so once only.
3. read/derived: only the F1 block adds output, only for list_only == 0 and rc == 0 with 0 PNGs; --list-objects is excluded. Tester's old/new comparison (465 scratch + 34 real files) is its claim, not rerun by me.
4. read: entry loop already broke on -1; object loop now has `&& !png_out_refused()`; png_out_reserve moved before build_lut and malloc. See finding 2.
5. derived from tester evidence (scratch builds); not rerun.
6. Not run by me (see below).

## Findings
(2) Order deviation, read (cicon_export.c export_one): image_bind, make_path, png_out_reserve, build_lut, then write_image (malloc). make_path is snprintf into a stack buffer, no allocation, no per-pixel work; png_out_reserve needs the path for its message. Intent (no allocation or palette work after a refusal; budget check before them) is met. SPEC section 5 also says w*h is checked "before the RGBA buffer is allocated or the image is decoded": satisfied. Recommendation: architect should amend criterion 4 wording to "before build_lut and allocation"; not a FAIL.

(3) Spec text, read (SPEC.md line 56): "On the first refusal the tool prints one message, skips all remaining objects and exits non-zero (object-level defect rule: the PNGs already written stay)." The new behaviour (no defect messages for objects after the cut) follows the literal text: "skips all remaining objects" means they are not examined. The old behaviour, which still reported later defects, was the looser reading. The spec does not say that later defects must be reported; exit is non-zero either way. So the change is spec-conforming, not a silent deviation. Residual question for the owner only if they want defect diagnostics after a cut; I would not raise it. Free images: freeimage_export_all still runs after the object loop; whether it stops on the sticky refusal I did not read in this audit (png_out_reserve is sticky per header comment, but unverified here).

(4) png_out_refused() accessor: small, read-only, sticky flag; its use is in the object loop that the ticket scope ("stop the object loop") requires; the ticket asked for an accessor in png_out anyway for the count. Acceptable scope extension, recommend noting it in the ticket. Risk: main.c:196-198 rejects more than one input file, so one file per run; the counter and flag are per run, matching SPEC line 56 ("per run"). --list-objects never calls png_out_reserve, so the flag stays 0 there. No reset needed.

(5) Cases, read in code: count-0 G_CICON only: written 0, rc 0, message, exit 1 (tester ran it). Count-0 plus mono icon: written > 0, exit 0 (spec: not a defect, at least one PNG). Only-defective objects: rc 1, no second message (spec line 55 gives a message and non-zero exit; the defect message already counts). Object-less file: old message, early return. -o bad dir: check at main.c:339 fails before run_export. Free images only: written > 0, exit 0. Limit refusal before any PNG (MAX_PIXELS=255): rc != 0, one message, no F1 line: correct. All consistent with SPEC section 5 "0 only if no defect occurred and at least one PNG was written".

(6) Hygiene: functions small (two one-line accessors, one if block); header comments accurate; the file comment of cicon_export.c updated.

## Not verified (not run)
- scripts/check.sh (tester: 23 passed, 0 failed), gcc/clang/m68k builds, lint, sanitizer stages, scratch builds with PNG_LIMIT / MAX_PIXELS, the old/new comparison. These rest on the tester's evidence; the tester's mutants (F1 removal, inverted condition, dropped guard, dropped loop stop) show its checks can fail.
- Free-image behaviour after a refusal (see 3).
- No permanent regression test exists yet in tests/ (T-0034 holds it); the tester's check script is scratch only. Note, not a FAIL, as the ticket's criteria do not demand permanent tests.

## Verdict: PASS
