#!/bin/sh
# Boot EmuTOS headless in Hatari with HOSTDIR as drive C:. Programs in HOSTDIR/AUTO run at boot.
# usage: run_hatari.sh HOSTDIR [VBLS]       (VBLS = emulated frames before Hatari exits)
# Environment: RSC2PNG_TOS = path of an EmuTOS image (default: first match below).
# Exit codes: 0 ran, 77 prerequisite missing (hatari or TOS image).
hostdir=$1; vbls=${2:-1500}
command -v hatari >/dev/null 2>&1 || { echo "hatari is missing"; exit 77; }
tos=${RSC2PNG_TOS:-}
if [ -z "$tos" ]; then
  for c in "$HOME"/Schreibtisch/emutos-512k-1.4/etos512de.img "$HOME"/Desktop/emutos-512k-1.4/etos512de.img; do
    [ -f "$c" ] && tos=$c && break
  done
fi
[ -n "$tos" ] && [ -f "$tos" ] || { echo "no EmuTOS image: set RSC2PNG_TOS"; exit 77; }
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 300 hatari --tos "$tos" --machine st \
  --fast-boot true --gemdos-drive C --sound off --confirm-quit false --run-vbls "$vbls" "$hostdir/" >/dev/null 2>&1
exit 0
