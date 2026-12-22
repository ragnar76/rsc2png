# T-0033 security review

Scope: commit 57d0037, src/cicon_export.c (plane_repeat, local `seen`). Read with `git show 57d0037 -- src/cicon_export.c` and the Read tool on src/cicon.c and src/cicon_export.c.

## Result: PASS (no high or medium finding)

## Checklist

1. Shift (read). cicon.c:125 sets `valid = planes >= 1 && planes <= CICON_MAX_PLANES` (8). cicon_export.c:211 skips every !valid entry before plane_repeat. So planes is 1..8 at the shift, and `planes & 15u` is < 16 anyway: count always < 32, no UB. `seen` is an unsigned local, initialised to 0 (line 198). No other path sets valid.
2. Skip path (read). Before the check there is no per-entry allocation. `continue` goes to the for-loop increment, so no endless loop. rc = -1 gives a non-zero return. cicon_free(&c) runs once after the loop (line 222). The table is not touched in this function. The only early exit is the existing `break` on an export_entry failure, which still reaches cicon_free.
3. Message flood (read/derived). The message is fixed-format, with `%u`, `%lu` and `%u` fed numeric values only (object index, k+1, planes 1..8). No file-supplied bytes are printed, so there is no format-string issue. At most one message per valid entry. The parser caps entries at CICON_MAX_ENTRIES per object, and only 8 entries can be exported, so at most (count - 8) repeat messages per object. The worst case is the same class as T-0010 L2 and T-0011 L2. An invalid entry already gets one message from the parser, and a valid entry now gets at most one of its own, so the per-entry maximum is unchanged. The worst-case line count per file does not rise above the existing bound (objects x entries). It is bounded, and it is a low note only (stderr volume).
4. Budget (read). A skipped entry never reaches export_entry, so there is no image_bind, make_path or png_out_reserve call, and no PNG or pixel accounting. A repeat cannot bypass or use up a limit. The T-0032 refusal stop is `break` inside export_entry's failure path and is unchanged. Skipped entries cost only a bit test and one message.
5. Name collisions (derived from the names `<rsc>_<index>_cicon_<N>bit[_sel].png` and the new check). Within one object, N is now unique per exported entry, so two entries can no longer write the same name. Different objects have different indices, so they differ too. The overwrite from T-0011 F3 is closed. Remaining possibility, as before and out of scope: two different .rsc inputs with the same name in the same outdir.
6. Types (read). `unsigned` bitmask, `size_t k`, `%lu` with an `unsigned long` cast. No new size arithmetic from file values. `x->it->index` is printed with `%u` as in the existing messages.

## Notes (low, not blocking)
- N1: stderr volume per hostile file is bounded but large (same class as T-0010 L2 and T-0011 L2). No new ticket needed.

I did not run the product; findings are from reading the code.
