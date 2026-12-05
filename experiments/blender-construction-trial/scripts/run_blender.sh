#!/usr/bin/env bash
set -euo pipefail

usage() {
  printf 'Usage: %s SCRIPT [SCRIPT_ARGS... ]\n' "$0" >&2
  exit 2
}

[[ $# -ge 1 ]] || usage
script_path=$1
shift
[[ -f "$script_path" ]] || { printf 'Python script not found: %s\n' "$script_path" >&2; exit 2; }
command -v blender >/dev/null 2>&1 || { printf 'Installed blender executable not found on PATH\n' >&2; exit 127; }
command -v flock >/dev/null 2>&1 || { printf 'flock executable not found on PATH\n' >&2; exit 127; }

cache_dir=/home/ben/.cache/creature-kernel/blender-trial-20261004
mkdir -p "$cache_dir"

# Keep one task-local lock across the complete Blender process so build and
# render attempts cannot overlap or contend for the pinned CPU budget.
export OMP_NUM_THREADS=2
export OPENBLAS_NUM_THREADS=2
exec flock "$cache_dir/blender-task.lock" blender \
  --background \
  --factory-startup \
  --threads 2 \
  --python-exit-code 1 \
  --python "$script_path" \
  -- "$@"
