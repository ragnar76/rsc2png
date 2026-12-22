/* Harness probe: fcopy SRC DST... copies the file SRC (binary) to every DST name.
 * Used to make GEMDOS shorten long names to 8.3 on the emulated drive. */
#include <stdio.h>

int main(int argc, char **argv)
{
    static unsigned char buf[65536];
    size_t n = 0;
    int i;
    FILE *s;
    if (argc < 3) return 2;
    s = fopen(argv[1], "rb");
    if (!s) return 3;
    n = fread(buf, 1, sizeof buf, s);
    fclose(s);
    for (i = 2; i < argc; i++) {
        FILE *d = fopen(argv[i], "wb");
        if (!d) return 4;
        fwrite(buf, 1, n, d);
        fclose(d);
    }
    return 0;
}
