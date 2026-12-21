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
  makes the open fail with a message. An existing regular file is overwritten. A symlink to a directory at the target name is handled
like any other symlink: the link is removed, a regular file is created in its place, exit code 0.
- Known limits (reviewed by security, severity low, not changed in the code):
  - An existing hard link at the output name is written through: the file is opened with
    `O_TRUNC`, so the shared inode is overwritten in place and every other name of it changes too.
    No `st_nlink` check is made. Only someone who can write to the output directory can set this
    up; on Linux `fs.protected_hardlinks` restricts hard links to foreign files. A hard link or a
    regular file swapped in between the `lstat`/`unlink` and the `open` behaves the same way.
  - `O_NOFOLLOW` covers only the last path component. If the `-o` directory (or one of its parent
    components) is itself a symlink, it is followed and the files are created in its target. The
    `-o` argument is the user's own input, not file-controlled, and directory creation and `stat`
    follow it too.
  - A later hardening step could open the output directory with `O_DIRECTORY|O_NOFOLLOW` and use
    `openat`; it is not planned for now.

## Hidden option

`--list-objects` (not in the help text) prints `objects: N` and one `<index> <type>` line per
exportable object instead of exporting. It replaces the old `RSC2PNG_LIST` environment variable,
which is removed.
