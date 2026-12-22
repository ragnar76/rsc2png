/*
 * cicon_pen.c - the PROVISIONAL pixel-to-pen mapping and plane layout (see cicon_pen.h).
 * License: GPL-3.0-or-later.
 */
#include "cicon_pen.h"

/* register number (pixel value 0..15) -> pen: inverse of the EmuTOS pen -> register table
 * {0,15,1,2,4,6,3,5,7,8,9,10,12,14,11,13} */
static const unsigned char reg_to_pen[16] = {0, 2, 3, 6, 4, 7, 5, 8, 9, 10, 11, 14, 12, 15, 13, 1};

unsigned cicon_pen_for(unsigned pixel, unsigned planes)
{
    if (pixel == (1u << planes) - 1u)
        return 1u;
    if (pixel < 15u)
        return reg_to_pen[pixel];
    return pixel; /* 15 (planes >= 5) and 16..254 */
}

unsigned long cicon_plane_row(unsigned k, unsigned y, unsigned planes,
                              unsigned long plane_bytes, unsigned long row_bytes)
{
#if CICON_PLANE_LAYOUT == CICON_LAYOUT_INTERLEAVED
    (void)plane_bytes;
    return ((unsigned long)y * planes + k) * row_bytes;
#else
    (void)planes;
    return (unsigned long)k * plane_bytes + (unsigned long)y * row_bytes;
#endif
}
