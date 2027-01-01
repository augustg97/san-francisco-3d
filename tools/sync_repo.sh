#!/bin/bash
# copies the page, its tools, the building files and the guide into the GitHub clone (raw data stays out)
D=${1:-/home/user/san-francisco-3d}; cd "$(dirname "$0")/.." && mkdir -p "$D" && rm -rf "$D/site" "$D/tools" "$D/buildings" "$D/art" "$D/docs" "$D/licenses" && tar cf - --exclude=site/skin --exclude=site/data/skin.json --exclude=__pycache__ --exclude='*.pyc' --exclude=tools/private_names.py --exclude=tools/hist/search0.json --exclude=tools/sha.txt site tools buildings art | tar xf - -C "$D" && cp -r repo/. "$D/" && du -sh "$D/site" "$D/tools" "$D/buildings" "$D/art"
