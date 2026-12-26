#!/usr/bin/env bash
# What CI runs: the tests at -O0, -O2 and -O3, then a program that depends on the package (test/interop) checked in both
# directions against Python's zlib and the system gzip, and a build of the benchmark. Only failures and one summary line
# per part are printed.
#   test/run.sh                 everything
#   test/run.sh FILE.xl ...     the tests of these source files (and what they import), at -O0 only
#   XLANG_STD=<std>/src         another stdlib than the one xl would take
#   TEST_JOBS=2                 the most parts at a time (default: one per CPU)
set -u
cd "$(dirname "$0")/.." || exit 1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

std=()
if [ -n "${XLANG_STD:-}" ]; then std=("--std=$XLANG_STD"); fi

if [ "$#" -gt 0 ]; then
  fail=0
  for file in "$@"; do
    if xl test ${std[@]+"${std[@]}"} --test "$file" >"$work/log" 2>&1; then
      echo "ok   $file $(grep -E "passed \([0-9]+ tests?\)" "$work/log")"
    else
      grep -m 30 -E "^(error|warning)|-->|<=======|panic|assert| FAIL|✗|x " "$work/log"
      fail=1
    fi
  done
  exit $fail
fi

jobs=${TEST_JOBS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo "${NUMBER_OF_PROCESSORS:-2}")}
xl pkg install || exit 1

# part NAME COMMAND...: runs the command with its output kept in $work/NAME
part() {
  local name=$1
  shift
  while [ "$(jobs -rp | wc -l)" -ge "$jobs" ]; do wait -n 2>/dev/null || sleep 1; done
  ( "$@" >"$work/$name.log" 2>&1; echo $? >"$work/$name.status" ) &
}

for opt in O0 O2 O3; do part "test-$opt" timeout 900 xl test ${std[@]+"${std[@]}"} -j 1 "-$opt"; done

# The package is a module of its own here, without the test code, as xl builds it for a user.
src=$PWD/src
tmp=$work
if command -v cygpath >/dev/null; then
  src=$(cygpath -m "$src")
  tmp=$(cygpath -m "$work")
fi
interop() {
  local python
  # Windows may have a python3 on the PATH that only points at a store page.
  python=python3
  "$python" -c "" 2>/dev/null || python=python
  for opt in O0 O3; do
    mkdir -p "$work/$opt"
    xl build ${std[@]+"${std[@]}"} "-$opt" test/interop/main.xl -M "github.com/hasirciogluhq/xl-compress=$src" \
      -o "$tmp/interop-$opt.exe" || return 1
    "$python" -I test/interop.py "$tmp/interop-$opt.exe" "$tmp/$opt" || return 1
  done
}
part interop interop
part bench xl build ${std[@]+"${std[@]}"} -O3 bench/flate.xl -o "$tmp/bench.exe"
wait

fail=0
for status in "$work"/*.status; do
  name=$(basename "$status" .status)
  if [ "$(cat "$status")" = 0 ]; then
    echo "ok   $name $(grep -E "passed|^Tests" "$work/$name.log" | tr -s ' ' | tr '\n' ' ')"
  else
    echo "FAIL $name"
    grep -m 40 -E "^(error|warning)|-->|<=======|panic|assert| FAIL|✗|x |Error" "$work/$name.log" || tail -n 40 "$work/$name.log"
    fail=1
  fi
done
exit $fail
