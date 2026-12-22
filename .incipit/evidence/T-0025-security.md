# T-0025 security review

Reviewed commit 1bdba6b (read: `git show 1bdba6b -- src/`), plus src/icon.c, src/image.c, src/png_out.c as built.
Verdict: PASS. No high or medium findings.

## Checklist

1. Arithmetic (read, src/png_out.c over_budget/png_out_reserve): px is `unsigned long long`
   from two `unsigned` operands, each capped at 0x7FFFFF by png_out_reserve (so px < 2^46).
   The check `px <= MAX_PIXELS - pixels_written` subtracts only while pixels_written <= MAX_PIXELS.
   pixels_written grows only in png_out_write after over_budget passed, by the same w*h, so it cannot
   exceed MAX_PIXELS. No signed arithmetic. Under the default MAX_PIXELS the counters cannot wrap.
   w or h above 0x7FFFFF: refused with "invalid image", -1. w or h of 0: reserve returns 0 (px=0 fits),
   but callers reject 0 beforehand (read: icon.c:37 and image.c:48), and png_out_write's
   valid_image check runs before the budget check. Not exploitable. Negative values are impossible,
   the parameters are unsigned and come from be16 reads. Both exporters validate w,h <= 2048 before reserve.
2. Order and TOCTOU (read): icon.c:109-120 and image.c:86-97 use the same ic.w/ic.h or im.w/im.h
   for reserve, malloc, decode and write. The file is held in memory (struct rsc data), read once, so
   there is no re-read. A refused image allocates nothing and decodes nothing.
3. Cost after the first refusal (read/derived): refusal sets the sticky `refused`, which the later calls
   check first, silently. Per object only image_locate/icon_locate (a few range checks), png_out_name
   and png_out_join (snprintf-class, under 5 KiB stack buffer) run: a few hundred ns to microseconds.
   65535 objects cost in the order of 0.1 s. No per-object 16 MiB allocation.
4. Message (read): format strings are constants. The path is built from the input file name and -o dir
   by png_out_name/png_out_join and printed with %s only (no format injection). w and h are printed
   with %u.
5. Symlink: reserve comes before open_output (read: png_out.c call order, over_budget in
   png_out_write is before open_output), so nothing is unlinked for a refused name.
6. Sticky flag and counters (read): static globals, no reset function, no setter; one run per process.
7. Overrides: `grep getenv src` finds nothing. MAX_PIXELS and PNG_LIMIT are `#ifndef` macros, build time only.
8. A failed write does not count (read): the counters are incremented only in the success branch.
   If over_budget refuses inside png_out_write, it also sets `refused`, which is the sticky state wanted.

## Denial of service with the limits as built (PNG_LIMIT 100000, MAX_PIXELS 8388608)

- Large images: total decode and PNG encode work is bounded by 8,388,608 pixels (32 MiB RGBA across the
  run, at most 16 MiB live at once). Seconds of CPU, output of a few MiB. Good; this is new and closes
  the 100000 x 4 Mpixel worst case.
- Many tiny images: D1 of T-0022 is NOT resolved by the pixel cap. 1x1 PNGs cost 1 pixel each, so about
  69,600 objects reachable in a 64 MiB file (below both caps) can still yield about 69,600 PNG files
  (each a full 4 KiB block: up to about 280 MB of disk, 69,600 inodes, per run in the output directory
  plus unlink/open/fsync-free writes, a few seconds). Severity: low (hardening, bounded, no memory
  or integrity impact; the user chooses the output directory). Follow-up suggestion: if the owner wants a
  tighter bound, lower PNG_LIMIT to about 10000 or add a minimum charge per file to the pixel budget
  (e.g. count max(w*h, 4096) pixels); this is a spec decision.
- Per-object error messages for malformed objects (not budget related) can still print up to 65535 lines
  to stderr; pre-existing, low.

## Notes

- pal/gem.pal and pal/nvdi.pal were swept into the commit; not a code issue, not reviewed.
- Colour icon paths (T-0010/T-0011) are not in this commit; they must call png_out_reserve with the
  final w,h before allocation (AC-8 of this ticket); review when they land.
- Runtime ASan/UBSan confirmation is the tester's; nothing here depends on it.
