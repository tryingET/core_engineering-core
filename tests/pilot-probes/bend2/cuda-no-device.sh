#!/usr/bin/env bash
# Linux-only negative control for the Bend 2 pilot; never a positive device gate.
# Usage: CUDA_HOME=/path/to/cuda bash tests/pilot-probes/bend2/cuda-no-device.sh /path/to/Bend-git
# Requires the pinned commit locally, bun, clang, the CUDA driver, headers and linkable libnvrtc.
# If your toolkit isn't in the loader's search path, set LD_LIBRARY_PATH as for a normal CUDA build.
set -euo pipefail
blocked() { printf 'BLOCKED: %s\n' "$*" >&2; exit 2; }
fail()    { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
[[ $# == 1 ]] || blocked 'provide a Bend Git checkout containing 2.0.40'
[[ $(uname -s) == Linux ]] || blocked 'Linux/CUDA only (no Metal assertion)'
for tool in bun git tar clang ldd timeout; do command -v "$tool" >/dev/null || blocked "missing $tool"; done
pin=624dd9f4607cd29b0871a9b96d413bfb11e92f52
repo=$(cd "$1" && pwd -P) || blocked 'Bend repository unavailable'
git --no-replace-objects -C "$repo" cat-file -e "$pin^{commit}" || blocked "missing commit $pin"
[[ -n ${CUDA_HOME:-} ]] || blocked 'set CUDA_HOME to the Linux toolkit directory'
CUDA_HOME=$(cd "$CUDA_HOME" && pwd -P) || blocked 'CUDA_HOME unavailable'
export CUDA_HOME
[[ -r $CUDA_HOME/include/nvrtc.h && -r $CUDA_HOME/include/cuda.h ]] || blocked 'missing CUDA headers'
work=$(mktemp -d); trap 'rm -rf -- "$work"' EXIT
cd "$work"
git --no-replace-objects -C "$repo" archive "$pin" bend2 demos/pure_par_sum/main.bend | tar -xf -
export CC=clang BEND_NO_TELEMETRY=1 BENDRTS='' CUDA_VISIBLE_DEVICES=-1 HOME="$PWD/home"
mkdir "$HOME"
# Shrink the pinned upstream example, preserving the executed bang; sum(0..7) = 28.
sed 's/sum!(16n, 0n)/sum!(3n, 0n)/' demos/pure_par_sum/main.bend > bang.bend
grep -Fq 'IO.print(Nat.show(sum!(3n, 0n)))' bang.bend || fail 'unexpected compiler demo'
printf 'import Base\ndef main() -> IO(Unit):\n  IO.print("28")\n' > no-bang.bend
for fixture in bang no-bang; do
  timeout 120 bun bend2/main.ts "$fixture.bend" -o "$fixture" || fail "cannot build $fixture (see compiler diagnostic above)"
  [[ -x $fixture ]] || fail "missing fresh $fixture executable"
done
links=$(ldd ./bang) || blocked 'ldd could not resolve the CUDA executable'
[[ $links != *'not found'* ]] || blocked "$links"
grep -Eq '^\s*libnvrtc\.so[^ ]* => /' <<<"$links" || blocked 'bang binary did not link the real NVRTC library'
[[ ! -e bang.gpu ]] || fail 'hidden-device build unexpectedly produced a GPU image'

# Link evidence alone and forced-on flags alone can both pass without a device.
expect_28() {
  local output
  output=$(timeout 30 "$@") || fail "expected successful exit from: $*"
  [[ $output == 28 ]] || fail "expected 28 from: $*; got: $output"
}
expect_28 ./bang +RTS --threads 1 -RTS
expect_28 ./no-bang +RTS --threads 1 --gpu on -RTS
status=0; timeout 30 ./bang +RTS --threads 1 --gpu on -RTS >out 2>err || status=$?
[[ $status == 1 && ! -s out ]] || fail "forced bang: expected rc=1 and no result, got rc=$status stdout=$(cat out)"
grep -Eq '^bend: (cuInit|cuDeviceGet) failed: CUDA_ERROR_NO_DEVICE$' err || { cat err >&2; blocked 'could not establish the specific no-device diagnostic'; }
printf 'PASS (negative controls only): linked bang fell back to CPU (28); forced no-bang also returned 28; forced bang failed with %s. No positive GPU evidence.\n' "$(cat err)"
