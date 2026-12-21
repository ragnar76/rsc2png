# T-0004 security review

Reviewed (read): src/rsc.c, src/rsc.h, src/main.c (run_export, check_input, make_dirs). Attacker controls: the .rsc bytes, its file name, the environment (RSC2PNG_LIST), the -o path.

## Findings

No finding of severity high or medium.

### Checked and sound (read)
- Overflow: range_ok (rsc.c:28-40) tests count > ULONG_MAX/unit before multiplying, then off > size and bytes > size-off. No wrap. All header fields are 16-bit (parse_header, rsc.c:77-78), so counts and offsets cannot overflow unsigned. ob_spec is 32-bit and goes through the same range_ok (rsc.c:154), also on 32-bit unsigned long (m68k).
- Out-of-bounds reads: object table range is checked for nobs*24 (rsc.c:118) before the loop; each loop read is at o+6 and o+12..15, inside the 24-byte record (rsc.c:145-147). Header read happens only after size >= 36 (rsc.c:180). Count 0 skips the checks and the loop (rsc.c:139) and cannot cause a read.
- Allocations: data = real file size, <= 64 MiB (rsc.c:54, 59); items <= 65535*24 bytes and bounded by size/24 (rsc.c:141). Size 0 gives malloc(1), then the header check fails cleanly.
- read_file: size comes from ftell, the read is capped at r->size, so a file that grows between ftell and fread cannot overrun. A file that shrinks gives "short read". Pipes, FIFOs and directories fail at fseek/ftell or the size test, with a message.
- Leaks: every failure path after memset goes through rsc_close (free data and items). fclose is called on all paths in read_file. In list_objects nitems is set only at the end and items are freed by rsc_close.
- 16-bit truncation: type is masked with 0xFF (ob_type high byte is extended type) - correct. Truncation of offsets is inherent to the format and checked at full 32-bit width for ob_spec.
- sprintf(field[48]) (rsc.c:155): worst case about 41 bytes, so no overflow.
- No struct casts of the buffer; accessors are byte shifts with unsigned long promotion (no signed shift overflow).

### Low / hardening (notes)
1. [low, read] rsc.c:155 uses sprintf into a fixed buffer. It is safe today; snprintf would keep it safe if the text changes. No ticket needed; fold into the next ticket that touches rsc.c.
2. [low, read] RSC2PNG_LIST (main.c:193): environment-controlled behaviour in a public tool. Effect: prints object index and type to stdout and changes the exit code to 0. No file, path or memory effect; no secrets. Acceptable as a test hook. Suggest it is documented as a debug/test hook in docs, or removed or replaced by a hidden option once the export exists (a script that sets it by accident would see exit 0 with no PNG output). Follow-up: make the owner/architect aware in the export ticket.
3. [low, derived] check_input opens the file and rsc_open opens it again (TOCTOU). Harmless: both only read and rsc_open validates its own data.
4. [low, derived] Header fields frstr, string, imdata, nstring and rssize are only checked as offsets <= size, not as tables. Nothing uses them yet, so this is safe now. Later users must not trust them.

## Requirements for later tickets (derived)
- G_ICON / G_IMAGE: the structure range check only covers the 34/14-byte record. ICONBLK is 34 or 36 bytes in real files (open question in the research note): the ticket that reads it must check the real record length. Pixel data (ib_pmask, ib_pdata, bi_pdata) and the mask are pointers/offsets from the file: check each as range_ok(size, off, ((w+15)/16*2)*h, 1) with w, h taken from the file, computed in unsigned long with overflow checks (w*h up to 65535*65535 wraps on 32-bit). Reject w or h = 0 and cap the size of the output image before allocating the RGBA buffer (w*h*4).
- Text/label offsets (ib_ptext, etc.) must not be dereferenced as C strings without a bounded search for NUL inside the file.
- G_CICON: ob_spec is an index, not an offset (listing correctly skips range check). The CICON table must be located and bounded; the `next` chain must be limited (visited count <= file size / minimum record size or cycle detection); each plane size = ((w+15)/16*2)*h*planes with overflow checks; the number of planes must be validated (1..32 allowed values) before use as a shift or multiplier.
- Output file names must be derived from object index only (never from file content); -o directory creation uses mode 0777 under umask, and writing must not follow a pre-existing symlink if that matters (decide in the export ticket).
- AC-6 sanitizer runs: tester evidence already covers the listing; the later tickets need their own fuzz-ish truncation cases.

## Verdict
PASS: no read finding of severity high or medium.
