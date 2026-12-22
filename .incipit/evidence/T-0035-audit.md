# Audit T-0035 (docs/colour-icon-export.md)

Verdict: PASS. No finding that breaks the spec or the evidence. Notes below.

## Scope (read, git)
- `git show --stat c020b0d`: adds only docs/colour-icon-export.md (112 lines). read
- `git show --stat 7372f91`: only .incipit/tasks/T-0035.json. read
- `git log -- docs/colour-icon-export.md`: one commit (c020b0d), so unchanged since the tester's verdict. read
- `git diff --stat c020b0d HEAD -- src SPEC.md tests scripts docs`: no change in src/ or SPEC.md. Tests/scripts/test-plan changes in that range belong to T-0034 (0b99ace and later), not to T-0035. read
- Criterion 8 (no code change): met. Not run: scripts/check.sh (cannot run).

## Statements against SPEC and src (read)
- File names, _sel, has_sel (sel_data long != 0), all depths, N = planes: SPEC 53/55; cicon_export.c:133, cicon.c:124, cicon_export.c:210-221. OK.
- Mask rule: SPEC 55; cicon.c:108 (sel_mask long 0 -> normal mask offset). OK.
- >8 planes and 0 planes message byte-exact with cicon.c:259-262; repeat message byte-exact with cicon_export.c:182-185; object message form cicon.c:235; "entry count is too large" cicon.c:276; "exceeds the limit of 2048 pixels" cicon.c:274. OK.
- Repeat rule per object (`seen` local to cicon_export), invalid entry does not reserve (`continue` before plane_repeat). OK.
- Limits: PNG_LIMIT 10000, MAX_PIXELS 8388608 (png_out.h:30,36), CICON_MAX_ENTRIES 256, CICON_MAX_SIDE 2048 (cicon.h:13-15). Messages byte-exact with png_out.c:125-133. OK.
- Help text byte-exact with main.c:33; -p/--pal exact names, separate arg, error -> -1 (take_pal main.c:108-123); exit 2 and last wins per SPEC 53. OK.
- F1 message main.c:320 and the condition `rc == 0 && png_out_written() == 0` (no second message after a defect); no-exportable message main.c:311. OK.
- Pen mapping: table and 2^N-1 rule match cicon_pen.c:9-17; layout contiguous matches cicon_pen.h:14, cicon_pen.c:26-28. Pixel 15 only reached at 5+ planes (at 4 planes it is 2^4-1 = pen 1): correct.
- Palette facts (256 entries, round-half-up, no file read, origin/licence undetermined, owner's assumption, nvdi 60/248 swapped-looking): palette.c:1-17, SPEC 59/126. OK.

## Point (2): strength of the "unconfirmed" flags
- Layout, pixel-to-pen, pixel 15 at 5..8 planes, pixel 2^N-1 at 5..7 planes: exactly the wording of cicon_pen.h:2-4,19. OK.
- 8-plane second candidate (pen = pixel+1, pixel 15 = pen 16), no rule for 3 and 5..7 planes, pen versus register / T-0016: SPEC 128/129. Not stronger, not weaker.
- Palette origin/licence: only "not determined", owner's assumption unverified. OK, no licence claim.
- Palette labels (doc line 63): the doc marks "labels gem/nvdi are the owner's" as **Unconfirmed**. SPEC 129 says only "Labels by the owner" and does not call them unconfirmed. The second half of the bullet (which palette fits which mapping is tied to the open mapping point) is correct and SPEC-backed (SPEC 129 "choice of mapping and of palette are tied"). View: acceptable, not a FAIL, but slightly misleading because it flags the label itself as unconfirmed, which SPEC does not. Suggest (note, optional): say "the labels are the owner's; the match between palette and mapping is open", without the word unconfirmed on the labels. derived
- No claim about rsrc/ files. OK.

## Point (3): transparent pixel
- SPEC 57 gives (255,255,255,0) only for mono (G_ICON). SPEC 59 and the rest of section 5 give no colour value for transparent colour-icon pixels, only "mask bit 0 gives a fully transparent pixel" for mono and alpha statements. read
- Code: cicon_export.c:81-84 writes (0,0,0,0). read
- Doc line 21 states (0,0,0,0) as what the product does. It does not contradict the SPEC (SPEC is silent for colour). It is a spec gap (inconsistent with mono (255,255,255,0), where the RGB under alpha 0 differs): the doc only reports the code, it does not decide. Recommendation: owner/architect to decide whether SPEC should state (0,0,0,0) or require 255,255,255; the doc follows that decision. Not a FAIL. derived

## Other notes
- Doc line 111-112 says "A file without any exportable object gives `no exportable images or icons found`". The code (main.c:310-312) prints that only when the file has no items and no images at all; a file whose objects are all skipped as defective gives the defect messages and non-zero exit but not that text. Slightly loose, no wrong value. read/derived
- Implementer's source list: spot-checked 8 entries (file names cicon_export.c:133; cicon.c:124 has_sel; mask rule cicon.c:108; >8 message cicon.c:257-263; repeat cicon_export.c:174-190; png_out.c:122-134; main.c:318-321; palette.c:10-11). All match. Mismatches: cicon.h:294/295/296 are wrong (cicon.h has 61 lines; the constants are at 13-15); png_out.h "25-33" is only roughly right (real 25-37 with the macros at 30 and 36), with the garbled "file lines 385-393 of listing" remark. These errors are only in the ticket comment, not in the doc (the doc quotes no line numbers). 
- Style: headings and bullets with SPEC section references like docs/mono-icon-export.md. English. No TODO or placeholder text found by reading the file. read
- Not verified (no run): that the doc messages appear at run time as quoted (read from source only); scripts/check.sh status; behaviour with real files.
