/*
 * rsc2png - palette selection for colour icons.
 * License: GPL-3.0-or-later.
 */
#ifndef RSC2PNG_PALETTE_H
#define RSC2PNG_PALETTE_H

/* Built-in palette chosen with --pal / -p. Default is PAL_GEM. */
enum pal_id { PAL_GEM = 0, PAL_NVDI };

/* Writes the RGB (0..255) of pen 0..255 of palette id to rgb and returns 0.
 * Returns non-zero and writes nothing for pen >= 256 or an unknown id. */
int palette_lookup(enum pal_id id, unsigned pen, unsigned char rgb[3]);

#endif
