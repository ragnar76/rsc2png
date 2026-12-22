# T-0010 security review

Reviewed: src/cicon.c, src/cicon.h, list_cicon/list_objects in src/main.c (commit d735c22,
`git show d735c22 --stat`: cicon.c, cicon.h, main.c, ticket, decisions). Helpers read:
rsc_range_ok, rsc_be16/be32 (src/rsc.h, src/rsc.c), RSC_MAX_FILE = 64 MiB (rsc.c:15, :54).
Results of tester and auditor not relied on; I read every path. No code was run (read-only shell).

Verdict: PASS. No high or medium finding.

## Checklist

1. Offsets, counts, sizes (all `read`)
   - Accessors are byte-wise (rsc.h:21-30); no struct overlay, no casts of the buffer (item 6).
   - Table offset: rsc_range_ok(size, rssize, 2, 4) before reading rssize+4 (cicon.c:177); the
     value 0 and -1 are rejected (180). table_count checks every long with rsc_range_ok (161).
   - record_head: rsc_range_ok for the 38-byte head (67) before any read. w,h are 16 bit;
     m = ((w+15)/16)*2 <= 8192 (73); m*h via mul_ok, max 8192*65535 = 536,862,720 (fits 32 bit
     too); 2*m + 50 via mul_ok/add_ok (54-59); whole pre-area checked against the file (75). The
     2048 cap is applied later (check_size) but is not needed for safety: every use is
     overflow-checked or range-checked first.
   - entry_scan: header range check (120) before reading planes/sel (123-124). planes is up to
     65535 and is NOT validated before the multiplication, but the multiplication is mul_ok
     (126) so there is no overflow even on 32-bit unsigned long; entry_size uses add_ok (86-88);
     the total is range-checked (127) before entry_extents does any unchecked add (97-107).
     Order of checks is correct: overflow check first, range check second, extents last. All
     extents are therefore inside [off, off+size) which is inside the file.
   - walk_records: cap = size/50+1 (191) bounds the table count before the malloc (195);
     max alloc about 64 MiB/50*8 = 10 MB. Count 0 handled (malloc(1)).
   - parse_entries: count <= 256 enforced by check_size (275) before the malloc
     count*sizeof (309); alloc <= about 28 KB per object.
   - Unsigned arithmetic only; no signed conversion of file values. `(size_t)h.count` after the cap.

2. Loops and cost (`read`)
   - table_count: advances 4 per step, ends at file end: <= 16M steps, once per file.
   - record_end entry loop: count is up to 2^32-1 (not capped there), but each step adds >= 22
     bytes (CI_HEAD) or entry_scan fails at the file end, so at most size/22 (< 3M) steps in
     total over all records (records are consecutive, pos only moves forward). next_res is not
     followed, so cyclic chains cannot exist; a visited-offset check is not needed.
   - Record starts are stored in t->rec (array); objects index it. No re-walk per object. Per
     object cost <= 256 entry scans; 65535 objects -> <= 16.7M scans, fractions of a second.
     No quadratic behaviour.
   - Memory in total: rsc buffer <= 64 MiB + t->rec <= ~10 MB + one cicon (<= 28 KB) at a time
     (freed per object in list_cicon). Bounded.

3. Allocations and leaks (`read`)
   - t->rec: freed in cicon_table_close (226); NULL on all error paths of cicon_table_open
     (214 sets NULL first). malloc failure sets err, rec NULL, n 0.
   - c->entries: cicon_parse sets NULL first; every failure path after the malloc calls
     cicon_free (313-316); the "out of memory" path has NULL. success path freed by caller
     (list_cicon 249). Failure in locate leaves NULL. No leak, no double free (free sets NULL).
   - entries are malloc'ed uninitialised but only c->entries[0..c->n) is read, and c->n is set
     only after entry_scan fully succeeded for that entry (256).

4. Output (`read`) list_cicon and all messages print only numbers (%u/%lu) and fixed text.
   skip() prints it->index and fixed reason strings (t->err, err are literals). No file bytes
   are echoed.

5. Hidden option (`read`): no getenv in cicon.c or main.c (grep of both returned nothing
   relevant; main.c read in full). It only reads the input and prints to stdout/stderr; the
   output directory is not created for it only if... note: prepare_outdir still runs before
   run_export when -o is given (main.c:329), which is pre-existing behaviour, not new.

6. Alignment, conversions (`read`): byte accessors only; pointer `r->data + off` is formed only
   after rsc_range_ok. No pointer arithmetic beyond the file. 16 bit values are promoted to
   unsigned. be32 results are unsigned long, never converted to int/signed.

7. Skip paths (`read`): per-object state lives in locals/struct cicon, re-initialised in
   cicon_parse (301-303). The shared state is the const table: after a broken record i, t->n
   = i+1 (202), later indices are rejected by `spec >= t->n` (288). The broken record itself
   is re-checked by record_head and entry_scan per object, so it also skips. Nothing leaks
   from one object to the next.

8. Guarantees for T-0011
   May rely on, for every object for which cicon_parse returns 0:
   - c->w, c->h in 1..2048 (check_size 271-274); c->n <= 256; c->entries valid for [0,n).
   - for every entry with valid == 1: planes in 1..8; data_len = planes*m, mask_len = m with
     m = ((w+15)/16)*2*h computed from the same w,h (so data_len is consistent with the
     extents; no further size arithmetic is needed); data, mask (and the sel extents if
     has_sel) lie fully inside the file (the whole entry range was checked at 127).
   - sel_mask extents equal the normal mask extents when the entry names no selected mask.
   Must not rely on:
   - entries with valid == 0 (planes 0 or > 8): the extents are inside the file but the
     entry must be skipped (it counts in c->defects, a message was already written).
   - the exporter still needs its own MAX_PIXELS check (w*h up to 4,194,304; times a
     bytes-per-pixel factor for the RGBA buffer: do the multiplication in size_t with a
     cap check, as 2048*2048*4 = 16 MiB is fine but the factor must come from a cap, not
     from the file).
   - the file pointers inside CICON (col_data, col_mask, next_res) are ignored by design;
     the exporter must use only the extents, not re-read those fields.
   - the buffer is not zero-filled beyond c->n; the extents may overlap other structures
     (data of the record is in the file, but its content is arbitrary: decode must stay inside
     [off, off+len)).
   - cicon_parse can return 0 with c->n == 0 (count 0): the exporter must treat it as nothing
     to export (not as an error of the program).

## Findings

None of severity high or medium.

- L1 low, `read`: a file with 65535 G_CICON objects and an unusable table writes one stderr
  line per object (cicon.c:233-237): about 65535 lines, bounded, no action. No ticket.
- L2 low, `derived`: record_end has no explicit upper limit of the entry count, termination
  rests on the forward progress argument above. It is correct as written. A comment exists
  (145); a regression test with count 0xFFFFFFFF and a short file would pin it (tester).
- L3 note, `read`: the table values (the longs up to -1) are only counted, never used as
  offsets; record starts come from the sequential walk. This is a spec/research matter
  (docs/research/colour-icons.md), not a security issue.
- Note for T-0011: the allocation of pixel buffers must use size_t arithmetic with the
  caps above (see 8).

Commands read: `git show d735c22 --stat`; files read with the Read tool; grep of
RSC_MAX_FILE and rsc_range_ok in src/rsc.c.
