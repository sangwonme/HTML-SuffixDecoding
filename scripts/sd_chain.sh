#!/usr/bin/env bash
# GPU chain for the UI-cache study, one model process at a time (each holds ../.gpu_busy while it runs):
#   1. record: plain Gemma answers the team's 51 requests (evaluation prompts, never cached)
#   2. build:  Gemma answers the cache requests (use cases, their taps, extra requests) -> runs/cache
#   3. time:   the 51 requests' prompts x {gemma, tree, ours}, 3 reps, shuffled -> runs/sd_bench/report.md
# Usage: GENUI_MODEL=<model folder> bash scripts/sd_chain.sh [skip-record]
set -euo pipefail
cd "$(dirname "$0")/.."
PY=".venv/Scripts/python.exe -I"
mkdir -p runs/sd_bench runs/cache
[ "${1:-}" = skip-record ] || $PY scripts/bench_sd.py record >> runs/sd_bench/record.log 2>&1
$PY scripts/build_cache.py --model genui.gemma_model:ours >> runs/cache/build.log 2>&1
$PY scripts/bench_sd.py time --reps 3 >> runs/sd_bench/time.log 2>&1
$PY scripts/bench_sd.py report >> runs/sd_bench/time.log 2>&1
