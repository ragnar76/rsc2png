"""AC-5: the product, cross-built for the Atari, runs in Hatari/EmuTOS and its output equals the
Linux output by content (T-0018).

usage: product_run.py [--keep DIR] [--only ID,ID] [--no-negative]
       product_run.py --selftest        judge logic and negative cases without Hatari

What it does
  1. cross-builds the product twice with m68k-atari-mint-gcc -std=c99 -Wall -Wextra -Werror,
     linked against libpng/zlib of /usr/m68k-atari-mint:
       PLAIN  unmodified src/*.c
       SHIM   the same, but src/png_out.c compiled with -Dopen=be_open (tests/be/be_open.c):
              PNG paths become unique 8.3 names, because GEMDOS merges long names that share
              the same 8.3 form (a file system limit, not a byte order question).
  2. synthetic files (gen_synth.py) and a selection of real files of rsrc/ are copied to the
     emulated drive C: under 8.3 names; ONE Hatari boot runs every job through mstart.c
     (Pexec, stderr redirected to a file, exit code recorded). Hatari is polled for the final
     "done" line and killed afterwards; a hard timeout bounds the run.
  3. the same files run natively (build/rsc2png). Per job it is compared: exit code, message
     presence on stderr (text equality is reported), PNG set by content (pngset_cmp.py; byte
     for byte, and by pixels if the bytes differ).
  4. negative cases: the Atari result of one job is replaced by a byte-swapped variant and the
     comparison must fail; also a dropped file, a different exit code, a missing message.
Not compared: the ORDER of the PNG files and their names (GEMDOS shortens names).

Exit 0 all equal, 1 a difference or a failed case, 77 SKIPPED (a tool, the EmuTOS image or
build/rsc2png is missing; rsrc/ missing skips only the real files and the result is then 77
unless something failed). Environment: RSC2PNG_TOS (EmuTOS image), ATARI_TIMEOUT (seconds for
the whole Hatari run, default 900).
"""
import collections
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import gen_synth  # noqa: E402
import pngset_cmp  # noqa: E402

CC = "m68k-atari-mint-gcc"
CFLAGS = ["-std=c99", "-Wall", "-Wextra", "-Werror", "-I/usr/m68k-atari-mint/include"]
LIBS = ["-L/usr/m68k-atari-mint/lib", "-lpng", "-lz", "-lm"]
NATIVE = os.path.join(ROOT, "build", "rsc2png")
LINUX_TIMEOUT = 60
# Real files: every depth class present in rsrc/ (see evidence): mono icons, G_IMAGE plus mono
# icons, colour icons of 1, 4 and 8 planes with and without selected image, no exportable object.
REAL = [
    ("R01", "icons/STMID/ICONS.RSC", "mono icons (56)"),
    ("R02", "icons/b&w/icons.rsc", "mono icons (99)"),
    ("R03", "thgfnd/thgfnd.rsc", "images and mono icons"),
    ("R04", "thgicn/thgicn.rsc", "images and mono icons"),
    ("R05", "thing/thing.rsc", "98 mono icons, 2 images"),
    ("R06", "thing/thingbw0.rsc", "98 mono icons, 2 images (b&w variant)"),
    ("R07", "thing/thing0.rsc", "mono icons, images, colour 4 and 8 planes"),
    ("R08", "icons/colortos/icons.rsc", "mono icons, colour 1 and 4 planes, selected images"),
    ("R09", "icons/big/icons.rsc", "780 colour icon PNGs, 4 and 8 planes, selected images"),
    ("R10", "icons/small/icons.rsc", "778 colour icon PNGs, 4 and 8 planes, selected images"),
    ("R11", "thgtxt/thgtxt.rsc", "no exportable object (exit 1, message)"),
]


def find_tos():
    t = os.environ.get("RSC2PNG_TOS", "")
    if t:
        return t if os.path.isfile(t) else ""
    for c in ("Schreibtisch", "Desktop"):
        p = os.path.join(os.path.expanduser("~"), c, "emutos-512k-1.4", "etos512de.img")
        if os.path.isfile(p):
            return p
    return ""


