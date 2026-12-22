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
 * build time with -DPNG_LIMIT=N. Once the limit is reached the first refusal prints
 * one message (png_out_reserve or png_out_write), nothing is written and -1 is returned. */
#ifndef PNG_LIMIT
#define PNG_LIMIT 10000ul
#endif

/* Global pixel cap: the sum of w*h over all PNG files written per run is at most
 * MAX_PIXELS (2^23). Overridable at build time with -DMAX_PIXELS=N (tests only). */
#ifndef MAX_PIXELS
#define MAX_PIXELS 8388608ull
#endif

/* Reserve check, to be called by every exporter with the final w and h before it
 * allocates the RGBA buffer or decodes (a refused image costs neither). Returns
 * 0 if an image of w x h still fits under PNG_LIMIT and MAX_PIXELS, else -1 after
 * one message (first refusal only; every later call returns -1 silently, so the
 * remaining objects are skipped). It reserves nothing: png_out_write runs the
 * same check again and is the only place that adds to the counters, after a
 * successful write, so a failed write uses up no budget. -1 means the object
 * failed and must reach the exit code. */
int png_out_reserve(const char *path, unsigned w, unsigned h);

/* Write a w x h 8-bit RGBA image (rgba holds w*h*4 bytes, row by row, no
 * padding) to path. Returns 0 on success. On any failure a message naming the
 * path is written to stderr, a partial regular file is removed, and -1 is
 * returned. */
int png_out_write(const char *path, const unsigned char *rgba, unsigned w, unsigned h);

/* Number of PNG files written successfully so far in this run. */
unsigned long png_out_written(void);

/* 1 once a limit refused an output (sticky), else 0. */
int png_out_refused(void);

#endif
