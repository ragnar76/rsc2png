# T-0013 security review (free image export)

Scope read: src/freeimage.c, src/image.c (export_source, image_locate, image_export_free), src/rsc.c (rsc_range_ok, check_table, list_objects), src/main.c lines 215-252, src/png_out.c (open_output, png_out_write). Implementer commit 2d8ebfd; no later source change (tester/auditor commits touch tests and evidence only). Not run; all by reading.

## Checklist results (all read)

- Table range: rsc.c:123 check_table(frimg, nimages, 4) rejects table below 36-byte header (count != 0) and outside the file; rsc_range_ok (rsc.c:28-40) guards count*unit overflow and off+bytes. Entry read freeimage.c:52 stays inside the checked table (k < nimages).
- Pointer: freeimage.c:54 rejects off < 36 and any 14-byte BITBLK not fully inside the file. Off is therefore < size.
- BITBLK fields: image_locate (image.c:37-58) re-checks 14 bytes, rejects wb == 0 / h == 0, wb*8 and h above 2048, then rsc_range_ok(size, pdata, wb*h, 1) with wb*h <= 256*2048. All unsigned long arithmetic, no overflow. RGBA allocation w*h*4 <= 16 MiB, size_t, malloc checked (image.c:92-94). Decode reads only within the checked extent.
- Bitmap: size (r->size>>3)+1 (freeimage.c:19), calloc checked (line 71). Indexes are file offsets that are < size (free pointers checked at line 54 before seen_get; object specs checked in rsc.c:154 for G_IMAGE), so byte index <= (size-1)>>3 < allocation. No write outside the bitmap. Max 8 MiB.
- Dedup granularity: only the BITBLK start offset is marked, not the 14-byte range. Two pointers to overlapping but different offsets (o and o+1) are treated as different images and both exported. No memory-safety effect, only the DoS point below. The skipped path (seen_get true) reads nothing but the table entry.
- Error paths: seen freed on the normal path; no early return between seen_new and free (line 81). export_source frees rgba on every path after malloc; failed png_out_write drops the partial regular file (png_out.c:78-84, 133). Names built from the rsc basename and k only (png_out_name with src->index); path and name buffers are size-checked by png_out_name/png_out_join. open_output is the shared policy (lstat symlink unlink + O_NOFOLLOW, 0666 subject to umask), unchanged, reviewed in earlier tickets.
- Failure mode: a bad entry gives a message and rc 1, other entries still exported; table-level defects fail in rsc_open. Not fail-open.
- main.c:241 condition nitems==0 && nimages==0 is safe; a nimages>0 file whose entries are all bad exits 1 via rc.

## Findings

F1 (low, read, DoS / resource exhaustion, no memory-safety defect): FREEIMAGE_MAX caps at 4096 exports but each can be a 2048x2048 image (16 MiB RGBA buffer, deflate of 4M pixels) built from the same 512 KiB data region, because data extents may overlap freely and only the BITBLK start offset is deduplicated (freeimage.c:56-58). A hostile file of about 20 KiB (4096 table entries of 4 bytes plus 4096 distinct BITBLK offsets of 14 bytes, e.g. offsets shifted by 1 or one 14-byte record each; pdata pointing at one 512 KiB block, 512 KiB of file) can force 4096 PNGs. Derived estimate: about 0.3-1 s CPU each (about 20 min to 1 h total) and up to roughly 1-2 MB per PNG for noisy data (about 4-8 GB disk, up to double that if pixel noise is worst case). Memory stays at about 16 MiB plus the file at any time.
F2 (low, read, same class, pre-existing T-0007 path, now also relevant): export_all (main.c:222-231) has no dedup and no cap. nobs <= 65535 (24 bytes each, 1.5 MB file) G_IMAGE objects all pointing at one 2048x2048 BITBLK give 65535 PNGs, about 16x the free-image worst case (hours of CPU, possibly 60-130 GB disk). G_ICON/G_CICON go through the same pattern (CICON chains not reviewed here, T-0008 scope).
Both are exploitable only when a user runs the tool on a hostile file with a writable disk; there is no privilege boundary crossed and nothing corrupts memory, hence low, not medium.

## Recommendation (not blocking)

Follow-up ticket for the architect: put a global limit into SPEC section 5/9, either a cap on the total number of PNGs (for example 4096 across objects and free images) or a cap on total output bytes / total pixels (for example 1 Gpixel), plus an exit message when hit. Cheaper partial mitigation: deduplicate by BITBLK content (pdata, wb, hl) instead of start offset. Owner decision, since it changes spec behaviour.

## Verdict

PASS. No read finding of severity high or medium. Findings F1 and F2 are low and proposed as a follow-up spec/limit ticket.
