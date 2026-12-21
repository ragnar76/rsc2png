/*
 * freeimage.h - export of free images (rsh_frimg table of BITBLK pointers).
 * License: GPL-3.0-or-later.
 */
#ifndef FREEIMAGE_H
#define FREEIMAGE_H

#include "rsc.h"

/* At most this many free images are exported per file (nimages is 16 bit, so
 * up to 65535 could be asked for). Further table entries are reported as one
 * defect and skipped. */
#define FREEIMAGE_MAX 4096u

/* Export the free images of `r`: every table entry that points to a BITBLK not
 * used by a G_IMAGE object and not already exported (each distinct BITBLK is
 * exported once, at its first table position k). Name: <rsc-name>_<k>_freeimage.png,
 * k = position in the table, from 0. Returns 0 if no defect occurred, else 1. */
int freeimage_export_all(const struct rsc *r, const char *rsc_path, const char *outdir);

#endif
