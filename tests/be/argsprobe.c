/* Harness probe: echoes argc and every argument into C:\ARGS.TXT (one per line,
 * "argc N" first). Optional: first argument "exit=N" makes it return N after writing. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv)
{
    int i, code = 0;
    FILE *f = fopen("C:\\ARGS.TXT", "w");
    if (f) {
        fprintf(f, "argc %d\n", argc);
        for (i = 1; i < argc; i++) fprintf(f, "[%s]\n", argv[i]);
        fclose(f);
    }
    if (argc > 1 && strncmp(argv[1], "exit=", 5) == 0) code = atoi(argv[1] + 5);
    return code;
}
