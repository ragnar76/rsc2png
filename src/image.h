/*
 * image.h - export of G_IMAGE objects (BITBLK, black and white).
 * License: GPL-3.0-or-later.
 */
#ifndef IMAGE_H
#define IMAGE_H

#include "rsc.h"

/* Largest image side in pixels that is accepted (same limit as icons). */
#define IMAGE_MAX_SIDE 2048u

/* Decode the G_IMAGE item `it` of `r` and write "<rsc-name>_<index>_image.png"
 * into outdir (NULL = current directory). On failure a message is written to
 * stderr and -1 is returned. */
int image_export(const struct rsc *r, const struct rsc_item *it, const char *rsc_path,
                 const char *outdir);

/* Same for the BITBLK at file offset `bitblk` of free image number k:
 * writes "<rsc-name>_<k>_freeimage.png". Used by freeimage.c only. */
int image_export_free(const struct rsc *r, unsigned k, unsigned long bitblk, const char *rsc_path,
                      const char *outdir);

#endif
