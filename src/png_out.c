/*
 * png_out.c - PNG writer (RGBA, 8 bit) with checked error handling, and the
 * output-name builder. License: GPL-3.0-or-later.
 */
/* _XOPEN_SOURCE 700 implies POSIX.1-2008 and, on glibc and on mintlib alike,
 * declares lstat() and fdopen(). Plain _POSIX_C_SOURCE does not declare lstat()
 * on mintlib (m68k-atari-mint-gcc), which needs the XSI or BSD feature set. */
#define _XOPEN_SOURCE 700

#include <errno.h>
#include <fcntl.h>
#include <png.h>
#include <setjmp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "png_out.h"

static void png_err(png_structp png, png_const_charp msg)
{
    (void)msg;
    longjmp(png_jmpbuf(png), 1);
}

static void png_warn(png_structp png, png_const_charp msg)
{
    (void)png;
    (void)msg;
}

static void draw(png_structp png, png_infop info, FILE *fp, png_bytep *rows, unsigned w,
                 unsigned h, const unsigned char *rgba)
{
    unsigned y;

    for (y = 0; y < h; y++)
        rows[y] = (png_bytep)(rgba + (size_t)y * w * 4u);
    png_init_io(png, fp);
    png_set_IHDR(png, info, w, h, 8, PNG_COLOR_TYPE_RGBA, PNG_INTERLACE_NONE,
                 PNG_COMPRESSION_TYPE_DEFAULT, PNG_FILTER_TYPE_DEFAULT);
    png_write_info(png, info);
    png_write_image(png, rows);
    png_write_end(png, NULL);
}

/* Encode into an open stream. Returns NULL on success, else a reason. */
static const char *encode(FILE *fp, const unsigned char *rgba, unsigned w, unsigned h)
{
    png_structp png;
    png_infop info = NULL;
    png_bytep *volatile rows;
    const char *volatile why = NULL;

    png = png_create_write_struct(PNG_LIBPNG_VER_STRING, NULL, png_err, png_warn);
    if (png != NULL)
        info = png_create_info_struct(png);
    rows = malloc((size_t)h * sizeof *rows);
    if (png == NULL || info == NULL || rows == NULL)
        why = "out of memory or libpng setup failed";
    else if (setjmp(png_jmpbuf(png)) != 0)
        why = "libpng reported an error while writing";
    else
        draw(png, info, fp, rows, w, h, rgba);
    png_destroy_write_struct(&png, &info);
    free(rows);
    return why;
}

static int valid_image(const char *path, const unsigned char *rgba, unsigned w, unsigned h)
{
    if (path == NULL || rgba == NULL)
        return 0;
    return w > 0 && h > 0 && w <= 0x7FFFFFu && h <= 0x7FFFFFu;
}

/* Remove a partial output file. Never removes a device or other special
 * file such as /dev/full. */
static void drop_partial(const char *path)
{
    struct stat st;

    if (stat(path, &st) == 0 && S_ISREG(st.st_mode))
        (void)remove(path);
}

/* Where the C library has no O_NOFOLLOW (mintlib defines it only under __USE_GNU, so with
 * this feature set it is not visible) the flag is 0: the
 * link planted between unlink and open can then be followed. This is weaker
 * than on Linux; there the flag is defined and used. The unlink of a symlink
 * at the target name stays on every target. */
#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0
#endif

/* Open the output file without following a symlink at the target name: a
 * symlink there is removed (the link, never its target), then the file is
 * opened with O_NOFOLLOW so a link planted in between makes the open fail. */
static FILE *open_output(const char *path)
{
    struct stat st;
    int fd;
    FILE *fp;

    if (lstat(path, &st) == 0 && S_ISLNK(st.st_mode) && unlink(path) != 0)
        return NULL;
    fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0666);
    if (fd < 0)
        return NULL;
    fp = fdopen(fd, "wb");
    if (fp == NULL)
        close(fd);
    return fp;
}

static unsigned long png_written;          /* PNG files written so far, never above PNG_LIMIT */
static unsigned long long pixels_written;  /* sum of w*h over written PNGs, never above MAX_PIXELS */
static int refused;                        /* a limit was hit: everything further is refused */

static void refuse_message(const char *path, unsigned w, unsigned h)
{
    if (png_written >= (unsigned long)PNG_LIMIT)
        fprintf(stderr,
                "rsc2png: output limit of %lu PNG files reached, remaining objects skipped "
                "(first skipped: '%s')\n",
                (unsigned long)PNG_LIMIT, path ? path : "(null)");
    else
        fprintf(stderr,
                "rsc2png: output limit MAX_PIXELS of %llu pixels would be exceeded by %ux%u, "
                "remaining objects skipped (first skipped: '%s')\n",
                (unsigned long long)MAX_PIXELS, w, h, path ? path : "(null)");
}

/* 1 if the image would exceed PNG_LIMIT or MAX_PIXELS. Pure check, changes only
 * the sticky refusal state and prints the message on the first refusal. The
 * counters are below their limits, w and h are at most 0x7FFFFF (callers check
 * 2048), so the unsigned long long sum cannot overflow. */
static int over_budget(const char *path, unsigned w, unsigned h)
{
    unsigned long long px = (unsigned long long)w * h;

    if (refused)
        return 1;
    if (png_written < (unsigned long)PNG_LIMIT &&
        px <= (unsigned long long)MAX_PIXELS - pixels_written)
        return 0;
    refuse_message(path, w, h);
    refused = 1;
    return 1;
}

int png_out_reserve(const char *path, unsigned w, unsigned h)
{
    if (w > 0x7FFFFFu || h > 0x7FFFFFu) {
        fprintf(stderr, "rsc2png: cannot write '%s': invalid image\n", path ? path : "(null)");
        return -1;
    }
    return over_budget(path, w, h) ? -1 : 0;
}

int png_out_write(const char *path, const unsigned char *rgba, unsigned w, unsigned h)
{
    FILE *fp;
    const char *why;

    if (!valid_image(path, rgba, w, h)) {
        fprintf(stderr, "rsc2png: cannot write '%s': invalid image\n", path ? path : "(null)");
        return -1;
    }
    if (over_budget(path, w, h))
        return -1;
    fp = open_output(path);
    if (fp == NULL) {
        fprintf(stderr, "rsc2png: cannot create '%s': %s\n", path, strerror(errno));
        return -1;
    }
    errno = 0;
    why = encode(fp, rgba, w, h);
    if (why == NULL && fflush(fp) != 0)
        why = strerror(errno != 0 ? errno : EIO);
    if (fclose(fp) != 0 && why == NULL)
        why = strerror(errno != 0 ? errno : EIO);
    if (why == NULL) {
        png_written++; /* the only place that counts, and only after success */
        pixels_written += (unsigned long long)w * h;
        return 0;
    }
    fprintf(stderr, "rsc2png: cannot write '%s': %s\n", path, why);
    drop_partial(path);
    return -1;
}

unsigned long png_out_written(void)
{
    return png_written;
}

int png_out_refused(void)
{
    return refused;
}
