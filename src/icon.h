/*
 * icon.h - export of monochrome G_ICON objects (ICONBLK with data and mask).
 * License: GPL-3.0-or-later.
 */
#ifndef ICON_H
#define ICON_H

#include "rsc.h"

/* Largest icon side in pixels that is accepted. 2048 x 2048 x 4 bytes = 16 MiB
 * is the largest RGBA buffer that is ever allocated. Real icons are 16 to 64. */
#define ICON_MAX_SIDE 2048u

/* Decode the G_ICON item `it` of `r` and write "<rsc-name>_<index>_icon.png"
 * into outdir (NULL = current directory). On failure a message is written to
 * stderr and -1 is returned. rsc_path is only used to build the name. */
int icon_export(const struct rsc *r, const struct rsc_item *it, const char *rsc_path,
                const char *outdir);

#endif
