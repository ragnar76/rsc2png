/* Test driver over src/palette.c (T-0030).
 *   palette_driver dump ID        print 256 lines "pen r g b" of palette ID (0 or 1)
 *   palette_driver lookup ID PEN  call palette_lookup with a sentinel rgb;
 *                                 print "rc=N rgb=R,G,B" (ID parsed as long, PEN as unsigned long)
 * Exit 0 when the call was made, 2 on usage error. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../src/palette.h"

int main(int argc, char **argv)
{
    unsigned char rgb[3];
    if (argc == 3 && strcmp(argv[1], "dump") == 0) {
        enum pal_id id = (enum pal_id)strtol(argv[2], 0, 0);
        unsigned pen;
        for (pen = 0; pen < 256; pen++) {
            if (palette_lookup(id, pen, rgb) != 0) {
                printf("lookup failed at pen %u\n", pen);
                return 1;
            }
            printf("%u %u %u %u\n", pen, rgb[0], rgb[1], rgb[2]);
        }
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "lookup") == 0) {
        enum pal_id id = (enum pal_id)strtol(argv[2], 0, 0);
        unsigned pen = (unsigned)strtoul(argv[3], 0, 0);
        int rc;
        rgb[0] = 0xA5; rgb[1] = 0x5A; rgb[2] = 0xC3;
        rc = palette_lookup(id, pen, rgb);
        printf("rc=%d rgb=%u,%u,%u\n", rc, rgb[0], rgb[1], rgb[2]);
        return 0;
    }
    fprintf(stderr, "usage: palette_driver dump ID | lookup ID PEN\n");
    return 2;
}
