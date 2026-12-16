#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
H=${V6A:-/dev/shm/midnight6a}
export V6A=${V6B:-/dev/shm/midnight6b}
test "$H" != "$V6A"
run-bpy v6a/check.py grip one lane
run-bpy v6a/check.py camera
# The last three camera setups are V6A originals. Use them for the contact check only.
for n in footfall contact mother;do ln -s "$H/scenes/$n.blend" "$V6A/scenes/$n.blend";done
trap 'for n in footfall contact mother; do test ! -L "$V6A/scenes/$n.blend" || unlink "$V6A/scenes/$n.blend"; done' EXIT
run-bpy v6a/touch.py
