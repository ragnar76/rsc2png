# T-0020 test evidence (tester, order build)

State tested: working tree on top of f175dec, only tests/test_icon.py changed (src/, SPEC.md, docs/ untouched, `git status` shows only tests/test_icon.py and .incipit/decisions.json modified, the latter not by me).
Binaries: build/rsc2png (release) and build/rsc2png-san (ASan+UBSan), both built by the existing make. Every new/tightened case runs on both (loop over BINS in test_icon.py).
Note: the auditor and security roles cannot run python3, so these run results are the tester's.

Documented behaviour (docs/mono-icon-export.md, "Output file policy") matches what the product does in all three cases; no difference to report.

## AC-1 symlink to a directory: PASS
Case in tests/test_icon.py `symlinks()` (renamed "T-0020 ...: symlink to a directory: exit 0, link replaced by regular PNG, directory stays empty"). Asserts returncode == 0 (no longer in (0,1)), output name not a link and a regular file, PNG pixels equal rscgen expectation, the pointed-to directory empty, no Sanitizer text.
`python3 -I tests/test_icon.py`: PASS on rsc2png and rsc2png-san.

## AC-2 hard link: PASS
New case "hard link at output name: written through, same valid PNG under both names": output name created as os.link of a file with known content; after run exit 0, st_ino of both names equal to the original inode, st_nlink == 2 on both, both byte-identical, both decode to the expected pixels.
PASS on rsc2png and rsc2png-san.

## AC-3 symlinked -o directory: PASS
New case "symlinked -o directory: PNG in link target, link still a symlink": exit 0, -o path still islink with the same readlink, exactly one PNG with the expected name in the target, pixels correct.
PASS on rsc2png and rsc2png-san.

## AC-4 mutation proof: PASS
Scratch copy (src, tests, scripts, Makefile copied to the session scratchpad, rebuilt there, removed afterwards; the real tree was never mutated).
- Mutant M1, open_output unlinks regular files too (`S_ISLNK || S_ISREG` before unlink): `test_icon.py` gives 2 failed, "hard link at output name ... (rc=0 nlink=1)" on release and on sanitizer binary. Unmutated scratch: all passed.
- Mutant M2, symlink to a directory is not unlinked (open with O_NOFOLLOW then fails): 2 failed, "symlink to a directory: exit 0 ... (rc=1)" on release and sanitizer. This mutant gives exit 1, which the old tolerant check `in (0, 1)` accepted; the tightened check rejects it.
- Restored original: all passed.
- Case 3 (symlinked -o) has no mutant of the stated kind; it pins the documented follow behaviour and fails if the product refused or resolved the link (checked only by its assertions, not by a mutant).

## AC-5 no change to src/SPEC/docs, check.sh stages: PASS
- `git status --short`: only tests/test_icon.py (plus the pre-existing .incipit/decisions.json change).
- Cases live in the existing stage `icon` (scripts/check.sh line `stage icon "$b" python3 -I tests/test_icon.py`). I ran the stage function and the two stage lines (icon, iconmore) taken from check.sh: real tree `icon PASS`, `iconmore PASS` (rsrc/ present in the real tree). In the scratch copy with mutant M1: `icon FAIL (2 failed)`, rc=1. In the scratch copy without rsrc/, iconmore was SKIPPED (not PASS), as the project rule demands.
- Full scripts/check.sh (about 11 minutes) was not run; only the icon and iconmore stages as ordered. No other file in tests/ or scripts/check.sh was touched, and no other worker changed them (git status).

Audit is pending (audit_required: true); the ticket stays accepted.