class Job:
    def __init__(self, case, mode, desc, args=(), collision_demo=False):
        self.case, self.mode, self.desc, self.args = case, mode, desc, list(args)
        self.collision_demo = collision_demo   # PLAIN run of a file whose names collide
        self.key = case + mode                 # P = plain, S = shim

    @property
    def outdir(self):
        return "O" + self.key

    @property
    def errfile(self):
        return "E" + self.key + ".TXT"

    def argstr(self):
        return " ".join(["-o", self.outdir] + self.args + [self.case + ".RSC"])


# ---- judge: Atari result against Linux result ---------------------------------------------

def judge(linux, atari, collision_demo=False, shim=True):
    """linux/atari: dict(rc, err (bytes), dir). Returns (problems, notes)."""
    problems, notes = [], []
    if linux["rc"] != atari["rc"]:
        problems.append("EXIT: Linux %s, Atari %s" % (linux["rc"], atari["rc"]))
    if bool(linux["err"].strip()) != bool(atari["err"].strip()):
        problems.append("MESSAGE: stderr %s on Linux, %s on Atari" % (
            "present" if linux["err"].strip() else "empty", "present" if atari["err"].strip() else "empty"))
    elif norm(linux["err"]) != norm(atari["err"]):
        notes.append("message text differs")
    ln, an = pngset_cmp.list_pngs(linux["dir"]), pngset_cmp.list_pngs(atari["dir"])
    if collision_demo:
        coll = pngset_cmp.collisions(ln)
        want = len({pngset_cmp.short_name(n) for n in ln})
        if not coll:
            problems.append("COLLISION-DEMO: no name collision predicted, the demo is void")
        if len(an) != want:
            problems.append("COLLISION-DEMO: expected %d files after merging, found %d" % (want, len(an)))
        notes.append("%d PNG on Linux, %d on Atari, %d short names collide" % (len(ln), len(an), len(coll)))
        return problems, notes
    def cmp(pixels):
        # the SHIM build gives every PNG its own 8.3 name, so predicted name collisions do not apply
        return [p for p in pngset_cmp.compare(linux["dir"], atari["dir"], pixels=pixels)
                if not (shim and p.startswith("COLLISION:"))]
    byte = cmp(False)
    if byte:
        try:
            pix = cmp(True)
        except Exception as e:   # a file that cannot be decoded is a difference
            pix = ["CONTENT: cannot decode a PNG (%s)" % e]
        if pix:
            problems += pix
        else:
            notes.append("bytes differ, pixels equal (%d problems in byte mode)" % len(byte))
    notes.append("%d PNG" % len(ln))
    return problems, notes


def norm(b):
    return b.replace(b"\r", b"").strip()


# ---- native run -----------------------------------------------------------------------------

def run_linux(job, srcdir, workdir):
    d = os.path.join(workdir, "linux", job.key)
    os.makedirs(d)
    # same relative arguments as on the Atari, so names and messages agree
    inp = os.path.join(workdir, "linux", "in_" + job.key)
    os.makedirs(inp)
    shutil.copy(os.path.join(srcdir, job.case + ".RSC"), inp)
    argv = [NATIVE, "-o", os.path.join(d, "o")] + job.args + [job.case + ".RSC"]
    try:
        p = subprocess.run(argv, cwd=inp, capture_output=True, timeout=LINUX_TIMEOUT)
        rc, err = p.returncode, p.stderr
    except subprocess.TimeoutExpired:
        rc, err = None, b"timeout"
    out = os.path.join(d, "o")
    os.makedirs(out, exist_ok=True)
    return dict(rc=rc, err=err, dir=out)


# ---- Atari run ------------------------------------------------------------------------------

