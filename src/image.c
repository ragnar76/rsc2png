/*
 * image.c - G_IMAGE (BITBLK) to RGBA PNG. PNG size is bi_wb*8 x bi_hl; bi_color,
 * bi_x, bi_y, ob_width and ob_height are ignored (SPEC section 5). Values are
 * read byte by byte and checked against the file size first.
 * License: GPL-3.0-or-later.
 */
#include <stdio.h>
#include <stdlib.h>

#include "image.h"
#include "png_out.h"

#define BB_PDATA 0
#define BB_WB 4
#define BB_HL 6

struct image {
    unsigned w, h; /* pixels */
    unsigned long stride; /* bytes per row = bi_wb */
    const unsigned char *data;
};

/* Where the BITBLK comes from, for messages and the output name. */
struct source {
    const char *label; /* "image object" or "free image" */
    const char *type;  /* name type: "image" or "freeimage" */
    unsigned index;
    unsigned long spec; /* file offset of the BITBLK */
};

static int bad(const struct source *s, const char *what)
{
    fprintf(stderr, "rsc2png: %s %u: %s\n", s->label, s->index, what);
    return -1;
}

static int image_locate(const struct rsc *r, const struct source *it, struct image *im)
{
    const unsigned char *b;
    unsigned long pdata, wb;

    if (!rsc_range_ok(r->size, it->spec, 1, RSC_BITBLK_SIZE))
        return bad(it, "BITBLK lies outside the file");
    b = r->data + it->spec;
    pdata = rsc_be32(b + BB_PDATA);
    wb = rsc_be16(b + BB_WB);
    im->h = rsc_be16(b + BB_HL);
    if (wb == 0 || im->h == 0)
        return bad(it, "width or height is 0");
    if (wb * 8ul > IMAGE_MAX_SIDE || im->h > IMAGE_MAX_SIDE)
        return bad(it, "width or height exceeds the limit of 2048 pixels");
    im->w = (unsigned)(wb * 8ul);
    im->stride = wb;
    if (!rsc_range_ok(r->size, pdata, im->stride * im->h, 1)) /* at most 256 * 2048 */
        return bad(it, "image data lies outside the file");
    im->data = r->data + pdata;
    return 0;
}

static void image_decode(const struct image *im, unsigned char *rgba)
{
    unsigned x, y;

    for (y = 0; y < im->h; y++) {
        const unsigned char *row = im->data + (unsigned long)y * im->stride;

        for (x = 0; x < im->w; x++) {
            unsigned char *px = rgba + ((size_t)y * im->w + x) * 4u;
            int bit = (row[x >> 3] >> (7u - (x & 7u))) & 1;

            px[0] = px[1] = px[2] = bit ? 0 : 255;
            px[3] = 255;
        }
    }
}

static int export_source(const struct rsc *r, const struct source *src, const char *rsc_path,
                         const char *outdir)
{
    struct image im;
    char name[512];
    char path[4096 + 512];
    unsigned char *rgba;
    int rc;

    if (image_locate(r, src, &im) != 0)
        return -1;
    if (png_out_name(name, sizeof name, rsc_path, src->index, src->type) != 0 ||
        png_out_join(path, sizeof path, outdir, name) != 0)
        return -1;
    if (png_out_reserve(path, im.w, im.h) != 0)
        return -1;
    /* w, h <= 2048 (checked), so w * h * 4 <= 16 MiB cannot overflow */
    rgba = malloc((size_t)im.w * im.h * 4u);
    if (rgba == NULL)
        return bad(src, "out of memory");
    image_decode(&im, rgba);
    rc = png_out_write(path, rgba, im.w, im.h);
    free(rgba);
    return rc;
}

int image_export(const struct rsc *r, const struct rsc_item *it, const char *rsc_path,
                 const char *outdir)
{
    struct source src;

    src.label = "image object";
    src.type = "image";
    src.index = it->index;
    src.spec = it->spec;
    return export_source(r, &src, rsc_path, outdir);
}

int image_export_free(const struct rsc *r, unsigned k, unsigned long bitblk, const char *rsc_path,
                      const char *outdir)
{
    struct source src;

    src.label = "free image";
    src.type = "freeimage";
    src.index = k;
    src.spec = bitblk;
    return export_source(r, &src, rsc_path, outdir);
}
