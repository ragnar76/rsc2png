/*
 * rsc.c - load an .rsc file into memory, validate the header and the object
 * table, list the exportable objects. Everything that comes from the file is
 * range-checked against the file size before use.
 * License: GPL-3.0-or-later.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "rsc.h"

/* Upper bound for the input file; an .rsc offset field has 16 bits, so real
 * files are far smaller. Bounds the memory taken by a hostile file. */
#define RSC_MAX_FILE (64ul * 1024ul * 1024ul)

static int fail(const char *path, const char *what, const char *field)
{
    if (field != NULL)
        fprintf(stderr, "rsc2png: '%s': invalid %s: %s\n", path, field, what);
    else
        fprintf(stderr, "rsc2png: '%s': %s\n", path, what);
    return -1;
}

/* Overflow-safe: does [off, off + count*unit) lie inside [0, size)?
 * count == 0 is always fine (empty tables may share any offset). */
int rsc_range_ok(size_t size, unsigned long off, unsigned long count, unsigned long unit)
{
    unsigned long bytes;

    if (count == 0)
        return 1;
    if (unit != 0 && count > (unsigned long)-1 / unit)
        return 0;
    bytes = count * unit;
    if (off > size || bytes > size - off)
        return 0;
    return 1;
}

static int read_file(const char *path, struct rsc *r)
{
    FILE *fp = fopen(path, "rb");
    long len;
    size_t got;

    if (fp == NULL)
        return fail(path, "cannot read file", NULL);
    if (fseek(fp, 0, SEEK_END) != 0 || (len = ftell(fp)) < 0 || fseek(fp, 0, SEEK_SET) != 0) {
        fclose(fp);
        return fail(path, "cannot determine file size", NULL);
    }
    if ((unsigned long)len > RSC_MAX_FILE) {
        fclose(fp);
        return fail(path, "file too large", NULL);
    }
    r->size = (size_t)len;
    r->data = malloc(r->size != 0 ? r->size : 1); /* size is the real file size, <= RSC_MAX_FILE */
    if (r->data == NULL) {
        fclose(fp);
        return fail(path, "out of memory", NULL);
    }
    got = fread(r->data, 1, r->size, fp);
    fclose(fp);
    if (got != r->size)
        return fail(path, "short read", NULL);
    return 0;
}

static void parse_header(struct rsc *r)
{
    const unsigned char *h = r->data;
    unsigned w[18];
    int i;

    for (i = 0; i < 18; i++)
        w[i] = rsc_be16(h + 2 * i);
    r->vrsn = w[0];
    r->object = w[1];
    r->tedinfo = w[2];
    r->iconblk = w[3];
    r->bitblk = w[4];
    r->frstr = w[5];
    r->string = w[6];
    r->imdata = w[7];
    r->frimg = w[8];
    r->trindex = w[9];
    r->nobs = w[10];
    r->ntree = w[11];
    r->nted = w[12];
    r->nib = w[13];
    r->nbb = w[14];
    r->nstring = w[15]; /* gemlib order: nstring before nimages */
    r->nimages = w[16];
    r->rssize = w[17];
}

static int check_table(const struct rsc *r, const char *path, const char *field,
                       unsigned off, unsigned count, unsigned unit)
{
    if (count != 0 && off < RSC_HDR_SIZE)
        return fail(path, "table overlaps the header", field);
    if (!rsc_range_ok(r->size, off, count, unit))
        return fail(path, "table lies outside the file", field);
    return 0;
}

static int check_offset(const struct rsc *r, const char *path, const char *field, unsigned off)
{
    if (off > r->size)
        return fail(path, "offset lies outside the file", field);
    return 0;
}

static int validate_header(const struct rsc *r, const char *path)
{
    if (check_table(r, path, "rsh_object/rsh_nobs", r->object, r->nobs, RSC_OBJECT_SIZE) ||
        check_table(r, path, "rsh_tedinfo/rsh_nted", r->tedinfo, r->nted, RSC_TEDINFO_SIZE) ||
        check_table(r, path, "rsh_iconblk/rsh_nib", r->iconblk, r->nib, RSC_ICONBLK_SIZE) ||
        check_table(r, path, "rsh_bitblk/rsh_nbb", r->bitblk, r->nbb, RSC_BITBLK_SIZE) ||
        check_table(r, path, "rsh_trindex/rsh_ntree", r->trindex, r->ntree, 4) ||
        check_table(r, path, "rsh_frimg/rsh_nimages", r->frimg, r->nimages, 4) ||
        check_offset(r, path, "rsh_frstr", r->frstr) ||
        check_offset(r, path, "rsh_string", r->string) ||
        check_offset(r, path, "rsh_imdata", r->imdata))
        return -1;
    return 0;
}

/* Count the exportable objects, then list them. The list has at most nobs
 * entries and nobs <= file size / 24 (checked above), so the allocation is
 * bounded by the file length: at most size/24 * sizeof(struct rsc_item). */
static int list_objects(struct rsc *r, const char *path)
{
    size_t i, n = 0;
    char field[48];

    if (r->nobs == 0)
        return 0;
    r->items = malloc((size_t)r->nobs * sizeof *r->items);
    if (r->items == NULL)
        return fail(path, "out of memory", NULL);
    for (i = 0; i < r->nobs; i++) {
        const unsigned char *o = r->data + r->object + i * RSC_OBJECT_SIZE;
        unsigned type = rsc_be16(o + 6) & 0xFFu;
        unsigned long spec = rsc_be32(o + 12);

        if (type != RSC_G_IMAGE && type != RSC_G_ICON && type != RSC_G_CICON)
            continue;
        if (type != RSC_G_CICON) {
            unsigned long unit = (type == RSC_G_ICON) ? RSC_ICONBLK_SIZE : RSC_BITBLK_SIZE;

            if (!rsc_range_ok(r->size, spec, 1, unit)) {
                snprintf(field, sizeof field, "ob_spec of object %lu", (unsigned long)i);
                return fail(path, "structure lies outside the file", field);
            }
        }
        r->items[n].index = (unsigned)i;
        r->items[n].type = type;
        r->items[n].spec = spec;
        n++;
    }
    r->nitems = n;
    return 0;
}

void rsc_close(struct rsc *r)
{
    free(r->data);
    free(r->items);
    memset(r, 0, sizeof *r);
}

int rsc_open(const char *path, struct rsc *r)
{
    memset(r, 0, sizeof *r);
    if (read_file(path, r) != 0)
        goto bad;
    if (r->size < RSC_HDR_SIZE) {
        fail(path, "file is shorter than the 36-byte header", NULL);
        goto bad;
    }
    parse_header(r);
    if (validate_header(r, path) != 0 || list_objects(r, path) != 0)
        goto bad;
    return 0;
bad:
    rsc_close(r);
    return -1;
}
