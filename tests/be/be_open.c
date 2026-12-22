/* T-0018 name shim for the Atari product build (test side, src/ is not touched).
 * GEMDOS and Hatari's host drive shorten names to 8.3 and treat names with the same short
 * form as ONE file, so the product's long PNG names (cic_1_cicon_4bit.png,
 * cic_1_cicon_8bit.png, ...) overwrite each other on the Atari. That is a file system limit,
 * not a big-endian question. To compare the CONTENT of every PNG anyway, the shim build
 * compiles src/png_out.c with -Dopen=be_open: a path ending in .png is redirected to a
 * unique 8.3 name PNNNNN.PNG in the same directory (the long name goes to MAP.TXT there);
 * everything else is passed to the real open() unchanged. The product code, its byte
 * order handling and its libpng calls are the unmodified ones. */
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

int be_open(const char *path, int flags, ...)
{
    static unsigned counter;
    char mapped[300], dir[300], line[400];
    size_t n = strlen(path);
    int mode;
    va_list ap;
    const char *slash;
    FILE *m;

    va_start(ap, flags);
    mode = va_arg(ap, int);
    va_end(ap);
    if (n < 4 || strcmp(path + n - 4, ".png") != 0 || n > 250)
        return open(path, flags, mode);
    slash = strrchr(path, '/');
    if (slash) { memcpy(dir, path, (size_t)(slash - path) + 1); dir[slash - path + 1] = 0; }
    else dir[0] = 0;
    snprintf(mapped, sizeof mapped, "%sP%05u.PNG", dir, ++counter);
    snprintf(line, sizeof line, "%sMAP.TXT", dir);
    m = fopen(line, "a");
    if (m) { fprintf(m, "P%05u.PNG %s\n", counter, slash ? slash + 1 : path); fclose(m); }
    return open(mapped, flags, mode);
}
