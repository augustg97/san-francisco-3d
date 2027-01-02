#!/bin/bash
# the whole traffic file from the raw data, with its checks
cd /home/user/sf && python3 tools/tr_graph.py $1 >/tmp/g.txt && python3 tools/tr_walk.py >/tmp/w.txt && python3 tools/tr_check.py >/tmp/c.txt && grep -v 'len 2\.\|len 3\.5' <(python3 tools/tr_gap.py v)
python3 /home/user/sf/tools/tr_spots.py ${T:-/home/user/sf/raw/traffic/traffic.json}