def cross_build(work, log):
    os.makedirs(os.path.join(work, "obj"))
    srcs = sorted(glob.glob(os.path.join(ROOT, "src", "*.c")))
    plain = [CC] + CFLAGS + srcs + ["-o", os.path.join(work, "drive", "RSC2PNG.PRG")] + LIBS
    objs = []
    for s in srcs:
        o = os.path.join(work, "obj", os.path.basename(s) + ".o")
        extra = ["-Dopen=be_open"] if s.endswith("png_out.c") else []
        r = subprocess.run([CC] + CFLAGS + extra + ["-c", s, "-o", o], capture_output=True, text=True)
        if r.returncode:
            log("cross build of %s failed:\n%s" % (s, r.stderr))
            return False
        objs.append(o)
    shim = os.path.join(work, "obj", "be_open.o")
    r = subprocess.run([CC] + CFLAGS + ["-c", os.path.join(HERE, "be_open.c"), "-o", shim],
                       capture_output=True, text=True)
    if r.returncode:
        log("cross build of be_open.c failed:\n" + r.stderr)
        return False
    steps = [plain, [CC] + objs + [shim, "-o", os.path.join(work, "drive", "RSCSHIM.PRG")] + LIBS,
             [CC] + CFLAGS[:4] + [os.path.join(HERE, "mstart.c"), "-o",
                                  os.path.join(work, "drive", "AUTO", "STARTER.PRG")]]
    for cmd in steps:
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            log("cross build failed: %s\n%s" % (" ".join(cmd[:3]), r.stderr))
            return False
    return True


def run_hatari(drive, tos, timeout, log):
    """One Hatari boot; returns True when RESULT.TXT got its done line."""
    res = os.path.join(drive, "RESULT.TXT")
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    cmd = ["hatari", "--tos", tos, "--machine", "st", "--fast-boot", "true", "--fast-forward", "true",
           "--gemdos-drive", "C", "--sound", "off", "--confirm-quit", "false",
           "--run-vbls", "100000000", drive + "/"]
    p = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    done = False
    t0 = time.time()
    try:
        while time.time() - t0 < timeout:
            if p.poll() is not None:
                break
            try:
                with open(res, "rb") as f:
                    if any(l.startswith(b"done ") for l in f.read().splitlines()):
                        done = True
                        break
            except OSError:
                pass
            time.sleep(0.5)
    finally:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
    log("hatari ran %.0f s, %s" % (time.time() - t0, "finished" if done else "NOT finished (timeout %d s)" % timeout))
    return done


def host_dir(drive, name):
    for n in os.listdir(drive):
        if n.upper() == name.upper() and os.path.isdir(os.path.join(drive, n)):
            return os.path.join(drive, n)
    return None


def host_file(drive, name):
    for n in os.listdir(drive):
        if n.upper() == name.upper():
            return os.path.join(drive, n)
    return None


def parse_result(drive):
    out = {}
    with open(os.path.join(drive, "RESULT.TXT"), "rb") as f:
        for line in f.read().decode("ascii", "replace").replace("\r", "").splitlines():
            w = line.split()
            if len(w) >= 3 and w[0] == "job":
                out[int(w[1])] = " ".join(w[2:])
    return out


# ---- negative cases (no Hatari: they damage a copy of a real Atari result) ----------------------

def swap_png_pixels(src, dst):
    """Atari PNG -> same picture with the two bytes of every 16-bit word of the RGBA data swapped."""
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    b = bytearray(im.tobytes())
    b[0::2], b[1::2] = b[1::2], b[0::2]
    Image.frombytes("RGBA", im.size, bytes(b)).save(dst)


def swap_file_bytes(src, dst):
    b = bytearray(open(src, "rb").read())
    n = len(b) - len(b) % 2
    b[0:n:2], b[1:n:2] = b[1:n:2], b[0:n:2]
    open(dst, "wb").write(bytes(b))


def negatives(linux, atari, tmp):
    """Returns [(name, ok, detail)]: each damaged variant must be reported as different."""
    res = []

    def variant(name, mutate):
        d = os.path.join(tmp, name)
        os.makedirs(d)
        names = pngset_cmp.list_pngs(atari["dir"])
        mutate(d, names)
        return d

    def pixswap(d, names):
        for n in names:
            swap_png_pixels(os.path.join(atari["dir"], n), os.path.join(d, n))

    def fileswap(d, names):
        for n in names:
            swap_file_bytes(os.path.join(atari["dir"], n), os.path.join(d, n))

    def one_swapped(d, names):
        for i, n in enumerate(names):
            (swap_png_pixels if i == 0 else shutil.copy)(os.path.join(atari["dir"], n), os.path.join(d, n))

    def dropped(d, names):
        for n in names[1:]:
            shutil.copy(os.path.join(atari["dir"], n), os.path.join(d, n))

    for name, fn in (("pixel byte-swapped Atari set", pixswap), ("file byte-swapped Atari set", fileswap),
                     ("one picture of the Atari set swapped", one_swapped), ("one Atari file missing", dropped)):
        d = variant(name.replace(" ", "_"), fn)
        probs, _ = judge(linux, dict(atari, dir=d))
        res.append((name, bool(probs), probs[0] if probs else "NOT DETECTED"))
    probs, _ = judge(linux, dict(atari, rc=(atari["rc"] or 0) + 1))
    res.append(("different exit code", any(p.startswith("EXIT") for p in probs), probs[0] if probs else "NOT DETECTED"))
    flip = dict(atari, err=b"" if atari["err"].strip() else b"rsc2png: invented message\r\n")
    probs, _ = judge(linux, flip)
    res.append(("message presence flipped", any(p.startswith("MESSAGE") for p in probs), probs[0] if probs else "NOT DETECTED"))
    return res


