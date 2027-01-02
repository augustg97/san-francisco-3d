#!/bin/bash
# builds the traffic core and runs it: tr_sim.sh minutes seeds...
cd /home/user/sf/tools/ue/traffic && g++ -O2 -std=c++17 -Wall -Wextra -Wshadow -o /tmp/sftest SFTraffic.cpp test.cpp 2>/tmp/warn.txt; grep -c warning /tmp/warn.txt; m=$1; shift
for s in "$@"; do timeout 100 /tmp/sftest ${T:-/home/user/sf/raw/traffic/traffic.json} ${C:-300} ${P:-400} $m $s >/tmp/t$s.txt & done; wait; for s in "$@"; do grep -v "standing:\|  on \|^$" /tmp/t$s.txt | cut -c1-${W:-230}; done
