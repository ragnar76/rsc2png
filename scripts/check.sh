#!/bin/sh
# One command for all checks. Every stage prints exactly one summary line.
# Exit code is non-zero if any stage FAILED. A SKIPPED stage (tool or data missing) is
# printed as such and does not fail; a stage skipped because build failed is covered by
# the failed build stage itself.
# Every product invocation in the tests runs under a timeout (see docs/test-plan.md).
cd "$(dirname "$0")/.." || exit 1
LOG=$(mktemp -d)
bad=0; npass=0; nskip=0; nfail=0

# stage NAME PREREQ_OK COMMAND...   (PREREQ_OK=1 runs it; 0 gives SKIPPED)
# Exit code 77 or 3 means "skipped with a reason" (the reason is the last output line).
stage() {
  name=$1; ok=$2; shift 2
  if [ "$ok" != 1 ]; then
    printf '%-9s SKIPPED (%s)\n' "$name" "$ok"; nskip=$((nskip+1)); return 2
  fi
  "$@" >"$LOG/$name.out" 2>&1; rc=$?
  last=$(tail -n 1 "$LOG/$name.out")
  case $rc in
    0) printf '%-9s PASS\n' "$name"; npass=$((npass+1)) ;;
    3|77) printf '%-9s SKIPPED (%s)\n' "$name" "$last"; nskip=$((nskip+1)); return 2 ;;
    *) printf '%-9s FAIL (%s) -> %s\n' "$name" "$last" "$LOG/$name.out"; bad=1; nfail=$((nfail+1)); return 1 ;;
  esac
}

stage build 1 scripts/build.sh;          build=$?
[ $build -eq 0 ] || bad=1   # a build that did not pass fails, whatever its exit code was
if [ $build -eq 0 ]; then b=1; else b="build did not pass"; fi
stage lint 1 scripts/lint.sh
stage selftest 1 python3 -I tests/run_tests.py --selftest
stage be-env 1 tests/be/selftest.sh
stage be-cmp 1 python3 -I tests/be/test_pngset_cmp.py
stage be-run 1 tests/be/run_selftest.sh
stage be-pself 1 python3 -I tests/be/product_run.py --selftest
stage be-product "$b" python3 -I tests/be/product_run.py
stage cross 1 tests/cross_compile.sh
stage pngout 1 python3 -I tests/test_png_out.py
stage palette 1 python3 -I tests/test_palette.py
stage test "$b" python3 -I tests/run_tests.py
stage reader "$b" python3 -I tests/test_reader.py
stage icon "$b" python3 -I tests/test_icon.py
stage iconmore "$b" python3 -I tests/test_icon_more.py
stage freeimage "$b" python3 -I tests/test_freeimage.py
stage broken "$b" python3 -I tests/test_broken.py
stage brokensan "$b" python3 -I tests/test_broken.py --san
stage brokenself 1 python3 -I tests/test_broken.py --selftest
stage cicon "$b" python3 -I tests/test_cicon.py
stage ciconsan "$b" python3 -I tests/test_cicon.py --san
stage ciconself 1 python3 -I tests/test_cicon.py --selftest
stage chain "$b" python3 -I tests/test_chain.py
stage chainsan "$b" python3 -I tests/test_chain.py --san
stage chainself 1 python3 -I tests/test_chain.py --selftest
stage chainmut 1 python3 -I tests/test_chain.py --mutants
stage limits "$b" python3 -I tests/test_limits.py
stage limitssan "$b" python3 -I tests/test_limits.py --san
stage limitsself 1 python3 -I tests/test_limits.py --selftest
stage limitsmut 1 python3 -I tests/test_limits.py --mutants
stage cparse "$b" python3 -I tests/test_cparse.py
stage cparsesan "$b" python3 -I tests/test_cparse.py --san
stage cparsemut 1 python3 -I tests/test_cparse.py --selftest
stage palopt "$b" python3 -I tests/test_palopt.py
stage paloptsan "$b" python3 -I tests/test_palopt.py --san
stage paloptself "$b" python3 -I tests/test_palopt.py --selftest
stage realfiles "$b" python3 -I tests/check_real.py
stage realmut "$b" python3 -I tests/check_real.py --mutate
stage realself "$b" python3 -I tests/check_real.py --selftest
printf 'summary: %d passed, %d skipped, %d failed\n' "$npass" "$nskip" "$nfail"
exit $bad
