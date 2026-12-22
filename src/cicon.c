/*
 * cicon.c - parse CICONBLK records and their CICON entries (docs/research/colour-icons.md).
 *
 * A G_CICON's ob_spec is an index into the colour icon table of the extension
 * array. The records follow the table one after the other, each of variable size,
 * so record i is found by walking the records before it. Inside a record the
 * entries follow in order; their number is the long at +34 (next_res is not
 * followed, so no pointer can make the walk loop: every step moves forward by at
 * least the 22-byte entry header and a step that leaves the file ends the walk).
 * Every value is read byte by byte and every offset and size is checked against
 * the file size with overflow-safe arithmetic. License: GPL-3.0-or-later.
 */
#include <stdio.h>
#include <stdlib.h>

#include "cicon.h"

#define IB_WICON 22
#define IB_HICON 24
#define CB_COUNT 34u /* long: number of CICON entries, after the 34-byte ICONBLK */
#define CB_HEAD 38u  /* ICONBLK + count long */
#define CB_TEXT 12u  /* fixed icon text area behind mono data and mask */
#define CI_HEAD 22u  /* CICON header: planes, col_data, col_mask, sel_data, sel_mask, next_res */
#define CI_SEL_DATA 10u
#define CI_SEL_MASK 14u
#define NO_LONG 0xFFFFFFFFul
#define MIN_RECORD (CB_HEAD + CB_TEXT)

struct rhead {
    unsigned w, h;
    unsigned long count;
    unsigned long m;     /* bytes of one bitmap plane */
    unsigned long first; /* offset of the first entry */
};

/* a * b without overflow of unsigned long. 0 on success. */
static int mul_ok(unsigned long a, unsigned long b, unsigned long *out)
{
    if (a != 0 && b > (unsigned long)-1 / a)
        return -1;
    *out = a * b;
    return 0;
}

static int add_ok(unsigned long a, unsigned long b, unsigned long *out)
{
    if (b > (unsigned long)-1 - a)
        return -1;
    *out = a + b;
    return 0;
}

/* Bytes of the record before its first entry: head, two mono bitmaps, text. */
static int record_pre(const struct rhead *h, unsigned long *pre)
{
    if (mul_ok(h->m, 2, pre) != 0)
        return -1;
    return add_ok(*pre, MIN_RECORD, pre);
}

/* Read the head of the record at off. Returns NULL or a short reason. */
static const char *record_head(const struct rsc *r, unsigned long off, struct rhead *h)
{
    const unsigned char *b;
    unsigned long pre;

    if (!rsc_range_ok(r->size, off, 1, CB_HEAD))
        return "record head lies outside the file";
    b = r->data + off;
    h->w = rsc_be16(b + IB_WICON);
    h->h = rsc_be16(b + IB_HICON);
    h->count = rsc_be32(b + CB_COUNT);
    h->m = (unsigned long)((h->w + 15u) / 16u) * 2ul; /* <= 8192 */
    if (mul_ok(h->m, h->h, &h->m) != 0 || record_pre(h, &pre) != 0 ||
        !rsc_range_ok(r->size, off, 1, pre))
        return "mono data of the record lies outside the file";
    h->first = off + pre;
    return NULL;
}

/* Size of an entry with the given plane bytes pb and mask bytes m. 0 on success. */
static int entry_size(unsigned long pb, unsigned long m, int has_sel, unsigned long *sz)
{
    unsigned long one;

    if (add_ok(pb, m, &one) != 0 || add_ok(one, CI_HEAD, sz) != 0)
        return -1;
    if (has_sel && add_ok(*sz, one, sz) != 0)
        return -1;
    return 0;
}

/* Set the extents of the entry whose header lies at off, sizes pb and m. */
static void entry_extents(const unsigned char *b, unsigned long off, unsigned long pb,
                          unsigned long m, struct cicon_entry *e)
{
    e->data_off = off + CI_HEAD;
    e->data_len = pb;
    e->mask_off = e->data_off + pb;
    e->mask_len = m;
    e->sel_data_off = e->sel_mask_off = e->sel_data_len = e->sel_mask_len = 0;
    if (!e->has_sel)
        return;
    e->sel_data_off = e->mask_off + m;
    e->sel_data_len = pb;
    e->sel_mask_off = e->sel_data_off + pb;
    e->sel_mask_len = m;
    if (rsc_be32(b + CI_SEL_MASK) == 0) /* no selected mask named: use the normal one */
        e->sel_mask_off = e->mask_off;
}

/* Fill the extents of the entry at off and give its size. Returns NULL or a reason;
 * on a reason the entry (and so the chain behind it) cannot be followed. */
static const char *entry_scan(const struct rsc *r, unsigned long off, unsigned long m,
                              struct cicon_entry *e, unsigned long *size)
{
    const unsigned char *b;
    unsigned long pb, sz;

    if (!rsc_range_ok(r->size, off, 1, CI_HEAD))
        return "entry header lies outside the file";
    b = r->data + off;
    e->planes = rsc_be16(b);
    e->has_sel = rsc_be32(b + CI_SEL_DATA) != 0;
    e->valid = e->planes >= 1 && e->planes <= CICON_MAX_PLANES;
    if (mul_ok(e->planes, m, &pb) != 0 || entry_size(pb, m, e->has_sel, &sz) != 0 ||
        !rsc_range_ok(r->size, off, 1, sz))
        return "entry size lies outside the file";
    entry_extents(b, off, pb, m, e);
    *size = sz;
    return NULL;
}

