# T-0025 audit (auditor)

Verdict: PASS. Spec: SPEC.md section 5, line 56 (global output limits).

## Scope (git, read)
- `git show --stat 1bdba6b`: src/png_out.c, src/png_out.h, src/icon.c, src/image.c, .incipit/decisions.json, .incipit/tasks/T-0025.json, pal/gem.pal, pal/nvdi.pal.
- `git diff 1bdba6b HEAD --stat -- src SPEC.md tests scripts`: empty. `git log --oneline 1bdba6b..HEAD -- src SPEC.md tests scripts`: empty. So src/ is unchanged since the tester's verdict; SPEC, tests, scripts untouched.
- Beyond the ticket in src: only the O_NOFOLLOW comment in png_out.c (wording, no code). Read: accurate for the stated claim (mintlib defines it under __USE_GNU only); the claim itself is not verifiable here (derived).
- OWNER FINDING (not an audit failure): pal/gem.pal and pal/nvdi.pal (1540 bytes each) were swept into 1bdba6b; they are untracked work not belonging to T-0025. Owner decides whether they stay.

## Spec vs code (read)
- Limits: png_out.h `PNG_LIMIT 100000ul`, `MAX_PIXELS 8388608ull`, each under #ifndef (override -D only). grep getenv/argv for these: none in the changed code. Matches line 56.
- Refusal rule: over_budget passes iff png_written < PNG_LIMIT and px <= MAX_PIXELS - pixels_written (ull). This is "total so far + w*h would exceed" without overflow; exactly-limit passes (<=). After the last allowed file nothing calls again, so no message and exit 0 (tester ran 472/4 exact cases).
- Message: names MAX_PIXELS (or PNG_LIMIT count) and the object path ("first skipped: '%s'"). One message: `refused` is set on the first refusal and every later call returns 1 silently.
- Sticky flag vs "all remaining objects are skipped": consistent and in fact required, since without it a later smaller image could still pass the check (SPEC says skip all remaining). Read: over_budget returns 1 at once if refused. A later smaller image is therefore never exported after a refusal.
- First message is always printed: the refusal is printed inside over_budget at the point of the first refusal, whether reached from png_out_reserve or png_out_write. Double message: not possible through over_budget. Only reserve's own "invalid image" (w/h > 0x7FFFFF) is a different path and is not a limit message.
- Order in png_out_write: valid_image (message "invalid image") before over_budget. After a refusal, an invalid image reaching png_out_write would print a second message. Derived: unreachable, since both callers call reserve first with the same w/h and reserve returns -1 once refused, so png_out_write is never reached after a refusal; and callers reject w/h > 2048 earlier. Note only.
- Reserve is a pure check (only `refused` and the message change). Counters are added only in png_out_write after fwrite/fclose succeeded (png_out.c: `png_written++; pixels_written += ...`), so a failed write uses no budget. png_out_write is the only writer and the only place that adds (grep png_out_ over src: only icon.c, image.c call it; no other fopen path seen in these callers).
- Window between reserve and write: single thread; callers pass the same variables (icon.c l.114 and l.121 use ic.w, ic.h; image.c l.91 and l.98 use im.w, im.h; read). No interleaving possible.

## Reserve before allocation (read, grep alloc/png_out_)
- icon.c: reserve l.114, malloc l.117, icon_decode l.120, write l.121.
- image.c: reserve l.91, malloc l.94, image_decode l.97, write l.98 (export_source serves image and free image).
- png_out.c l.60 `rows = malloc(h * ...)` is inside the encoder, after over_budget in png_out_write. Fine.
- Other mallocs: rsc.c l.59, l.141 (file and object list), freeimage.c l.19 calloc (source list sized by file size): per file, not per image, not covered by this ticket.
- No path allocates the RGBA buffer or decodes before the reserve.
- Exit code: -1 propagates from icon_export/image_export (tester observed rc=1 in icon, image and freeimage runs).

## Tests / honesty
Tester evidence T-0025-test.md: real runs with -DMAX_PIXELS and -DPNG_LIMIT overrides, exact-limit and one-below cases, failed-write case (directory at the target), symlink case, ASan/UBSan, the realfiles failures shown identical on the parent commit. These can fail (the one-below cases do refuse). No stub or weakened assertion found. No regression test was added to the repo (T-0024 is meant for that), so nothing here guards the behaviour until T-0024.

## Could not verify without running
Builds, ASan, gcc/clang/m68k warning-free, runtime refusal behaviour, and the claim about mintlib O_NOFOLLOW; I rely on the tester's evidence for those. Colour icon entries (T-0011) do not exist; criterion 8 for them is open and T-0011 must call png_out_reserve before allocating.

## Notes / recommendations
- SPEC is silent on whether an "invalid image" message after a limit refusal counts as a second message; unreachable today. If wanted: state that after the first refusal the tool is silent.
- Suggest T-0011 and T-0024 reference png_out_reserve explicitly in their criteria.
