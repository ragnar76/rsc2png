/*
 * cicon_pen.h - PROVISIONAL rules for the data of a colour icon (SPEC section 11, open point):
 * which pen a pixel value means, and where the planes lie in the file. They are confirmed
 * with a real file by T-0016; nothing else in src/ may hard-code them.
 * License: GPL-3.0-or-later.
 */
#ifndef CICON_PEN_H
#define CICON_PEN_H

#define CICON_LAYOUT_CONTIGUOUS 0 /* plane 0 whole image, then plane 1, ... (research note) */
#define CICON_LAYOUT_INTERLEAVED 1 /* per row all planes (unchecked reading of legacy code) */

/* PROVISIONAL constant: the plane layout of the data. */
#define CICON_PLANE_LAYOUT CICON_LAYOUT_CONTIGUOUS

/* PROVISIONAL: the pen (0..255) of a pixel value of an icon with planes (1..8) planes.
 * Pixel 2^planes-1 is pen 1 (black); pixels 0..14 go through the inverse of the EmuTOS
 * register table; pixel 15 with 5 or more planes and pixels 16..254 are pen = pixel.
 * Contested and unconfirmed: pixel 15 at 5..8 planes, pixel 2^N-1 at 5..7 planes. */
unsigned cicon_pen_for(unsigned pixel, unsigned planes);

/* Byte offset, from the start of the image data, of row y of plane k. plane_bytes is
 * the size of one plane (row_bytes * h), row_bytes the size of one row of one plane. */
unsigned long cicon_plane_row(unsigned k, unsigned y, unsigned planes,
                              unsigned long plane_bytes, unsigned long row_bytes);

#endif
