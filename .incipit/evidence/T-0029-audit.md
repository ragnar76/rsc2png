# T-0029 audit

Verdict: PASS.

## Read findings
- read: `git show --stat 0f47863` touches src/png_out.h (1 line), .incipit/decisions.json, .incipit/tasks/T-0029.json. No other src file.
- read: `git diff 8a026bb HEAD --stat -- src SPEC.md tests scripts` is empty: src/ unchanged since the tester's verdict; SPEC, tests, scripts untouched.
- read: src/png_out.h:29-31 `#ifndef PNG_LIMIT` / `#define PNG_LIMIT 10000ul` / `#endif`; one definition. grep of src/ for getenv found no hit; no argv path for the limit.
- read: comment at png_out.h:25-28 does not name the value; accurate (counted in png_out_write, build-time override). Not stale.
- read: value equals SPEC.md section 5 (line 56: released values 10000 and 8388608).

## Tester evidence
- read: the 10000/10001-object synthetic file generator is not in the repository (tester says it is in the scratchpad). grep for "10001" in tests/ and scripts/ finds nothing. So the exact boundary at 10000 is not guarded by any test in the repository. The result is credible by the tester's description (oracle count 10001, both compilers, matching message), but not reproducible from the repo.
- read: T-0024 (open) clarification A4 requires a default-build check at exactly 10000 (exit 0) and 10001 (one message, non-zero, 10000 PNGs) with a hand-built file of tiny G_IMAGE objects. This covers the boundary. Note for T-0024: tests/rscgen_objs.py cannot build that many objects (16-bit header offsets, per the tester), so the tester there needs a generator with a shared BITBLK and an object table extending past 64 KB; the ticket does not say this explicitly. Derived: the ticket as written is sufficient in intent, but the generator limitation is a risk to flag.
- read: the "388" figure comes from tests/count_objects.py, which counts G_IMAGE/G_ICON/G_CICON objects (one per object), not PNGs. Colour-icon chain entries and _sel images are not counted. So 388 is an object count, not a count of PNGs the product will write. SPEC section 5 itself estimates about 8 PNGs per colour icon (about 3100 for 388), still under 10000 (derived, spec estimate, not measured).
- read: the tester's evidence states the 388 is an oracle count; it states that T-0015 still must count colour icon files. Consistent.

## Open for T-0015 (SPEC section 11 line 132)
Count real PNGs (normal, _sel, every chain entry) for each colour icon file in rsrc/ once colour icons are exported; raise PNG_LIMIT by owner decision if any file exceeds 10000.

## Not verifiable without running
Build and check.sh results (14 pass, realfiles fail identical to the parent), the 10000/10001 behaviour, -DPNG_LIMIT=5 override, and the m68k compile. I take these from the tester's evidence only; the code change is a single-constant edit, so they are plausible.

## Notes
Not a finding: PNG_LIMIT boundary guard is deferred to T-0024.