# ---- main ---------------------------------------------------------------------------------------

def main(argv):
    keep = None
    only = None
    neg = True
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == "--keep":
            keep = argv[i + 1]; i += 1
        elif a == "--only":
            only = set(argv[i + 1].split(",")); i += 1
        elif a == "--no-negative":
            neg = False
        elif a == "--selftest":
            return selftest()
        else:
            print(__doc__)
            return 2
        i += 1

    def log(s):
        print(s, flush=True)

    for tool in (CC, "hatari"):
        if shutil.which(tool) is None:
            log("%s is missing" % tool)
            return 77
    tos = find_tos()
    if not tos:
        log("no EmuTOS image: set RSC2PNG_TOS")
        return 77
    if not os.path.isfile(NATIVE):
        log("build/rsc2png is missing (run scripts/build.sh)")
        return 77
    if not os.path.isdir("/usr/m68k-atari-mint/include"):
        log("libpng for m68k-atari-mint is missing")
        return 77
    work = keep or tempfile.mkdtemp(prefix="be-product-")
    if keep:
        shutil.rmtree(keep, ignore_errors=True)
        os.makedirs(keep)
    try:
        return run(work, tos, only, neg, log)
    finally:
        if not keep:
            shutil.rmtree(work, ignore_errors=True)


def run(work, tos, only, neg, log):
    t_start = time.time()
    drive = os.path.join(work, "drive")
    os.makedirs(os.path.join(drive, "AUTO"))
    if not cross_build(work, log):
        return 1
    log("cross build: PLAIN and SHIM link libpng/libz, no warnings (-std=c99 -Wall -Wextra -Werror)")
    syn = os.path.join(work, "syn")
    descs = {}
    for cid, desc, blob in gen_synth.cases():
        descs[cid] = desc
        for d in (drive, syn):
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, cid + ".RSC"), "wb") as f:
                f.write(blob)
    skipped_real = False
    rsrc = os.path.join(ROOT, "rsrc")
    srcdirs = {}
    for cid, rel, desc in REAL:
        p = os.path.join(rsrc, rel)
        if not os.path.isfile(p):
            skipped_real = True
            continue
        descs[cid] = "real %s: %s" % (rel, desc)
        for d in (drive, syn):
            shutil.copy(p, os.path.join(d, cid + ".RSC"))
    if skipped_real:
        log("real files: SKIPPED (rsrc/ or a selected file is missing)")
    jobs = []
    for cid in sorted(descs):
        if only and cid not in only:
            continue
        has_cicon = cid.startswith("S") and 7 <= int(cid[1:]) <= 22 or cid in ("R07", "R08", "R09", "R10")
        if not has_cicon:
            jobs.append(Job(cid, "P", descs[cid]))
        else:
            jobs.append(Job(cid, "S", descs[cid]))
        if cid in ("S07", "R08"):
            jobs.append(Job(cid, "P", descs[cid] + " (unmodified build, names collide)", collision_demo=True))
        if cid in ("S07", "S10", "S20"):
            jobs.append(Job(cid, "S", descs[cid] + " --pal nvdi", ["-p", "nvdi"]))
            jobs[-1].key = cid + "N"
    # job keys must be unique and 8.3 safe for the Atari side
    seen = set()
    for j in jobs:
        assert j.key not in seen and len(j.outdir) <= 8 and len(j.errfile.split(".")[0]) <= 8, j.key
        seen.add(j.key)
    with open(os.path.join(drive, "JOBS.TXT"), "wb") as f:
        for j in jobs:
            prog = "C:\\RSC2PNG.PRG" if j.mode == "P" else "C:\\RSCSHIM.PRG"
            f.write(("%s\r\n%s\r\n%s\r\n%s\r\n" % (prog, j.outdir, j.argstr(), j.errfile)).encode())
    timeout = int(os.environ.get("ATARI_TIMEOUT", "900"))
    log("%d jobs, one Hatari boot, timeout %d s" % (len(jobs), timeout))
    done = run_hatari(drive, tos, timeout, log)
    if not os.path.isfile(os.path.join(drive, "RESULT.TXT")):
        log("FAIL: no RESULT.TXT, the starter did not run")
        return 1
    results = parse_result(drive)
    fails = 0
    first_ok = None
    for n, j in enumerate(jobs, 1):
        lin = run_linux(j, syn, work)
        r = results.get(n, "missing")
        ad = host_dir(drive, j.outdir) or os.path.join(work, "no-output-dir")
        os.makedirs(ad, exist_ok=True)
        ef = host_file(drive, j.errfile)
        err = open(ef, "rb").read() if ef else b""
        if not r.startswith("exit "):
            log("FAIL %-5s %s: Atari job state '%s'" % (j.key, j.desc, r))
            fails += 1
            continue
        atari = dict(rc=int(r.split()[1]), err=err, dir=ad)
        probs, notes = judge(lin, atari, j.collision_demo, j.mode == "S")
        if probs:
            fails += 1
            log("FAIL %-5s %s" % (j.key, j.desc))
            for p in probs[:6]:
                log("       " + p)
        else:
            log("ok   %-5s %s: exit %d, %s" % (j.key, j.desc, atari["rc"], "; ".join(notes)))
            if first_ok is None and not j.collision_demo and len(pngset_cmp.list_pngs(ad)) > 1 and j.key == "S07S":
                first_ok = (lin, atari)
    if not done:
        log("FAIL: Hatari did not finish the job list (no done line): raise ATARI_TIMEOUT")
        fails += 1
    if neg:
        if first_ok is None:
            log("FAIL: negative cases need the result of job S07S")
            fails += 1
        else:
            tmp = os.path.join(work, "neg")
            os.makedirs(tmp)
            for name, ok, detail in negatives(first_ok[0], first_ok[1], tmp):
                if ok:
                    log("ok   negative: %s is reported (%s)" % (name, detail))
                else:
                    fails += 1
                    log("FAIL negative: %s was NOT reported" % name)
    log("runtime %.0f s" % (time.time() - t_start))
    if fails:
        log("be-product: %d failed" % fails)
        return 1
    if skipped_real:
        log("be-product: synthetic files equal on Atari; real files SKIPPED (rsrc/ missing)")
        return 77
    log("be-product: all %d jobs equal on Atari and Linux" % len(jobs))
    return 0


def selftest():
    """The judge must pass equal results and report every kind of difference (no Hatari)."""
    from PIL import Image
    tmp = tempfile.mkdtemp(prefix="be-product-self-")
    bad = 0
    try:
        def mk(name, colors):
            d = os.path.join(tmp, name)
            os.makedirs(d)
            for i, c in enumerate(colors):
                Image.new("RGBA", (5, 3), c).save(os.path.join(d, "f%d.png" % i))
            return d
        a, b = mk("a", [(1, 2, 3, 255), (9, 9, 9, 255)]), mk("b", [(1, 2, 3, 255), (9, 9, 9, 255)])
        lin = dict(rc=0, err=b"", dir=a)
        ata = dict(rc=0, err=b"", dir=b)
        probs, _ = judge(lin, ata)
        print("%s equal results pass" % ("ok  " if not probs else "FAIL"))
        bad += bool(probs)
        res = negatives(lin, ata, os.path.join(tmp, "n2"))
        for name, ok, detail in res:
            print("%s negative %s: %s" % ("ok  " if ok else "FAIL", name, detail))
        bad += sum(1 for _, ok, _ in res if not ok)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest %s" % ("failed" if bad else "ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
