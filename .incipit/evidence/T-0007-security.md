# T-0007 security review (G_IMAGE export)

Reviewed (read): src/image.c, src/image.h, src/rsc.c, src/rsc.h, src/png_out.c, src/outname.c, src/main.c.
`git log --oneline -- src` (read): last src change is d06cc47 (T-0007); no later source commit.
Not relied on: tester and auditor results. No program was run.

## Attacker-controlled data
The .rsc bytes: ob_type, ob_spec (object table), BITBLK bi_pdata, bi_wb, bi_hl; the input file name (stem goes into the output name); the -o path.

## Checklist (T-0004 / T-0006 requirements)
- 14-byte BITBLK range check before any field read: PASS (read). image.c:34 `rsc_range_ok(size, spec, 1, 14)` precedes the reads at 36-39. rsc.c:154 already checks the same at listing time.
- bi_pdata extent: PASS (read). image.c:46 `rsc_range_ok(size, pdata, stride*h, 1)`. rsc_range_ok (rsc.c:28-40) works in unsigned long, tests count > ULONG_MAX/unit, then off > size and bytes > size-off, so there is no wrap. stride*h is at most 256*2048 because of the cap at line 42, so the product cannot overflow even on 32 bit. pdata is a 32-bit value held in unsigned long (rsc_be32).
- Zero width/height rejected: PASS (read, image.c:40). The cap is 2048 px per side (line 42). `wb*8ul` is computed in unsigned long, wb <= 65535, so no overflow. RGBA is at most 2048*2048*4 = 16 MiB (line 84). malloc is checked (line 85). size_t is >= 32 bit, so no wrap.
- Odd bi_wb: PASS (read). stride = wb bytes, w = wb*8. The read index is row[x>>3] with x < wb*8, so it is at most wb-1, inside the row. The row start is y*stride with y < h, so the last byte read is below stride*h, which is the range-checked extent. Odd wb therefore cannot cause an out-of-range read. Whether odd wb should be accepted is a spec question (auditor note), not a safety question.
- Ignored fields (bi_color, bi_x, bi_y, ob_width, ob_height) are never read, so they cannot influence memory access. PASS (read).
- Error paths: PASS (read). image_locate returns before any allocation. rgba is freed on every path after malloc (line 89). There are no file handles in image.c. png_out_write: encode() frees rows and destroys the png struct after longjmp (`rows` is volatile). The FILE is always fclose'd. A partial file is removed only if it is a regular file (drop_partial).
- export_all continues after an object error: PASS (read, main.c:221-229). Each object is independent (struct image is local, rgba is local and freed). Nothing is carried over and there is no reuse of freed memory. rc becomes 1 if any object failed. Exit code is 0 or 1. Note the skipped-CICON path returns 0 (T-0011).
- png_out_name / png_out_join: PASS (read). snprintf with a size and a result check. The stem alone must be < size, which bounds the (int) cast. The name buffer is 512, the path buffer 4608. An overlong path or name is a clean error. The stem is taken after the last / or \, so no traversal comes from the file name. `name` contains no separator, so the join cannot leave outdir.
- Skipped G_CICON path: PASS (read, main.c:215). It prints only the index and type taken from the object table (both range-checked at rsc.c:144-146 as part of the 24-byte object record). It reads no file-controlled data beyond that and does not dereference ob_spec for CICON (rsc.c:151). The index/type values are printed with %u (no format string issue).
- List allocation: nobs*24 is range-checked against the file (check_table); items malloc is bounded by nobs (<= 65535) and checked.
- Output file policy: same helper open_output for icons and images (png_out.c:93). A symlink at the target name is removed (link only), then open with O_NOFOLLOW, so a planted link makes the open fail. Mode 0666 & umask. No secrets in code or messages.

## Findings
1. low, read: hard-link write-through. open_output uses O_TRUNC on an existing regular file. If the target name is a hard link to another file, that file's content is overwritten (png_out.c:101). Hard links cannot be detected by lstat alone (st_nlink > 1 could be refused). Requires an attacker who can pre-create links in the output directory; same as the T-0006 note.
2. low, read: a symlinked directory component, or a symlinked -o directory, is followed (only the final component is protected by O_NOFOLLOW); main.c make_dirs/prepare_outdir use stat. The user chooses -o, so this is within the trust model. Same as T-0006.
3. low, derived: TOCTOU between lstat/unlink and open. It is closed for the final component by O_NOFOLLOW (the open fails instead of following). Remaining effect is denial of a single file only.
4. low, read: drop_partial uses stat (follows links) and then remove(path); a swapped-in link would be removed as a link, never its target, so this is harmless. Note only.
5. note: odd bi_wb accepted; whether that matches the spec is for the owner, not a security matter.

No high or medium finding. AC-6 under ASan/UBSan was not run by me; by reading, every file-derived value is bounded before use, so a clean failure is expected (tester can confirm).

Suggested follow-up (optional, low): one hardening ticket for items 1 and 2 (refuse st_nlink > 1 targets, document that -o symlinks are followed), shared with T-0006.

Verdict: PASS
