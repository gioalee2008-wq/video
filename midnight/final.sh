#!/bin/sh
# Re-run from the repository root to resume completed frames after interruption.
set -eu
: "${BLENDER_PY:?Set BLENDER_PY}" "${POST_PY:?Set POST_PY}"
export OPENBLAS_NUM_THREADS=1
for stage in night town dawn photo; do
    "$BLENDER_PY" midnight/shoot.py "$stage" --final
done
"$POST_PY" midnight/edit.py --final
