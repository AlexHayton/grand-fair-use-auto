#!/usr/bin/env bash
# The AI type, mode and kill award each CHANGE_PED_TYPE type gives in
# GTA8.EXE (docs/M6B_PROBES.md, CHANGE_PED_TYPE numbering and score).
# Headless and silent: run.py with --script uses SDL's dummy drivers.
#
#     bash tools/dosprobe/ped_score.sh [TYPE...]     # default: all of them
#
# A TYPE may carry a delay in frames, e.g. 7_95, to re-type the peds later or
# sooner (ppc-tool's ped_score_<type>_<delay> preset). Controls: none must read
# type 25 and pay 1800; 21, 22 and 42 must read 24, 26 and 44.
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${PPC_DATA:?set PPC_DATA to the game folder}"
types=("$@")
if [ ${#types[@]} -eq 0 ]; then
    # 23 and 26 shoot him dead before the rocket goes unless they are
    # changed 13 frames later, as the rocket leaves.
    types=(none 21 22 42 0 1 2 4 5 6 7 8 10 11 12 13 23_113 24 25 26_113 41 44 45 46)
fi
cargo build -q -p ppc-tool
for t in "${types[@]}"; do
    overlay=tools/dosprobe/build/overlays/ped_score_$t
    out=tools/dosprobe/out/ped_score_$t
    ./target/debug/ppc-tool probe-overlay "ped_score_$t" --out "$overlay" > /dev/null
    rm -rf "$out"
    python3 tools/dosprobe/run.py --data "$PPC_DATA" --overlay "$overlay" \
        --script tools/dosprobe/scripts/ped_score.probe --out "$out" \
        --cycles 150000 --fast > "$out.log" 2>&1 || { echo "$t: run failed (see $out.log)"; continue; }
    python3 -I tools/dosprobe/gta8.py --data "$PPC_DATA" pedscore "$t" \
        "$out/early.bin" "$out/types.bin" "$out/after.bin"
done
