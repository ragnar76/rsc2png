/*
 * cicon_export.h - export the colour icons (G_CICON, 1 to 8 planes) to PNG.
 * License: GPL-3.0-or-later.
 */
#ifndef CICON_EXPORT_H
#define CICON_EXPORT_H

#include "cicon.h"
#include "palette.h"
#include "rsc.h"

/* Export every valid chain entry of the G_CICON it (cicon_<N>bit, and cicon_<N>bit_sel
 * where the entry has a selected image). Returns 0 if no defect occurred, else -1
 * (messages written). t comes from cicon_table_open. */
int cicon_export(const struct rsc *r, const struct cicon_table *t, const struct rsc_item *it,
                 const char *rsc_path, const char *outdir, enum pal_id pal);

#endif
