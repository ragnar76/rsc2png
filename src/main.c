/*
 * rsc2png - export every image and icon of an Atari GEM .rsc file to PNG.
 * Copyright (C) the rsc2png authors.
 * License: GPL-3.0-or-later.
 */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>

#include "cicon.h"
#include "cicon_export.h"
#include "freeimage.h"
#include "icon.h"
#include "image.h"
#include "palette.h"
#include "png_out.h"
#include "rsc.h"

#define RSC2PNG_VERSION "0.1.0"
#define PATH_MAX_LEN 4096

static void usage(FILE *out)
{
    fputs("Usage: rsc2png [-o OUTPUT_DIR] [-p|--pal NAME] file.rsc\n"
          "Export every image and icon of an Atari GEM .rsc file to PNG files.\n"
          "\n"
          "  -o OUTPUT_DIR  write the PNG files to OUTPUT_DIR (created if missing);\n"
          "                 default is the current directory\n"
          "  -p, --pal NAME palette for colour icons: gem (Atari TOS, default) or nvdi\n"
          "  -h, --help     show this help and exit\n"
          "      --version  show the version and exit\n",
          out);
}

/* Create one directory; an existing directory is fine. 0 on success. */
static int make_one_dir(const char *path)
{
    struct stat st;

    if (mkdir(path, 0777) == 0)
        return 0;
    if (errno == EEXIST && stat(path, &st) == 0 && S_ISDIR(st.st_mode))
        return 0;
    return -1;
}

/* Create a directory and all missing parents. 0 on success. */
static int make_dirs(const char *path)
{
    char buf[PATH_MAX_LEN];
    size_t len = strlen(path);
    size_t i;

    if (len == 0 || len >= sizeof buf) {
        errno = (len == 0) ? ENOENT : ENAMETOOLONG;
        return -1;
    }
    memcpy(buf, path, len + 1);
    while (len > 1 && buf[len - 1] == '/')
        buf[--len] = '\0';
    for (i = 1; i < len; i++) {
        if (buf[i] == '/') {
            buf[i] = '\0';
            if (make_one_dir(buf) != 0)
                return -1;
            buf[i] = '/';
        }
    }
    return make_one_dir(buf);
}

struct options {
    const char *outdir;
    const char *input;
    enum pal_id pal;
    int list_only; /* hidden: print the object list instead of exporting */
};

static int fail_usage(const char *msg, const char *arg)
{
    fprintf(stderr, "rsc2png: %s %s\n", msg, arg);
    usage(stderr);
    return 2;
}

/* Take the value of -o. Returns 0 on success, -1 if it is missing. */
static int take_outdir(int argc, char **argv, int *idx, struct options *opt)
{
    const char *a = argv[*idx];

    if (a[2] != '\0') {
        opt->outdir = a + 2;
        return 0;
    }
    if (*idx + 1 >= argc)
        return -1;
    *idx += 1;
    opt->outdir = argv[*idx];
    return 0;
}

/* Take the value of -p / --pal (a separate argument, exact names only).
 * Returns 0 on success, -1 if it is missing or unknown. */
static int take_pal(int argc, char **argv, int *idx, struct options *opt)
{
    const char *v;

    if (*idx + 1 >= argc)
        return -1;
    v = argv[*idx + 1];
    if (strcmp(v, "gem") == 0)
        opt->pal = PAL_GEM;
    else if (strcmp(v, "nvdi") == 0)
        opt->pal = PAL_NVDI;
    else
        return -1;
    *idx += 1;
    return 0;
}

/* Options without a value. Returns -1 if a is not one of them (*done = 0),
 * otherwise -1 to continue (*done = 1) or the exit code. */
static int parse_flag(const char *a, struct options *opt, int *done)
{
    *done = 1;
    if (strcmp(a, "--help") == 0 || strcmp(a, "-h") == 0) {
        usage(stdout);
        return 0;
    }
    if (strcmp(a, "--version") == 0) {
        printf("rsc2png %s\n", RSC2PNG_VERSION);
        return 0;
    }
    if (strcmp(a, "--list-objects") == 0) { /* hidden test hook, not in the help text */
        opt->list_only = 1;
        return -1;
    }
    *done = 0;
    return -1;
}

/* Handle one option (argv[*idx] starts with '-'). Returns -1 to continue,
 * otherwise the exit code. *idx may advance over an option value. */
static int parse_option(int argc, char **argv, int *idx, struct options *opt)
{
    const char *a = argv[*idx];
    int done;
    int rc = parse_flag(a, opt, &done);

    if (done)
        return rc;
    if (strcmp(a, "-p") == 0 || strcmp(a, "--pal") == 0) {
        if (take_pal(argc, argv, idx, opt) != 0)
            return fail_usage("option needs the value gem or nvdi:", a);
        return -1;
    }
    if (strncmp(a, "-o", 2) != 0)
        return fail_usage("unknown option", a);
    if (take_outdir(argc, argv, idx, opt) != 0)
        return fail_usage("option needs a directory:", "-o");
    return -1;
}

/* Check the parsed options. Returns -1 if fine, otherwise the exit code. */
static int check_options(const struct options *opt)
{
    if (opt->outdir != NULL && opt->outdir[0] == '\0')
        return fail_usage("empty output directory", "");
    if (opt->input == NULL)
        return fail_usage("no input file given", "");
    return -1;
}

