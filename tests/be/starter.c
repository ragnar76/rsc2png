/* AC-5 starter (T-0017): runs on the emulated Atari, started from AUTO.
 * Reads C:\RUN.TXT: line 1 = program path, line 2 = directory to create ("-" = none),
 * line 3 = arguments (one string). Creates the directory, starts the program with Pexec
 * and a Pascal-style command line (length byte + text, at most 126 characters), and
 * writes C:\RESULT.TXT with one line each:
 *   mkdir ok | mkdir exists | mkdir error N | mkdir none
 *   exit N            program ran and returned N
 *   pexec error N     program could not be started (N = negative GEMDOS code, -33 = not found)
 *   cmdline too long
 * A missing result file means the starter itself did not run. */
#include <mint/osbind.h>
#include <stdio.h>
#include <string.h>

static void chomp(char *s)
{
    size_t n = strlen(s);
    while (n && (s[n - 1] == '\n' || s[n - 1] == '\r')) s[--n] = 0;
}

int main(void)
{
    char prog[128] = "", dir[128] = "-", args[256] = "";
    char cmd[256];
    FILE *r, *f;
    long rc;
    size_t n;

    f = fopen("C:\\RESULT.TXT", "w");
    if (!f) return 1;
    r = fopen("C:\\RUN.TXT", "r");
    if (!r) { fprintf(f, "no job file\n"); fclose(f); return 1; }
    if (fgets(prog, sizeof prog, r)) chomp(prog);
    if (fgets(dir, sizeof dir, r)) chomp(dir);
    if (fgets(args, sizeof args, r)) chomp(args);
    fclose(r);

    if (strcmp(dir, "-") != 0) {
        rc = Dcreate(dir);
        if (rc == 0) fprintf(f, "mkdir ok\n");
        else {
            /* EmuTOS reports an existing directory as access denied (-36) */
            long probe = Dsetpath(dir);
            if (probe == 0) fprintf(f, "mkdir exists\n");
            else fprintf(f, "mkdir error %ld\n", rc);
            Dsetpath("\\");
        }
    } else
        fprintf(f, "mkdir none\n");

    n = strlen(args);
    if (n > 126) { fprintf(f, "cmdline too long\n"); fclose(f); return 1; }
    cmd[0] = (char)n;
    memcpy(cmd + 1, args, n + 1);
    fflush(f);
    rc = Pexec(0, prog, cmd, NULL);
    if (rc < 0) fprintf(f, "pexec error %ld\n", rc);
    else fprintf(f, "exit %ld\n", rc);
    fclose(f);
    return 0;
}
