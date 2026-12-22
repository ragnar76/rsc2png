/* Test driver for the pixel budget of src/png_out.c (T-0024, w*h overflow cases that the binary
 * cannot reach: it refuses sides above 2048 before it asks the budget). License: GPL-3.0-or-later.
 *   limits_driver reserve <w> <h>   prints "rc=<n>", exit 0
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "png_out.h" /* found via -I <srcdir> */

int main(int argc, char **argv)
{
    if (argc == 4 && strcmp(argv[1], "reserve") == 0) {
        unsigned w = (unsigned)strtoul(argv[2], NULL, 10), h = (unsigned)strtoul(argv[3], NULL, 10);
        printf("rc=%d\n", png_out_reserve("x.png", w, h));
        return 0;
    }
    return 2;
}
