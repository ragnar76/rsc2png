# T-0032 security review

Commit 723db92 (read via `git show 723db92`); files read in full: src/png_out.c, src/cicon_export.c (100-202), src/main.c (230-343). `grep png_out_reserve src` read.

## Findings

No high or medium findings.

1. Reordering (read). export_one order: image_bind (range checks vs file size), make_path, png_out_reserve, build_lut, write_image (malloc, decode, png_out_write). Nothing is allocated or decoded before the budget check; build_lut works on the stack image, no heap. png_out_write still calls over_budget itself (png_out.c:172), so a write is budget-checked even without a prior reserve. Counters: png_written and pixels_written are increased only in png_out_write after full success (png_out.c:186-187). reserve and write use the same over_budget (PNG_LIMIT, then MAX_PIXELS with a subtraction form that cannot overflow). Reserve does not count, so there is no double counting and no never-counting. The check order is unchanged from before; the only difference is that reserve now comes after make_path and before build_lut. No image passes that the old code refused. The one extra effect: an image whose build_lut fails now first goes through reserve, which only checks and cannot change counters. Reserve cannot refuse a later image that write would accept (same predicate).
2. Error paths (read). export_one returns without allocation on every path before write_image. write_image: malloc failure returns -1 with nothing held; otherwise rgba is freed once after png_out_write regardless of result. No leak, double free or use after free. -1 propagates through export_entry to cicon_export, which breaks out, calls cicon_free(&c), and returns -1; export_all sets rc=1. The loop condition `!png_out_refused()` ends the loop; cicon_table_close(&t) is after the loop and always runs. rsc_close runs in run_export.
3. F1 (read). png_out_written returns unsigned long, read-only. The message uses a fixed format with opt->input as a %s argument: no format-string issue. Arbitrary path bytes are echoed to stderr, as with the existing messages (note, low, same as before). F1 applies only if rc == 0 and not list_only, so no second message after a defect. Exit paths are 1 on every failure.
4. State (read). The counters and flag are static, process-global. main handles exactly one input file per run (opt.input, one run_export), so the budget is per run, which is consistent with SPEC. png_out_refused is read-only.
5. Unreported later defects (derived from the code). After a limit refusal the loop stops, so later objects get neither parse nor decode. Later parser defects (cicon_parse) are not reported; exit is already 1 and the limit message is given. No file-level or memory-safety check is skipped: rsc_open validation happens before export_all. freeimage_export_all still runs after the stop, but image.c:91 calls png_out_reserve first and the sticky flag refuses it silently, before any allocation or decode (read, grep).
6. Worst case (derived). Per hostile file, expensive work (build_lut, malloc <= 16 MiB, decode, encode) is done only for images that passed the budget: at most 10000 PNGs and 2^23 pixels in total (at most 128 MiB of RGBA decoded in sum, 16 MiB at a time). After the first refusal there is no further build_lut, make_path or decode work for entries (L1 of T-0011 resolved for cicon entries). What remains: the parser walk over all objects before export (cicon_parse is skipped for later objects after refusal, so only the part before it), per-entry make_path+reserve for entries of the same object until the loop breaks (it breaks on the first -1, so none), and L2: up to 16.7M stderr lines from invalid entries in parser messages (unchanged, parser, out of scope).
7. Types (read). `unsigned long png_out_written(void)` and `int png_out_refused(void)` in png_out.h match the definitions. No new dependencies.

## Notes (low, no ticket required)
- L2 stderr flood from invalid entries remains (T-0011 L2).
- Message echo of raw path bytes: unchanged behaviour.

Verdict: PASS.
