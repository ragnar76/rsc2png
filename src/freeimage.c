/*
 * freeimage.c - free images: the table at rsh_frimg holds rsh_nimages 32-bit
 * file offsets of BITBLK records that no object refers to. This feature is
 * kept in this one file; removing it means dropping this file and the single
 * call in main.c. The table itself is range-checked by rsc_open (file-level);
 * each pointer and BITBLK is checked here (object-level: that image is skipped).
 * License: GPL-3.0-or-later.
 */
#include <stdio.h>
#include <stdlib.h>

#include "freeimage.h"
#include "image.h"

/* One bit per file byte offset: BITBLKs already used. Size is bounded by the
 * file size (<= 64 MiB / 8). NULL on out of memory. */
static unsigned char *seen_new(const struct rsc *r)
{
    return calloc((r->size >> 3) + 1u, 1);
}

static int seen_get(const unsigned char *seen, unsigned long off)
{
    return (seen[off >> 3] >> (off & 7u)) & 1;
}

static void seen_set(unsigned char *seen, unsigned long off)
{
    seen[off >> 3] |= (unsigned char)(1u << (off & 7u));
}

/* Mark the BITBLKs of the G_IMAGE objects (their offsets are already checked). */
static void mark_objects(const struct rsc *r, unsigned char *seen)
{
    size_t i;

    for (i = 0; i < r->nitems; i++)
        if (r->items[i].type == RSC_G_IMAGE)
            seen_set(seen, r->items[i].spec);
}

static int bad(unsigned k, const char *what)
{
    fprintf(stderr, "rsc2png: free image %u: %s\n", k, what);
    return 1;
}

/* One table entry. Returns 1 on a defect, else 0. */
static int export_entry(const struct rsc *r, unsigned k, unsigned char *seen, const char *rsc_path,
                        const char *outdir)
{
    unsigned long off = rsc_be32(r->data + r->frimg + 4ul * k);

    if (off < RSC_HDR_SIZE || !rsc_range_ok(r->size, off, 1, RSC_BITBLK_SIZE))
        return bad(k, "BITBLK pointer lies outside the file");
    if (seen_get(seen, off))
        return 0; /* object image or repeated pointer: exported once already */
    seen_set(seen, off);
    return image_export_free(r, k, off, rsc_path, outdir) != 0;
}

int freeimage_export_all(const struct rsc *r, const char *rsc_path, const char *outdir)
{
    unsigned char *seen;
    unsigned k, n = r->nimages;
    int rc = 0;

    if (n == 0)
        return 0;
    seen = seen_new(r);
    if (seen == NULL)
        return bad(0, "out of memory");
    mark_objects(r, seen);
    if (n > FREEIMAGE_MAX) {
        rc = bad(FREEIMAGE_MAX, "too many free images, the rest is skipped");
        n = FREEIMAGE_MAX;
    }
    for (k = 0; k < n; k++)
        if (export_entry(r, k, seen, rsc_path, outdir))
            rc = 1;
    free(seen);
    return rc;
}
