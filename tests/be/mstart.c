/* AC-5 multi-job starter (T-0018): runs on the emulated Atari, started from AUTO.
 * Reads C:\JOBS.TXT: any number of jobs of 4 lines each:
 *   program path, output directory to create ("-" = none), argument string (at most 126
 *   characters), file that receives the program's standard error (redirected with Fforce).
 * Per job it creates the directory (an existing one is fine), starts the program with
 * Pexec and a Pascal command line and appends one line to C:\RESULT.TXT:
 *   job N exit X | job N pexec error X | job N mkdir error X | job N cmdline too long
 * and finally "done N". A missing "done" means the run was cut off (Hatari limit hit).
 * One Hatari boot serves many jobs: a boot costs far more time than a job. */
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
    char prog[128], dir[128], args[256], err[128], cmd[256];
    FILE *r, *f;
    int job = 0;

    f = fopen("C:\\RESULT.TXT", "w");
    if (!f) return 1;
    r = fopen("C:\\JOBS.TXT", "r");
    if (!r) { fprintf(f, "no job file\n"); fclose(f); return 1; }
    while (fgets(prog, sizeof prog, r) && fgets(dir, sizeof dir, r) && fgets(args, sizeof args, r) && fgets(err, sizeof err, r)) {
        long rc, h;
        size_t n;
        chomp(prog); chomp(dir); chomp(args); chomp(err);
        job++;
        if (strcmp(dir, "-") != 0) {
            rc = Dcreate(dir);
            if (rc != 0 && Dsetpath(dir) != 0) { fprintf(f, "job %d mkdir error %ld\n", job, rc); fflush(f); continue; }
            Dsetpath("\\");
        }
        n = strlen(args);
        if (n > 126) { fprintf(f, "job %d cmdline too long\n", job); fflush(f); continue; }
        cmd[0] = (char)n;
        memcpy(cmd + 1, args, n + 1);
        h = Fcreate(err, 0);
        if (h < 0) { fprintf(f, "job %d stderr file error %ld\n", job, h); fflush(f); continue; }
        Fforce(2, (int)h);
        rc = Pexec(0, prog, cmd, NULL);
        Fforce(2, -1);
        Fclose((int)h);
        if (rc < 0) fprintf(f, "job %d pexec error %ld\n", job, rc);
        else fprintf(f, "job %d exit %ld\n", job, rc);
        fflush(f);
    }
    fprintf(f, "done %d\n", job);
    fclose(f);
    fclose(r);
    return 0;
}
