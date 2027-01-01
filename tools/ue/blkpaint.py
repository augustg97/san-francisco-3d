# The paint of the middle block, which the page keeps in one traced picture (site/blk/p.png), as a thin skin over road, walk and lots.
# usage: blkpaint.py <in> <out>   -> paint.glb, one material slot E_BLKPAINT; uv0 reads blk_paint.png (r white paint, g yellow paint, b yellow studs)
import sys, os, numpy as np
I, O = sys.argv[1], sys.argv[2]

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pack.py')).read().split('\nS = {k: read(')[0]; exec(src)
B = (-1016, -824, 68, 260); G = Glb(); n = 0
for k in ('E_ROAD', 'E_WALK', 'E_LOT'):
    if k not in P['sizes']: continue
    p, nn, u, c, d, ix = read('m_' + k); x, y = p[:, 0] - 925, 130 - p[:, 2]; uv = np.stack([(x - B[0]) / (B[1] - B[0]), 1 - (y - B[2]) / (B[3] - B[2])], 1).astype('<f4')
    T = uv[ix]; keep = (T[:, :, 0].max(1) > 0) & (T[:, :, 0].min(1) < 1) & (T[:, :, 1].max(1) > 0) & (T[:, :, 1].min(1) < 1); r = part((p + np.array([0, .010, 0], '<f4'), nn, uv, c, d, ix), keep); G.mesh('blk_' + k[2:].lower(), [G.prim(*r, G.mat('E_BLKSTUD' if k == 'E_WALK' else 'E_BLKPAINT'))]); n += keep.sum()
G.save(f'{O}/' + (f'{sys.argv[3]}_' if len(sys.argv) > 3 else '') + 'paint.glb'); print(n, 'triangles')
