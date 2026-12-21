# T-0006 security re-review (mono G_ICON export), independent pass

Verdict: PASS. No high or medium finding. The earlier T-0006-security.md was not relied on; all points below were re-read in the source.
Read: src/icon.c, src/main.c, src/png_out.c, src/outname.c, src/rsc.c, src/rsc.h. Shell was read-only; ASan/UBSan not run by me (tester evidence covers it).

## Checklist from T-0004-security.md / criterion 6

- ICONBLK length: icon.c:60 rsc_range_ok(size, spec, 1, RSC_ICONBLK_SIZE=34) before any field read; fields used are at offsets 0, 4, 22, 24 (max byte 25), inside 34. A 36-byte record is not required, bytes 34/35 are never read. [read]
- Object-table pass (rsc.c:151-158) already checks the same 34-byte range for G_ICON; table itself bounded by check_table (nobs*24 within file). [read]
- ib_pdata / ib_pmask: icon.c:46-52 rsc_range_ok(size, off, stride*h, 1); stride <= 256, h <= 2048, product <= 512 KiB in unsigned long, no wrap on 32 bit. rsc_range_ok (rsc.c:28-40) guards count*unit overflow and uses off > size / bytes > size-off (no off+bytes sum). [read]
- w == 0 or h == 0 rejected (icon.c:37); > 2048 rejected (icon.c:39). Checked before any allocation. [read]
- RGBA buffer: w*h*4 <= 16 MiB in size_t, malloc checked (icon.c:131-133). Pointer arithmetic in decode uses size_t / unsigned long. [read]
- Decode reads bit_at(row, x), x < w, row length stride >= ceil(w/8): in range. data and mask may overlap; read-only, harmless. [read]
- ib_ptext and other text offsets never read. [read]
- Input file bounded to 64 MiB (rsc.c:15, 54); fread result checked. [read]
- Error paths: icon_export frees rgba on all paths after malloc; locate/name errors return before malloc; no handle leak (png_out_write closes fp; fdopen failure closes fd). [read]

## Output file policy

- Name: "<stem>_<index>_icon.png". stem_of (outname.c:12-22) takes the part after the last '/' and '\\', so the stem cannot contain a path separator; the fixed suffix means the result is never "." or "..". Odd bytes (newline, control characters, leading '-') stay inside one file name component; the path starts with outdir/ or is a relative name that begins with a stem, and a stem starting with '-' is only a name for open(), not an option. Length limits checked (outname.c:39-41, icon.c:109). No file-controlled string enters the name; the index is the table index. [read]
- open_output (png_out.c:93-108): lstat; symlink -> unlink the link only; open(O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW, 0666). A link planted between lstat/unlink and open makes open fail with ELOOP: fail-closed. A dangling symlink is removed, not followed (so no file creation at its target). [read]
- Mode 0666 & umask: the normal rule for exported images, no setuid bits, no wider than the user's umask. low/none. [read]
- TOCTOU: only symlink planting can redirect a write; O_NOFOLLOW closes it. Replacement by a hard link or a regular file in the window, and an existing hard link at the name, give write-through to the linked inode. Needs write access to the output directory, which already lets the attacker replace the file; fs.protected_hardlinks restricts links to foreign files on Linux. low, document only (as the earlier review concluded). [derived]
- O_NOFOLLOW only covers the last component. If the -o directory itself is a symlink, files are created inside its target: this is the user's own argument and expected behaviour (make_dirs/stat follow it too). Not file-controlled. low note. [read]
- drop_partial (png_out.c:78-84): stat then remove; only removes the name and only when the target is a regular file; a never-created or foreign special file is not touched. Small stat/remove race could delete a regular file the attacker swapped in at that name, but they already control the directory. low. [read/derived]
- Failure: any write error gives a message, non-zero exit (export_all sets rc = 1), partial file removed. No fail-open. [read]

## --list-objects replacing RSC2PNG_LIST

- main.c:111 hidden flag parsed from argv only; prints "index type" of already validated items and writes no file. The environment no longer influences behaviour (no getenv in src/ main.c). Hidden but harmless: no privilege, no extra input path. Being undocumented in --help is acceptable for a test hook. [read]

## Notes (low, no FAIL; suggested follow-ups)

- Document the hard-link and symlinked -o directory behaviour in docs/mono-icon-export.md (docs owner).
- Optionally, a later hardening ticket could open the output directory with O_DIRECTORY|O_NOFOLLOW and use openat; not needed for this ticket.
- No new dependencies (libpng from T-0003).
