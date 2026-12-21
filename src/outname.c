/*
 * outname.c - builds the output file name "<rsc-name>_<index>_<type>.png".
 * License: GPL-3.0-or-later.
 */
#include <stdio.h>
#include <string.h>

#include "png_out.h"

/* Find the stem of a path: after the last / or \\, before the last dot (a
 * leading dot is no extension). Returns the stem length, *stem points to it. */
static size_t stem_of(const char *path, const char **stem)
{
    const char *base = path;
    const char *dot;

    base = (strrchr(base, '/') != NULL) ? strrchr(base, '/') + 1 : base;
    base = (strrchr(base, '\\') != NULL) ? strrchr(base, '\\') + 1 : base;
    dot = strrchr(base, '.');
    *stem = base;
    return (dot != NULL && dot != base) ? (size_t)(dot - base) : strlen(base);
}

int png_out_name(char *buf, size_t size, const char *rsc_path, unsigned long index,
                 const char *type)
{
    const char *stem = NULL;
    size_t len = 0;
    int n = -1;

    if (size > 0)
        buf[0] = '\0';
    if (rsc_path != NULL && type != NULL && type[0] != '\0')
        len = stem_of(rsc_path, &stem);
    if (len == 0) {
        fprintf(stderr, "rsc2png: cannot build output name: missing or empty name or type\n");
        return -1;
    }
    if (len < size) /* the stem alone must fit, which also bounds it for the int cast */
        n = snprintf(buf, size, "%.*s_%lu_%s.png", (int)len, stem, index, type);
    if (n < 0 || (size_t)n >= size) {
        buf[0] = '\0';
        fprintf(stderr, "rsc2png: output file name for '%s' (index %lu, type %s) is too long\n",
                rsc_path, index, type);
        return -1;
    }
    return 0;
}

/* outdir + "/" + name into path. 0 on success. */
int png_out_join(char *path, size_t size, const char *outdir, const char *name)
{
    int n;

    if (outdir == NULL || outdir[0] == '\0')
        n = snprintf(path, size, "%s", name);
    else
        n = snprintf(path, size, "%s/%s", outdir, name);
    if (n < 0 || (size_t)n >= size) {
        fprintf(stderr, "rsc2png: output path for '%s' is too long\n", name);
        return -1;
    }
    return 0;
}
