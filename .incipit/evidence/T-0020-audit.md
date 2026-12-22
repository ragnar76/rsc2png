# T-0020 audit (auditor)

Could not run: python3 and the binaries are not available to me. Run results (pass on release and sanitizer, mutants M1/M2 fail) are the tester's, from .incipit/evidence/T-0020-test.md. I read code and git only.

## Scope and unchanged files
- read: `git log --stat fa6c66c~3..HEAD`: the ticket commit fa6c66c touches only tests/test_icon.py, .incipit/decisions.json, the evidence and the ticket file. No later commit. Nothing under src/, SPEC.md, docs/ or scripts/.
- read: `git diff --stat HEAD -- src SPEC.md docs scripts tests` is empty (working tree equals HEAD for those paths).
- note: the evidence says .incipit/decisions.json was modified "not by me", yet fa6c66c commits it. It is a decision-log file, not product, so a note and not a finding.

## Criteria
1. read, tests/test_icon.py symlinks() case 3: `returncode == 0` exactly, link replaced (not islink, isfile), PNG pixels compared to rscgen expectation, vdir empty, no Sanitizer text. The old `in (0, 1)` is gone. Both binaries run (main loops over BINS present).
2. read, case 5: hard link made with os.link from a file with known content; asserts rc 0, st_ino equal for both names and to the original, st_nlink 2 on both, bytes equal, both decode to expected pixels. Independent oracle (rscgen), not a hard-coded value.
3. read, case 6: -o is a symlink to an existing dir; asserts rc 0, link still a link with the same readlink, exactly one PNG with the expected name in the target, pixels correct.
4. Mutation proof: derived from the tester's evidence (I did not rerun). M1 (unlink regular files too) and M2 (do not unlink dir symlink, exit 1) are credited with failures on both binaries. Case 6 has no mutant. Judgement: acceptable. The ticket's criterion names two mutations (exit code for the link-to-directory case, unlink of regular files); both are shown. A mutant for the -o symlink case would need a product change to refuse or resolve the link. The tester says so openly, and the assertions can fail (they check islink, readlink and the file location). Note only: a mutant (for example `realpath` the -o dir, which would leave the link as a link and still pass, or O_NOFOLLOW on the directory, which would fail) is not demonstrated.
5. read, scripts/check.sh line 42: `stage icon "$b" python3 -I tests/test_icon.py`. stage() (lines 13-25) treats any exit other than 0, 3, 77 as FAIL and sets bad=1. test_icon.py main returns 1 when FAILED is non-empty (lines 227-228) and the check() helper appends failures. Exit 1 therefore fails the stage. Risk (derived): if only one binary exists the test runs on that one only; the build stage covers both. The tester ran icon and iconmore only, not the whole check.sh; stated honestly.

## Spec and doc conformance
- read, docs/mono-icon-export.md "Output file policy": symlink to a directory is replaced by a regular file with exit 0 (case 3); hard link written through, no st_nlink check (case 5, nlink stays 2, shared inode); `-o` symlink followed (case 6). The tests pin exactly these statements and nothing more. They do not claim that write-through is desirable; the comment says "documented limit".
- Clarification A1 (partial export): the three cases use valid single-icon files, so no impact.
- Bit polarity: expected pixels come from rscgen, and the test only re-uses it as before; golden-image polarity is not newly introduced here. Note only.

## Verdict
PASS. No read finding breaks the spec or the evidence. Open items for the owner are notes: the one-binary-present fallback, and no mutant for case 6.
