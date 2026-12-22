/*
 * cicon_export.c - colour icon (G_CICON, 1 to 8 planes) to RGBA PNG. Uses only the extents
 * of cicon_parse; every byte read lies inside the extent (checked against the file size).
 * Pixel-to-pen mapping and plane layout are provisional, see cicon_pen.h.
 * Every PNG goes through png_out_reserve (before palette work and allocation) and png_out_write.
 * License: GPL-3.0-or-later.
 */
#include <stdio.h>
#include <stdlib.h>

#include "cicon_export.h"
#include "cicon_pen.h"
#include "png_out.h"

/* One image to decode: data and mask extents, and the shape. */
struct image {
    unsigned w, h, planes;
    unsigned long row;   /* bytes of one row of one plane */
    unsigned long plane; /* bytes of one plane */
    const unsigned char *data;
    const unsigned char *mask;
    unsigned char lut[256][3]; /* RGB of each pixel value */
};

struct ctx {
    const struct rsc *r;
    const struct rsc_item *it;
    const char *rsc_path;
    const char *outdir;
    enum pal_id pal;
};

static int fail(const struct ctx *x, unsigned long entry, const char *what)
{
    fprintf(stderr, "rsc2png: colour icon object %u: entry %lu: %s\n", x->it->index, entry,
            what);
    return -1;
}

static int bit_at(const unsigned char *row, unsigned x)
{
    return (row[x >> 3] >> (7u - (x & 7u))) & 1;
}

/* Fill the pixel value -> RGB table from the palette. 0 on success. */
static int build_lut(struct image *im, enum pal_id pal)
{
    unsigned v;

    for (v = 0; v < (1u << im->planes); v++)
        if (palette_lookup(pal, cicon_pen_for(v, im->planes), im->lut[v]) != 0)
            return -1;
    return 0;
}

static unsigned pixel_at(const struct image *im, unsigned x, unsigned y)
{
    unsigned k, v = 0;

    for (k = 0; k < im->planes; k++) {
        const unsigned char *row =
            im->data + cicon_plane_row(k, y, im->planes, im->plane, im->row);

        v |= (unsigned)bit_at(row, x) << k;
    }
    return v;
}

static void decode(const struct image *im, unsigned char *rgba)
{
    unsigned x, y;

    for (y = 0; y < im->h; y++) {
        const unsigned char *m = im->mask + (unsigned long)y * im->row;

        for (x = 0; x < im->w; x++) {
            unsigned char *px = rgba + ((size_t)y * im->w + x) * 4u;
            int opaque = bit_at(m, x);
            const unsigned char *rgb = im->lut[opaque ? pixel_at(im, x, y) : 0];

            px[0] = opaque ? rgb[0] : 0;
            px[1] = opaque ? rgb[1] : 0;
            px[2] = opaque ? rgb[2] : 0;
            px[3] = opaque ? 255 : 0;
        }
    }
}

/* Point im at the extents; the extents must hold the planes and the mask. 0 on success. */
static int image_bind(const struct ctx *x, const struct cicon *c, unsigned planes,
                      unsigned long d_off, unsigned long d_len, unsigned long m_off,
                      unsigned long m_len, struct image *im)
{
    const struct rsc *r = x->r;

    im->w = c->w;
    im->h = c->h;
    im->planes = planes;
    im->row = (unsigned long)((c->w + 15u) / 16u) * 2ul; /* <= 256 */
    im->plane = im->row * c->h;                          /* <= 256 * 2048 */
    if (d_len < im->plane * planes || m_len < im->plane ||
        !rsc_range_ok(r->size, d_off, 1, d_len) || !rsc_range_ok(r->size, m_off, 1, m_len))
        return -1;
    im->data = r->data + d_off;
    im->mask = r->data + m_off;
    return 0;
}

/* Decode and write one PNG; the budget was reserved by the caller. */
static int write_image(const struct ctx *x, const struct image *im, const char *path)
{
    unsigned char *rgba;
    int rc;

    /* w, h <= 2048 (parser), so w * h * 4 <= 16 MiB */
    rgba = malloc((size_t)im->w * im->h * 4u);
    if (rgba == NULL) {
        fprintf(stderr, "rsc2png: colour icon object %u: out of memory\n", x->it->index);
        return -1;
    }
    decode(im, rgba);
    rc = png_out_write(path, rgba, im->w, im->h);
    free(rgba);
    return rc;
}

