# T-0006 audit (auditor)

Verdict: PASS

## Git facts (read)
- `git log --grep=T-0006`: 77dd9f1 (implementer), 985aae6 and 777f921 (tester), plus amendments 6bc1c30, 32e1544.
- `git diff 985aae6 HEAD --stat -- src`: empty, so src/ is unchanged since the tester's commits.
  `git diff 77dd9f1 HEAD --stat -- src docs/mono-icon-export.md`: only the doc file was added later (4868c90).
- `git show --stat 77dd9f1`: src/icon.c, icon.h, main.c, png_out.c, rsc.c, rsc.h and the ticket file only. Scope fits.
- `grep ref/ src`: no hit; nothing taken from ref/ or legacy/ (read).
- Ticket history (task_get full_history, 8 events): exactly one verdict event (tester PASS). No second audit entry. Note: the ticket header already says status "accepted" while history shows no accept event; the lead should check this (derived).
- Working tree: `git diff -- tests/test_icon.py` is empty although status listed it as modified (mode or timestamp only, derived).

## Spec conformance (SPEC section 5, Mono pixels / Mono pixel size) (read, src/icon.c)
- Size from ib_wicon/ib_hicon (icon.c 35-36), stride ((w+15)/16)*2 (41), ob_width/ob_height/xicon/yicon/ib_char/ptext never read.
- Pixel rule icon.c 81-85: mask 0 -> (255,255,255,0); mask 1,data 1 -> (0,0,0,255); mask 1,data 0 -> white opaque. MSB first (77). Matches P-0004/P-0005 text in SPEC line 54-55.
- w/h 0 or over 2048, data/mask outside file: message, return -1, exit 1; other objects still exported. Matches SPEC.
- Checks order: rsc_range_ok(ICONBLK, 34) before field reads, then size, then pdata and pmask each stride*h (max 256*2048, no wrap in unsigned long), malloc w*h*4 <= 16 MiB. Criterion 6 met. The 34 vs 36 byte question: 34 is checked, no field beyond offset 26 is read, so 36 is not needed (consistent with docs).
- Endianness: only rsc_be16/rsc_be32 and byte indexing; criterion 4 by inspection met.
- Polarity: the implementation follows SPEC section 5 as written. The project note says polarity must be confirmed by the researcher before golden images are accepted. The expected pixels here come from the generator (tests/rscgen.py), not from frozen golden PNGs, and the rule is in SPEC; if the owner or researcher later flips polarity, put_pixel (one line) and the generator change together. Not a finding against this ticket (derived).

## Honest evidence (read, tests/test_icon.py)
- Checks can fail: each limit case requires exit 1, non-empty stderr, no sanitizer text, and no PNG; at-limit 2048x1, 21x3 with padding bits set to 1, and ignored-fields cases compare against generator pixels with pngcmp. Symlink cases check a victim file stays "precious", the dangling target is not created, the directory stays empty, the link is replaced by a correct regular PNG. Not trivial.
- Weak spot (note): symlink-to-directory case accepts exit 0 or 1 (it only asserts the directory is untouched and no crash). Acceptable for the stated policy.
- check.sh stages reader and icon exist (tester evidence; not run by me).

## Criterion 7 and the hard link
- Policy text in criterion 7 and docs/mono-icon-export.md is about a pre-existing symlink. open_output (png_out.c) does lstat, unlink of a symlink, then open O_NOFOLLOW|O_CREAT|O_TRUNC. A symlink is never followed (race: the final open fails). Test covers it. RSC2PNG_LIST is gone (grep of src and tests: none); replaced by hidden `--list-objects`, absent from help, documented, test_reader switched.
- Hard link at the output name: open O_TRUNC writes through the shared inode. The criterion does not ask for it, and the doc does not claim it. Judgement: NOTE, not a gap against criterion 7. Recommend the security review decides whether to ask for a `st_nlink > 1` check or an unlink-before-create of regular files, and that docs mention the limit (derived). Also note a small TOCTOU between lstat and unlink is only protected by O_NOFOLLOW, not by O_EXCL (derived, security topic).

## docs/mono-icon-export.md (read)
Matches the code: rules, 2048 limit, 34-byte check, stride, check order, symlink policy, `--list-objects` format, skipped types with exit 0. The doc says `--list-objects` prints "one line per exportable object"; main.c lists all items in r->items (minor wording, note).

## Other notes
- Non-icon objects print "not exported yet, skipped" and exit 0; SPEC AC-1 for other types belongs to later tickets (G_IMAGE failures in run_tests are expected per tester).
- I did not build or run anything.