/* Parse the command line. Returns -1 to continue, otherwise the exit code. */
static int parse_args(int argc, char **argv, struct options *opt)
{
    int only_files = 0;
    int i;
    int rc;

    for (i = 1; i < argc; i++) {
        if (!only_files && strcmp(argv[i], "--") == 0) {
            only_files = 1;
            continue;
        }
        if (!only_files && argv[i][0] == '-' && argv[i][1] != '\0') {
            rc = parse_option(argc, argv, &i, opt);
            if (rc >= 0)
                return rc;
            continue;
        }
        if (opt->input != NULL)
            return fail_usage("more than one input file, extra:", argv[i]);
        opt->input = argv[i];
    }
    return check_options(opt);
}

/* Check that the input can be opened. 0 on success. */
static int check_input(const char *input)
{
    FILE *fp = fopen(input, "rb");

    if (fp == NULL) {
        fprintf(stderr, "rsc2png: cannot open '%s': %s\n", input, strerror(errno));
        return -1;
    }
    fclose(fp);
    return 0;
}

/* Create the output directory if one was given. 0 on success. */
static int prepare_outdir(const char *outdir)
{
    if (outdir == NULL)
        return 0;
    if (make_dirs(outdir) != 0) {
        fprintf(stderr, "rsc2png: cannot create directory '%s': %s\n", outdir,
                strerror(errno));
        return -1;
    }
    return 0;
}

/* Hidden test option --list-objects: one line per colour icon entry, in chain order. */
static int list_cicon(const struct rsc *r, const struct cicon_table *t, const struct rsc_item *it)
{
    struct cicon c;
    size_t k;

    if (cicon_parse(r, t, it, &c) != 0)
        return 1;
    printf("  cicon %ux%u entries %lu\n", c.w, c.h, (unsigned long)c.n);
    for (k = 0; k < c.n; k++) {
        const struct cicon_entry *e = &c.entries[k];

        printf("  entry %lu planes %u %s data %lu+%lu mask %lu+%lu", (unsigned long)k + 1,
               e->planes, e->valid ? "ok" : "defect", e->data_off, e->data_len, e->mask_off,
               e->mask_len);
        if (e->has_sel)
            printf(" sel data %lu+%lu mask %lu+%lu\n", e->sel_data_off, e->sel_data_len,
                   e->sel_mask_off, e->sel_mask_len);
        else
            printf(" sel none\n");
    }
    k = c.defects;
    cicon_free(&c);
    return k != 0;
}

/* Hidden test option --list-objects: print the object list. Returns 1 if a colour
 * icon had a defect. */
static int list_objects(const struct rsc *r)
{
    struct cicon_table t;
    size_t i;
    int rc = 0;

    cicon_table_open(r, &t);
    printf("objects: %lu\n", (unsigned long)r->nitems);
    for (i = 0; i < r->nitems; i++) {
        printf("%u %u\n", r->items[i].index, r->items[i].type);
        if (r->items[i].type == RSC_G_CICON)
            rc |= list_cicon(r, &t, &r->items[i]);
    }
    cicon_table_close(&t);
    return rc;
}

/* Export one object. */
static int export_item(const struct rsc *r, const struct cicon_table *t,
                       const struct rsc_item *it, const struct options *opt)
{
    if (it->type == RSC_G_ICON)
        return icon_export(r, it, opt->input, opt->outdir);
    if (it->type == RSC_G_IMAGE)
        return image_export(r, it, opt->input, opt->outdir);
    if (it->type == RSC_G_CICON)
        return cicon_export(r, t, it, opt->input, opt->outdir, opt->pal);
    return 0;
}

/* Export all objects. Returns 1 if anything failed. */
static int export_all(const struct rsc *r, const struct options *opt)
{
    struct cicon_table t;
    size_t i;
    int rc = 0;

    cicon_table_open(r, &t);
    for (i = 0; i < r->nitems && !png_out_refused(); i++)
        if (export_item(r, &t, &r->items[i], opt) != 0)
            rc = 1;
    cicon_table_close(&t);
    return rc;
}

/* Load the file and export its objects. Exit code 1 if anything failed. */
static int run_export(const struct options *opt)
{
    struct rsc r;
    int rc = 0;

    if (rsc_open(opt->input, &r) != 0)
        return 1;
    if (r.nitems == 0 && r.nimages == 0) {
        fprintf(stderr, "rsc2png: '%s': no exportable images or icons found\n", opt->input);
        rsc_close(&r);
        return 1;
    }
    if (opt->list_only)
        rc = list_objects(&r);
    else
        rc = export_all(&r, opt) | freeimage_export_all(&r, opt->input, opt->outdir);
    if (!opt->list_only && rc == 0 && png_out_written() == 0) {
        fprintf(stderr, "rsc2png: '%s': no PNG written, nothing exportable\n", opt->input);
        rc = 1;
    }
    rsc_close(&r);
    return rc;
}

int main(int argc, char **argv)
{
    struct options opt;
    int rc;

    opt.outdir = NULL;
    opt.input = NULL;
    opt.pal = PAL_GEM;
    opt.list_only = 0;
    rc = parse_args(argc, argv, &opt);
    if (rc >= 0)
        return rc;
    if (check_input(opt.input) != 0 || prepare_outdir(opt.outdir) != 0)
        return 1;

    return run_export(&opt);
}
