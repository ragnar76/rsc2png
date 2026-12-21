# Mono G_ICON export and output file policy

## G_ICON (SPEC section 5, "Mono pixels" and "Mono pixel size")

- File name: `<rsc-name>_<object index>_icon.png`.
- Size: width = `ib_wicon`, height = `ib_hicon` (pixels). `ob_width`, `ob_height`, `ib_xicon`,
  `ib_yicon`, `ib_char` and all text fields are ignored; `ib_ptext` is never dereferenced.
- Data and mask rows are `((ib_wicon+15)/16)*2` bytes, MSB first; padding bits are not output.
- Pixel: mask 0 gives (255,255,255,0); mask 1 and data 1 gives (0,0,0,255); mask 1 and data 0
  gives (255,255,255,255).
- Checks before any read: the 34-byte ICONBLK (the 36-byte variant only adds an unused word) lies
  in the file; width and height are not 0 and not above `ICON_MAX_SIDE` (2048, so the RGBA
  buffer is at most 16 MiB); `ib_pdata` and `ib_pmask` each lie in the file for
  `stride * height` bytes (`rsc_range_ok`, unsigned long arithmetic, no wrap on 32 bit). A
  failing icon gives a message on stderr, no PNG, and exit code 1; the other objects are still
  exported.
- Objects of other types are skipped with a note on stderr until their exporters exist.

## Output file policy

- The file name derives only from the rsc file name and the object index.
- A symlink at the target name is never followed: it is removed (the link only, never its
  target) and the file is created anew with `O_NOFOLLOW`, so a link planted between the two steps
  makes the open fail with a message. An existing regular file is overwritten.

## Hidden option

`--list-objects` (not in the help text) prints `objects: N` and one `<index> <type>` line per
exportable object instead of exporting. It replaces the old `RSC2PNG_LIST` environment variable,
which is removed.