/* End of the record at off (all its entries inside the file). NULL or a reason. */
static const char *record_end(const struct rsc *r, unsigned long off, unsigned long *end)
{
    struct rhead h;
    struct cicon_entry e;
    unsigned long pos, size, k;
    const char *err = record_head(r, off, &h);

    if (err != NULL)
        return err;
    pos = h.first;
    for (k = 0; k < h.count; k++) { /* each step moves >= 22 bytes or fails */
        err = entry_scan(r, pos, h.m, &e, &size);
        if (err != NULL)
            return err;
        pos += size;
    }
    *end = pos;
    return NULL;
}

/* Count the table entries (longs up to the -1) starting at off. -1 if unterminated. */
static int table_count(const struct rsc *r, unsigned long off, size_t *n, unsigned long *after)
{
    unsigned long pos = off;

    *n = 0;
    while (rsc_range_ok(r->size, pos, 1, 4)) {
        pos += 4;
        if (rsc_be32(r->data + pos - 4) == NO_LONG) {
            *after = pos;
            return 0;
        }
        *n += 1;
    }
    return -1;
}

/* Offset of the colour icon table from the extension array. NULL or a reason. */
static const char *table_offset(const struct rsc *r, unsigned long *off)
{
    if ((r->vrsn & 4u) == 0)
        return "the file has no extension array (rsh_vrsn bit 2 is not set)";
    if (!rsc_range_ok(r->size, r->rssize, 2, 4))
        return "the extension array lies outside the file";
    *off = rsc_be32(r->data + r->rssize + 4u);
    if (*off == 0 || *off == NO_LONG)
        return "the file has no colour icon table";
    return NULL;
}

/* Walk the records and keep the start of each; stop after the first broken one. */
static void walk_records(const struct rsc *r, struct cicon_table *t, size_t count,
                         unsigned long pos)
{
    unsigned long end;
    size_t i;
    size_t cap = r->size / MIN_RECORD + 1; /* more records cannot exist */

    if (count > cap)
        count = cap;
    t->rec = malloc((count != 0 ? count : 1) * sizeof *t->rec); /* count <= file size / 50 */
    if (t->rec == NULL) {
        t->err = "out of memory";
        return;
    }
    for (i = 0; i < count; i++) {
        t->rec[i] = pos;
        t->n = i + 1;
        if (record_end(r, pos, &end) != NULL)
            return;
        pos = end;
    }
}

void cicon_table_open(const struct rsc *r, struct cicon_table *t)
{
    unsigned long toff, after;
    size_t count;

    t->rec = NULL;
    t->n = 0;
    t->err = table_offset(r, &toff);
    if (t->err != NULL)
        return;
    if (table_count(r, toff, &count, &after) != 0) {
        t->err = "the colour icon table lies outside the file or has no end marker";
        return;
    }
    walk_records(r, t, count, after);
}

void cicon_table_close(struct cicon_table *t)
{
    free(t->rec);
    t->rec = NULL;
    t->n = 0;
}

static int skip(const struct rsc_item *it, const char *what)
{
    fprintf(stderr, "rsc2png: colour icon object %u: %s, object skipped\n", it->index, what);
    return -1;
}

/* Parse the entries of the record head h at file offset off into c. */
static int parse_entries(const struct rsc *r, const struct rsc_item *it, const struct rhead *h,
                         struct cicon *c)
{
    unsigned long pos = h->first, size;
    unsigned long k;
    const char *err;
    char what[80];

    for (k = 0; k < h->count; k++) {
        struct cicon_entry *e = &c->entries[k];

        err = entry_scan(r, pos, h->m, e, &size);
        if (err != NULL) {
            snprintf(what, sizeof what, "entry %lu: %s", k + 1, err);
            return skip(it, what);
        }
        c->n = (size_t)k + 1;
        if (!e->valid) {
            c->defects++;
            fprintf(stderr,
                    "rsc2png: colour icon object %u: entry %lu has %u planes (1 to 8 are supported), "
                    "entry skipped\n",
                    it->index, k + 1, e->planes);
        }
        pos += size;
    }
    return 0;
}

static int check_size(const struct rsc_item *it, const struct rhead *h)
{
    if (h->w == 0 || h->h == 0)
        return skip(it, "width or height is 0");
    if (h->w > CICON_MAX_SIDE || h->h > CICON_MAX_SIDE)
        return skip(it, "width or height exceeds the limit of 2048 pixels");
    if (h->count > CICON_MAX_ENTRIES)
        return skip(it, "the entry count is too large");
    return 0;
}

/* Find and check the record head of the item. Returns 0 or -1 (object skipped). */
static int locate(const struct rsc *r, const struct cicon_table *t, const struct rsc_item *it,
                  struct rhead *h)
{
    const char *err;

    if (t->err != NULL)
        return skip(it, t->err);
    if (it->spec >= t->n)
        return skip(it, "ob_spec is not an index of the colour icon table");
    err = record_head(r, t->rec[it->spec], h);
    if (err != NULL)
        return skip(it, err);
    return check_size(it, h);
}

int cicon_parse(const struct rsc *r, const struct cicon_table *t, const struct rsc_item *it,
                struct cicon *c)
{
    struct rhead h;

    c->entries = NULL;
    c->n = 0;
    c->defects = 0;
    if (locate(r, t, it, &h) != 0)
        return -1;
    c->w = h.w;
    c->h = h.h;
    if (h.count != 0) { /* count <= CICON_MAX_ENTRIES */
        c->entries = malloc((size_t)h.count * sizeof *c->entries);
        if (c->entries == NULL)
            return skip(it, "out of memory");
    }
    if (parse_entries(r, it, &h, c) != 0) {
        cicon_free(c);
        return -1;
    }
    return 0;
}

void cicon_free(struct cicon *c)
{
    free(c->entries);
    c->entries = NULL;
    c->n = 0;
}
