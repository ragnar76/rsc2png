# T-0006 security review (mono G_ICON export)

Verdict: PASS. No high or medium finding.
Read: src/icon.c, src/icon.h, src/main.c, src/png_out.c, src/rsc.c (range_ok, object table check), src/rsc.h.

## Requirements from T-0004-security.md / criterion 6

- ICONBLK record range: icon.c:60 `rsc_range_ok(size, spec, 1, RSC_ICONBLK_SIZE)` (34 bytes) before any field read. Highest field read is IB_HICON at 24..25, inside 34. [read]
- pdata/pmask: icon.c:46-52 range_ok(size, off, stride*h, 1) for each. stride <= 256, h <= 2048, so the product is <= 512 KiB and cannot wrap even with 32-bit unsigned long. range_ok itself has the `count > ULONG_MAX/unit` and `off > size` / `bytes > size-off` checks (rsc.c:28-40). pdata/pmask are 32-bit values read into unsigned long, no sign issue. [read]
- w==0 or h==0 rejected (icon.c:37); w,h > 2048 rejected (icon.c:39, icon.h:12). Check happens before any allocation or read of bitmap data. [read]
- RGBA buffer: w*h*4 <= 16 MiB, computed in size_t, malloc result checked (icon.c:131-133). [read]
- Decode reads: bit_at(row, x) with x < w, row has stride >= ceil(w/8) bytes, within the checked extent. No OOB read. [read]
- ib_ptext and other text offsets are never read (only offsets 0, 4, 22, 24 are used). [read]
- Only offsets, no pointers into the file are followed; no cyclic chain here (mono icon has none). [read]

## Output path and file policy

- File name derives only from rsc path and the object index via png_out_name (name buffer 512, path buffer 4608, snprintf with truncation check in join_path). No file-controlled string enters the path. [read]
- open_output (png_out.c:93-108): lstat; a symlink at the name is unlinked (the link, not the target), then open with O_NOFOLLOW. Planted symlink in the window makes open fail (ELOOP), fail-closed with a message. [read]
- Mode 0666 & umask: normal for an exported image; no wider than needed for a user-visible output. [read]
- Failure: png_out_write returns -1, message, partial file removed only if a regular file (drop_partial). Exit code non-zero via export_all. Fails closed. [read]
- RSC2PNG_LIST env hook removed; replaced by hidden `--list-objects` option, which only prints index/type and writes nothing. No environment influence on behaviour remains in main.c. [read]

## Decision on the two open points

1. Hard link at the output name: DOCUMENT ONLY, no st_nlink check or unlink-before-create. Reasoning [derived]: creating a hard link needs write access to the output directory, so the attacker can already replace or delete the file there. On Linux, fs.protected_hardlinks (default on) blocks linking files the user neither owns nor can write. Unlinking regular files before create would also break the legitimate "overwrite existing output" behaviour and its inode/permissions, and an st_nlink check races as well. The symlink policy (criterion 7) is met. Document the limit in docs/mono-icon-export.md: "an existing regular file, including one with several hard links, is overwritten in place". Severity: low.
2. Window between lstat/unlink and open covered only by O_NOFOLLOW: ACCEPTABLE. O_EXCL would make every re-run fail on existing output (or require unlink of regular files, see above). The only race that redirects a write to a foreign target is a symlink planted in the window; O_NOFOLLOW closes exactly that (open fails). Swapping a regular file or hard link in the window is the same as point 1. Severity: low.

## Notes (low, not blocking)

- drop_partial uses stat (follows links) then remove(path): it removes only the name, and only when the target is a regular file. Harmless. [read]
- Parent directory components (-o path) are followed through symlinks; that is the user's own argument, not file-controlled. [derived]
- Pointer-aliasing of data and mask to the same region is allowed and harmless (read-only). [derived]
- No new dependencies (libpng was already in T-0003). [read]
- ASan/UBSan: not run by me (read-only shell); tester evidence covers it.
