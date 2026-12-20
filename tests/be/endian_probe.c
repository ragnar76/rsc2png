/* Harness probe: runs on the emulated Atari (m68k, big-endian) and reports its byte order. */
#include <stdio.h>

int main(void)
{
    unsigned short v = 1;
    FILE *f = fopen("C:\\BE.TXT", "w");
    if (f) {
        fprintf(f, "%s\n", *(unsigned char *)&v ? "little" : "big");
        fclose(f);
    }
    return 0;
}
