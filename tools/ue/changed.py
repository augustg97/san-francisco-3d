#!/usr/bin/env python3
"""Which squares have new walls since an older commit: changed.py <old commit> [x0,y0,x1,y1 [square size]]
Prints the fronts that changed and, with an area, the names of its squares (t3_2) to export again with city.js only=..."""
import base64, gzip, json, subprocess, sys
from pathlib import Path
TOP = Path(__file__).resolve().parents[2]
def fronts(text):
    return {f['k']: f for f in json.loads(gzip.decompress(base64.b64decode(json.loads(text)['z'])))}
def main():
    old = fronts(subprocess.run(['git', '-C', str(TOP), 'show', sys.argv[1] + ':site/data/fronts.json'], capture_output=True, check=True).stdout)
    new = fronts((TOP / 'site/data/fronts.json').read_bytes())
    hit = [f for k in old.keys() | new.keys() if old.get(k) != new.get(k) for f in (old.get(k), new.get(k)) if f]
    print(len({f['k'] for f in hit}), 'of', len(new), 'fronts changed')
    if len(sys.argv) < 3: return
    x0, y0, x1, y1 = map(float, sys.argv[2].split(',')); T = float(sys.argv[3]) if len(sys.argv) > 3 else 200; n = {}
    for f in hit:
        for x, y in {tuple(f['a']), tuple(f['e']), ((f['a'][0] + f['e'][0]) / 2, (f['a'][1] + f['e'][1]) / 2)}:
            if x0 <= x < x1 and y0 <= y < y1: n.setdefault(f't{int((x - x0) // T)}_{int((y - y0) // T)}', set()).add(f['k'])
    print(len(n), 'squares:'); print(','.join(sorted(n, key=lambda t: -len(n[t]))))
main()
