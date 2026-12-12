#!/usr/bin/env bash
# Run from any directory. The output directory must be new and private.
set -euo pipefail
umask 077
if [[ $# != 2 ]]; then
    echo "usage: bash run.sh H103/H100/states NEW_OUTPUT_DIR" >&2
    exit 2
fi
src=$(cd -- "$(dirname -- "$0")" && pwd -P)
states=$(realpath -e -- "$1")
mkdir -- "$2"
out=$(realpath -e -- "$2")
mkdir "$out"/{tmp,home,cache}
rust=$(rustup which rustc)
systemd-run --user --quiet --collect --wait --pipe --same-dir \
    -p MemoryMax=3G -p MemorySwapMax=0 -p Nice=17 -p IOSchedulingClass=idle \
    -p RuntimeMaxSec=180s -p LimitCORE=0 -p UMask=0077 \
    /usr/bin/env LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-/opt/cuda/lib64}" \
    TMPDIR="$out/tmp" HOME="$out/home" CUDA_CACHE_PATH="$out/cache" \
    CUDA_VISIBLE_DEVICES=0 CUDA_DEVICE_ORDER=PCI_BUS_ID \
    bash -s -- "$src" "$states" "$out" "$rust" >"$out/run.log" 2>&1 <<'RUN'
set -euo pipefail
src=$1 states=$2 out=$3 rust=$4
cd "$out"
cg=/sys/fs/cgroup$(awk -F: '$1=="0" {print $3}' /proc/self/cgroup)
[[ $(cat "$cg/memory.max") == 3221225472 && $(cat "$cg/memory.swap.max") == 0 ]]
preflight() {
    local n=$1 available gpu
    available=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)
    echo "n=$n MemAvailable_KiB=$available"
    (( available >= 11*1024*1024 )) || { echo "Insufficient RAM reserve"; exit 1; }
    gpu=$(nvidia-smi --query-gpu=index,name,memory.free,utilization.gpu,temperature.gpu \
        --format=csv,noheader,nounits)
    echo "$gpu"
    # One RTX 3060, 4 GiB reserve and 512 MiB context/scratch margin.
    awk -F', ' -v n="$n" 'END {
        if (NR != 1 || $1 != 0 || $2 != "NVIDIA GeForce RTX 3060" ||
            $3 !~ /^[0-9]+$/ || $4 !~ /^[0-9]+$/ || $5 !~ /^[0-9]+([.][0-9]+)?$/ ||
            $3 < 4608 + (34*n + 16*1048576)/1048576 || $4 > 75 || $5 >= 75) exit 1
    }' <<<"$gpu" || { echo "GPU preflight declined"; exit 1; }
}
preflight 0
date --iso-8601=seconds
"$rust" --version
/opt/cuda/bin/nvcc --version
sha256sum "$src"/{run.sh,resident.cu,cpu.rs} "$src/../../examples"/{hundred.rs,hundred/affine.rs}
"$rust" --edition 2024 -Dwarnings --crate-type staticlib -C opt-level=3 -C panic=abort \
    "$src/cpu.rs" -o cpu.a
/opt/cuda/bin/nvcc -arch=sm_86 -O3 -std=c++17 "$src/resident.cu" cpu.a -o resident
sha256sum resident
echo 'input,n,checksum,spikes,round,excitatory,inhibitory,device_bytes,upload_once_ms,kernel_ms,max_tile_ms,download_ms,cpu_ms,round_wall_ms,peak_rss_kib' > results.csv
measure() {
    echo "$@"
    preflight "$1"
    timeout --kill-after=3s 90s ./resident "$@" >> results.csv
    tail -1 results.csv
    echo "group_peak_bytes=$(cat "$cg/memory.peak")"
    cat "$cg/memory.events"
}
measure 5120 silent
measure 5120 dense
measure 10240 mixed
measure 100000 "$states/0-1.nvm"
measure 1000000 "$states/2-1.nvm"
measure 100000000 "$states/12-1.nvm"
[[ $(wc -l < results.csv) == 25 ]]
date --iso-8601=seconds
echo 'PASS'
RUN
cat "$out/run.log"
