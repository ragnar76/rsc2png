/*
 * png_out.h - PNG writer (png_out.c, the only place that calls libpng) and output-name builder (outname.c).
 * License: GPL-3.0-or-later.
 */
#ifndef PNG_OUT_H
#define PNG_OUT_H

#include <stddef.h>

/* The name builder lives in outname.c (no libpng there). Longest type name: "cicon_32bit_sel". Types known: icon, image, cicon_<N>bit,
 * cicon_<N>bit_sel, freeimage. The builder does not special-case them. */

/* Build "<rsc-name>_<index>_<type>.png" into buf (size bytes including NUL).
 * rsc-name is rsc_path without directory (/ or \) and without the last
 * extension. Returns 0 on success; on failure (empty name, empty type, buffer
 * too small) a message is written to stderr, buf holds "" (if size > 0) and -1
 * is returned. Nothing is ever truncated silently. */
int png_out_name(char *buf, size_t size, const char *rsc_path, unsigned long index,
                 const char *type);

/* outdir + "/" + name into path (outdir NULL or empty: name alone). 0 on success,
 * else a message on stderr and -1. */
int png_out_join(char *path, size_t size, const char *outdir, const char *name);

/* Global output limit: at most PNG_LIMIT PNG files are written per run, counted
 * in png_out_write (the one place every exporter goes through). Overridable at
 * build time with -DPNG_LIMIT=N. Once the limit is reached png_out_write prints
 * one message (the first refusal only), writes nothing and returns -1. */
#ifndef PNG_LIMIT
#define PNG_LIMIT 100000ul
#endif

/* Write a w x h 8-bit RGBA image (rgba holds w*h*4 bytes, row by row, no
 * padding) to path. Returns 0 on success. On any failure a message naming the
 * path is written to stderr, a partial regular file is removed, and -1 is
 * returned. */
int png_out_write(const char *path, const unsigned char *rgba, unsigned w, unsigned h);

#endif
