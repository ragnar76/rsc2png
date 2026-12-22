/*
 * cicon.h - parse the colour icons (G_CICON: CICONBLK and its CICON entries) of an
 * extended .rsc file. Parsing only: no pixel decoding, no PNG output.
 * License: GPL-3.0-or-later.
 */
#ifndef CICON_H
#define CICON_H

#include <stddef.h>

#include "rsc.h"

#define CICON_MAX_SIDE 2048u    /* width and height cap of SPEC section 5 */
#define CICON_MAX_PLANES 8u     /* more planes: object-level defect of the entry */
#define CICON_MAX_ENTRIES 256u  /* bound of the entries kept per CICONBLK */

/* One CICON entry. All offsets are file offsets, all lengths are bytes; every extent
 * lies inside the file (checked). planes may be invalid: then valid == 0 and the
 * extents are those the entry size implies. */
struct cicon_entry {
    unsigned planes;
    int valid;   /* 1 to 8 planes; otherwise a message was written and the entry is skipped */
    int has_sel; /* a selected image exists */
    unsigned long data_off, data_len;
    unsigned long mask_off, mask_len;
    unsigned long sel_data_off, sel_data_len; /* only if has_sel */
    unsigned long sel_mask_off, sel_mask_len; /* only if has_sel; the normal mask if the
                                                 entry names no selected mask */
};

/* The parsed CICONBLK of one G_CICON object. */
struct cicon {
    unsigned w, h; /* ib_wicon, ib_hicon (1..CICON_MAX_SIDE) */
    struct cicon_entry *entries; /* chain order */
    size_t n;
    unsigned defects; /* entries with a defect (message written) */
};

/* Start offsets of the CICONBLK records, found once per file. */
struct cicon_table {
    unsigned long *rec;
    size_t n;         /* table entries whose record start is known */
    const char *err;  /* why no record can be used (NULL if fine) */
};

/* Locate the colour icon table of the file and the start of each record.
 * Never fails hard: if the file has no usable table, t->err says why and
 * cicon_parse() reports it per object. */
void cicon_table_open(const struct rsc *r, struct cicon_table *t);
void cicon_table_close(struct cicon_table *t);

/* Parse the CICONBLK of a G_CICON item (it->spec is the table index). Returns 0 on
 * success (c->defects entries may still be defective) or -1 if the whole object
 * is skipped; in both cases a message naming the object was written for each problem. */
int cicon_parse(const struct rsc *r, const struct cicon_table *t, const struct rsc_item *it,
                struct cicon *c);

void cicon_free(struct cicon *c);

#endif
