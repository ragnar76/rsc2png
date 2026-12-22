# T-0022 audit (auditor)

Spec: SPEC.md section 5, lines 53-55. Commit audited: 17698a1 (tester evidence dc48d5c).

## Scope and integrity (read, git)
- `git show --stat 17698a1`: src/png_out.c, src/png_out.h, .incipit/decisions.json, .incipit/tasks/T-0022.json only. No SPEC.md, tests/, scripts/. (read)
- `git diff 17698a1 HEAD --stat -- src SPEC.md tests scripts`: empty, so src/ is unchanged since the tester's verdict. (read)
- freeimage.c is not in the commit; lines 74-77 already do the FREEIMAGE_MAX handling (one message via bad(), n capped, rc=1, entries before the cap exported). Matches SPEC line 54. (read)

## SPEC versus code, word for word
- "at most PNG_LIMIT = 100000": png_out.h `#define PNG_LIMIT 100000ul` under #ifndef, single definition; png_out.c limit_hit compares `png_written < PNG_LIMIT`, and png_written is incremented only after a successful write (png_out.c, `if (why == NULL) { png_written++; ...}`). Counter never exceeds the limit, so no unsigned overflow; no allocation uses it. (read)
- "prints one message": limit_told flag, message printed on the first refusal only; it names the limit ("output limit of N PNG files reached, remaining objects skipped (first skipped: 'path')"). (read) Per-object defect messages of other kinds (bad objects, "not exported yet") are still printed after the limit, since they are not PNG writes. That is not a violation: "one message" is about the limit. (derived)
- "skips all remaining objects": the check sits at the top of png_out_write, before valid_image and before any file is opened, so nothing is written or created after the limit. Note: icon_export/image_export still locate, malloc up to 16 MiB and decode each remaining object before the refusal. Bounded work, no output; wasteful only. (read: icon.c:109-119, image.c:86-96)
- "exits non-zero": a refused write returns -1. icon_export/image_export return it (icon.c:119-121, image.c:96-98); export_all sets rc=1 on any nonzero (main.c:227-230); freeimage export_entry returns `!= 0` -> rc=1 (freeimage.c:59, 78-80); run_export ORs both (main.c:249), main returns it (main.c:268). So icon, image and free-image paths all end non-zero. Exit 0 after a refusal is not possible. (read)
- Edge: if exactly PNG_LIMIT files are written and nothing further is attempted, no message and exit 0 (derived; consistent with "at most"; SPEC does not say whether reaching the limit exactly counts as hitting it).
- Duplicates by start offset: dedup in freeimage.c (seen bitmap, lines 56-58) happens before image_export_free, so a duplicate is not written and not counted. k with gaps unchanged. (read)
- Failed writes (e.g. directory in the way) are not counted (the counter is incremented only on success); SPEC is silent; reasonable. (read)

## Does every exporter go through the counter
- `grep png_out_write src`: callers only icon.c:119 and image.c:96; the definition png_out.c:135. libpng is used only in png_out.c (tester's grep, plus my grep shows no other caller). No path writes a PNG otherwise. (read)
- Chain entries and `_sel` PNGs (T-0011/T-0012) do not exist yet (main.c:216 prints "not exported yet"). The claim "covered by construction" is therefore a derived claim, and the tester also says it is not directly shown. Input for T-0011/T-0012: every PNG of a CICON entry, including `_sel`, must be written by calling png_out_write (no second writer); the return value -1 must be propagated to the exporter's return so main's exit code is non-zero; the exporter should stop or at least not report success after a refusal; the allocation/decode of an entry should preferably check before decoding (optional); a test with -DPNG_LIMIT=N that cuts in the middle of a chain (between the normal and the `_sel` PNG of one entry) is needed to show criterion 3 for these.

## -DPNG_LIMIT=0 under -Werror
- `png_written < (unsigned long)PNG_LIMIT` with 0 gives a type-limits warning, so a build with `-DPNG_LIMIT=0 -Werror` fails (tester reported, I derive it from the code line). Not relevant to the product: default 100000, 0 is meaningless, no criterion asks for it. Note only.

## Build-time override
- The `#ifndef` lets anyone building with `-DPNG_LIMIT=N` change the limit (read, png_out.h). Ticket criterion 1 asks for exactly this ("easy to change for tests"), so it is within the ticket. SPEC.md is silent on overriding. The released binary uses 100000 unless the packager passes the define; the risk is a packager or user building a different limit, including a very high one that removes the protection. Recommendation (owner decides): add one SPEC sentence, e.g. "PNG_LIMIT can be changed at build time for tests only; the released value is 100000", or alternatively no override and a test-only mechanism. Not a FAIL.

## Open SPEC points versus the code
- SPEC line 124 lists the values as recommendations awaiting owner confirmation; the code uses 100000 and 4096 consistently with line 55 and 54. No inconsistency.
- Worst case with the limit as built (derived): up to min(number of exportable objects, 100000) PNGs plus at most 4096 distinct free images, each up to 2048x2048 (16 MiB RGBA raw); the F2 case of 65535 G_IMAGE objects on one BITBLK is NOT bounded by 100000 (65535 < 100000), so it yields 65535 PNGs of up to 2048x2048 each, i.e. up to roughly 1 TiB of raw pixel data and tens of GB of PNG data depending on compressibility. This is a gap in SPEC wording, not a code defect against the text. Recommendation: either lower the limit, add a total output byte bound, or decide that same-BITBLK image objects are deduplicated (SPEC line 54 currently dedups only free images; objects are each exported). Owner decision.

## Honest evidence
- Tester evidence shows real runs: limit-5 builds give exactly 5 PNGs, exit 1, one message; default build normal files 100 PNGs exit 0. A check that can fail (the limit builds differ from the default). The realfiles failure is pre-existing (tester compared against the parent build). I did not rerun anything (read-only). (derived from evidence)
- Minor: the tests for the lowered limit are scratch builds of the tester, not part of the repository's check.sh. Criterion 2 is covered by the tester's manual run only; a permanent test is for the tester ticket T-0024 (noted by the tester).

## Verdict: PASS
No finding breaks the spec text or the criteria. Notes above are for the owner and for T-0011, T-0012, T-0024.
