/* Test driver for src/png_out.c and src/outname.c (T-0003). License: GPL-3.0-or-later.
 *   driver write <out.png> <w> <h> <raw-rgba-file>   exit 0 ok, 1 write error
 *   driver name <bufsize> <rsc_path> <index> <type>  prints result line, exit 0 ok, 1 error
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../src/png_out.h"

int main(int argc, char **argv)
{
    if (argc == 6 && strcmp(argv[1], "write") == 0) {
        unsigned w = (unsigned)strtoul(argv[3], NULL, 10), h = (unsigned)strtoul(argv[4], NULL, 10);
        size_t n = (size_t)w * h * 4, got;
        unsigned char *buf = malloc(n ? n : 1);
        FILE *f = fopen(argv[5], "rb");
        if (!buf || !f) return 2;
        got = fread(buf, 1, n, f);
        fclose(f);
        if (got != n) return 2;
        n = (size_t)(png_out_write(argv[2], buf, w, h) != 0);
        free(buf);
        return (int)n;
    }
    if (argc == 6 && strcmp(argv[1], "name") == 0) {
        size_t size = (size_t)strtoul(argv[2], NULL, 10);
        char *buf = malloc(size + 8);
        int rc;
        if (!buf) return 2;
        memset(buf, 'X', size + 8);
        rc = png_out_name(buf, size, argv[3], strtoul(argv[4], NULL, 10), argv[5]);
        if (size > 0) printf("rc=%d name=[%s]\n", rc, buf); else printf("rc=%d\n", rc);
        /* guard bytes beyond size must be untouched */
        if (memcmp(buf + size, "XXXXXXXX", 8) != 0) { puts("OVERRUN"); return 3; }
        free(buf);
        return rc != 0;
    }
    return 2;
}