/* Build the path of "<name>" for this object. 0 on success. */
static int make_path(const struct ctx *x, unsigned planes, int sel, char *path, size_t size)
{
    char type[32];
    char name[512];

    snprintf(type, sizeof type, sel ? "cicon_%ubit_sel" : "cicon_%ubit", planes);
    if (png_out_name(name, sizeof name, x->rsc_path, x->it->index, type) != 0)
        return -1;
    return png_out_join(path, size, x->outdir, name);
}

/* Export one image (normal or selected) of an entry. */
static int export_one(const struct ctx *x, const struct cicon *c, const struct cicon_entry *e,
                      unsigned long no, int sel)
{
    struct image im;
    char path[4096 + 512];
    unsigned long d_off = sel ? e->sel_data_off : e->data_off;
    unsigned long d_len = sel ? e->sel_data_len : e->data_len;
    unsigned long m_off = sel ? e->sel_mask_off : e->mask_off;
    unsigned long m_len = sel ? e->sel_mask_len : e->mask_len;

    if (image_bind(x, c, e->planes, d_off, d_len, m_off, m_len, &im) != 0)
        return fail(x, no, "image data lies outside the file");
    if (make_path(x, e->planes, sel, path, sizeof path) != 0)
        return -1;
    if (png_out_reserve(path, im.w, im.h) != 0) /* first refusal: caller stops */
        return -1;
    if (build_lut(&im, x->pal) != 0)
        return fail(x, no, "no palette colour for a pixel value");
    return write_image(x, &im, path);
}

/* Export the normal and, if present, the selected image of an entry. Returns 0, or -1
 * if a PNG failed (the rest of the object is then not exported). */
static int export_entry(const struct ctx *x, const struct cicon *c, size_t k)
{
    const struct cicon_entry *e = &c->entries[k];

    if (export_one(x, c, e, (unsigned long)k + 1, 0) != 0)
        return -1;
    if (e->has_sel && export_one(x, c, e, (unsigned long)k + 1, 1) != 0)
        return -1;
    return 0;
}

/* Plane counts 1..8 of the entries exported so far in this object, one flag bit each.
 * A valid entry whose plane count is already taken is skipped with one message; returns 1
 * then. Otherwise the plane count is taken and 0 is returned. */
static int plane_repeat(const struct ctx *x, unsigned *seen, size_t k, unsigned planes)
{
    unsigned bit = 1u << (planes & 15u); /* planes is 1..8 for a valid entry */

    if ((*seen & bit) != 0) {
        fprintf(stderr,
                "rsc2png: colour icon object %u: entry %lu repeats the plane count %u of an "
                "earlier entry, entry skipped\n",
                x->it->index, (unsigned long)k + 1, planes);
        return 1;
    }
    *seen |= bit;
    return 0;
}

int cicon_export(const struct rsc *r, const struct cicon_table *t, const struct rsc_item *it,
                 const char *rsc_path, const char *outdir, enum pal_id pal)
{
    struct ctx x;
    struct cicon c;
    size_t k;
    unsigned seen = 0;
    int rc = 0;

    x.r = r;
    x.it = it;
    x.rsc_path = rsc_path;
    x.outdir = outdir;
    x.pal = pal;
    if (cicon_parse(r, t, it, &c) != 0)
        return -1;
    if (c.defects != 0)
        rc = -1; /* invalid entries: message already written, the others are exported */
    for (k = 0; k < c.n; k++) {
        if (!c.entries[k].valid)
            continue;
        if (plane_repeat(&x, &seen, k, c.entries[k].planes) != 0) {
            rc = -1; /* entry-level defect: the others are exported */
            continue;
        }
        if (export_entry(&x, &c, k) != 0) {
            rc = -1;
            break;
        }
    }
    cicon_free(&c);
    return rc;
}
