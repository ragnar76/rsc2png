/*
 * rsc.h - byte-safe reader and validation of an Atari GEM .rsc file.
 * License: GPL-3.0-or-later.
 */
#ifndef RSC_H
#define RSC_H

#include <stddef.h>

#define RSC_G_IMAGE 23
#define RSC_G_ICON 31
#define RSC_G_CICON 33

#define RSC_HDR_SIZE 36u
#define RSC_OBJECT_SIZE 24u
#define RSC_TEDINFO_SIZE 28u
#define RSC_ICONBLK_SIZE 34u /* ib_resvd, if present, is not needed */
#define RSC_BITBLK_SIZE 14u

/* Big-endian accessors: byte by byte, no casts, no alignment needs. */
static inline unsigned rsc_be16(const unsigned char *p)
{
    return ((unsigned)p[0] << 8) | (unsigned)p[1];
}

static inline unsigned long rsc_be32(const unsigned char *p)
{
    return ((unsigned long)p[0] << 24) | ((unsigned long)p[1] << 16) |
           ((unsigned long)p[2] << 8) | (unsigned long)p[3];
}

/* One exportable object of the object table. */
struct rsc_item {
    unsigned index; /* position in the object table */
    unsigned type;  /* RSC_G_IMAGE, RSC_G_ICON or RSC_G_CICON */
    unsigned long spec; /* ob_spec: file offset (image, icon) or index (cicon) */
};

struct rsc {
    unsigned char *data; /* the whole file */
    size_t size;
    unsigned vrsn, object, tedinfo, iconblk, bitblk, frstr, string, imdata, frimg, trindex;
    unsigned nobs, ntree, nted, nib, nbb, nstring, nimages, rssize;
    struct rsc_item *items; /* exportable objects, in table order */
    size_t nitems;
};

/* Load and validate a file. On failure a message naming the problem is written
 * to stderr, *r is left empty and -1 is returned. 0 on success (items may be
 * empty: the caller decides what that means). */
int rsc_open(const char *path, struct rsc *r);

void rsc_close(struct rsc *r);

/* Overflow-safe: does [off, off + count*unit) lie inside [0, size)?
 * count == 0 is always fine. Works in unsigned long (32 bit on the Atari). */
int rsc_range_ok(size_t size, unsigned long off, unsigned long count, unsigned long unit);

#endif
