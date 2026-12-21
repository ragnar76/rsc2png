/*
 * icon.c - mono G_ICON to RGBA PNG. Pixel size comes from ib_wicon/ib_hicon,
 * the colour in ib_char and all text fields are ignored (SPEC section 5).
 * All values are read byte by byte; every offset is checked against the file
 * size before data is read. License: GPL-3.0-or-later.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "icon.h"
#include "png_out.h"

#define IB_PMASK 0
#define IB_PDATA 4
#define IB_WICON 22
#define IB_HICON 24

struct icon {
    unsigned w, h;
    unsigned long stride; /* bytes per data or mask row */
    const unsigned char *data;
    const unsigned char *mask;
};

static int bad(unsigned index, const char *what)
{
    fprintf(stderr, "rsc2png: icon object %u: %s\n", index, what);
    return -1;
}

/* Read and check width and height. */
static int icon_size(const unsigned char *b, unsigned index, struct icon *ic)
{
    ic->w = rsc_be16(b + IB_WICON);
    ic->h = rsc_be16(b + IB_HICON);
    if (ic->w == 0 || ic->h == 0)
        return bad(index, "width or height is 0");
    if (ic->w > ICON_MAX_SIDE || ic->h > ICON_MAX_SIDE)
        return bad(index, "width or height exceeds the limit of 2048 pixels");
    ic->stride = (unsigned long)((ic->w + 15u) / 16u) * 2ul;
    return 0;
}

/* Check one bitmap of stride * h bytes at file offset off. */
static int icon_bitmap(const struct rsc *r, const struct icon *ic, unsigned long off,
                       unsigned index, const char *what)
{
    if (!rsc_range_ok(r->size, off, ic->stride * ic->h, 1)) /* at most 256 * 2048 */
        return bad(index, what);
    return 0;
}

/* Locate and check the ICONBLK at it->spec, its data and its mask. */
static int icon_locate(const struct rsc *r, const struct rsc_item *it, struct icon *ic)
{
    const unsigned char *b;
    unsigned long pmask, pdata;

    if (!rsc_range_ok(r->size, it->spec, 1, RSC_ICONBLK_SIZE))
        return bad(it->index, "ICONBLK lies outside the file");
    b = r->data + it->spec;
    pmask = rsc_be32(b + IB_PMASK);
    pdata = rsc_be32(b + IB_PDATA);
    if (icon_size(b, it->index, ic) != 0)
        return -1;
    if (icon_bitmap(r, ic, pdata, it->index, "icon data lies outside the file") != 0 ||
        icon_bitmap(r, ic, pmask, it->index, "icon mask lies outside the file") != 0)
        return -1;
    ic->data = r->data + pdata;
    ic->mask = r->data + pmask;
    return 0;
}

static int bit_at(const unsigned char *row, unsigned x)
{
    return (row[x >> 3] >> (7u - (x & 7u))) & 1;
}

/* Set one RGBA pixel: mask 0 transparent; else data 1 black, data 0 white. */
static void put_pixel(unsigned char *px, int data, int mask)
{
    px[0] = px[1] = px[2] = (mask && data) ? 0 : 255;
    px[3] = mask ? 255 : 0;
}

static void icon_decode(const struct icon *ic, unsigned char *rgba)
{
    unsigned x, y;

    for (y = 0; y < ic->h; y++) {
        const unsigned char *d = ic->data + (unsigned long)y * ic->stride;
        const unsigned char *m = ic->mask + (unsigned long)y * ic->stride;

        for (x = 0; x < ic->w; x++)
            put_pixel(rgba + ((size_t)y * ic->w + x) * 4u, bit_at(d, x), bit_at(m, x));
    }
}

/* outdir + "/" + name into path. 0 on success. */
static int join_path(char *path, size_t size, const char *outdir, const char *name)
{
    int n;

    if (outdir == NULL || outdir[0] == '\0')
        n = snprintf(path, size, "%s", name);
    else
        n = snprintf(path, size, "%s/%s", outdir, name);
    if (n < 0 || (size_t)n >= size) {
        fprintf(stderr, "rsc2png: output path for '%s' is too long\n", name);
        return -1;
    }
    return 0;
}

int icon_export(const struct rsc *r, const struct rsc_item *it, const char *rsc_path,
                const char *outdir)
{
    struct icon ic;
    char name[512];
    char path[4096 + 512];
    unsigned char *rgba;
    int rc;

    if (icon_locate(r, it, &ic) != 0)
        return -1;
    if (png_out_name(name, sizeof name, rsc_path, it->index, "icon") != 0 ||
        join_path(path, sizeof path, outdir, name) != 0)
        return -1;
    /* w, h <= 2048 (checked), so w * h * 4 <= 16 MiB cannot overflow */
    rgba = malloc((size_t)ic.w * ic.h * 4u);
    if (rgba == NULL)
        return bad(it->index, "out of memory");
    icon_decode(&ic, rgba);
    rc = png_out_write(path, rgba, ic.w, ic.h);
    free(rgba);
    return rc;
}
