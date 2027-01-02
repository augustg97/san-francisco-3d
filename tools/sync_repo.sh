#!/bin/bash
# copies the page, its tools, the building files and the guide into the GitHub clone (raw data stays out)
D=${1:-/home/user/san-francisco-3d}; cd "$(dirname "$0")/.." || exit 1
# every deploy packs the building files into the page's data, so both must already say the same (names taken out of one only come back)
python3 tools/cityfile.py close >/dev/null && git diff --quiet -- site/data || { echo "building files and site/data differ: run tools/cityfile.py open, look at the diff, commit, then sync"; exit 1; }
mkdir -p "$D" && rm -rf "$D/site" "$D/tools" "$D/buildings" "$D/art" "$D/docs" "$D/licenses" && tar cf - --exclude=site/skin --exclude=site/data/skin.json --exclude=__pycache__ --exclude='*.pyc' --exclude=tools/private_names.py --exclude=tools/hist/search0.json --exclude=tools/sha.txt site tools buildings art | tar xf - -C "$D" && cp -r repo/. "$D/" && du -sh "$D/site" "$D/tools" "$D/buildings" "$D/art"
