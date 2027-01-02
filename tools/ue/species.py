"""Which species each street tree is, from the city's Street Tree List (data.sf.gov tkzw-k3nq, public domain).
   python3 species.py make <raw/trees.json> <raw/fit.json>   writes street_trees.json beside this file: [x, y (page metres), model, trunk class, species]
   python3 species.py match <places.json> <out.json>         gives every placed tree (kinds b0_*) its nearest listed tree within 4 m:
                                                             {index in places: [model, species, trunk class]}; trees in yards stay out
Models: plane, fig, box, pohutukawa, ginkgo, cherry, magnolia, conifer, palm, other."""
import json, sys, os, collections, numpy as np
H = os.path.dirname(os.path.abspath(__file__))
G = [('plane', 'Platanus Acer Ulmus Liquidambar Tilia Zelkova Quercus Populus Robinia Gleditsia Jacaranda Celtis Fraxinus'), ('fig', 'Ficus Laurus Ligustrum Cinnamomum Rhamnus Myoporum Rhaphiolepis Ceratonia Pittosporum Afrocarpus Maytenus Schinus'),
     ('box', 'Lophostemon Tristaniopsis Corymbia Eucalyptus Arbutus Hymenosporum Agonis Acacia Geijera Olea Lagunaria'), ('pohutukawa', 'Metrosideros Callistemon Melaleuca Ceanothus'), ('ginkgo', 'Ginkgo'),
     ('cherry', 'Prunus Pyrus Malus Cercis Crataegus Lagerstroemia Amelanchier Eriobotrya'), ('magnolia', 'Magnolia'), ('conifer', 'Juniperus Pinus Cupressus Hesperocyparis Sequoia Podocarpus Thuja Cedrus Araucaria'), ('palm', 'Washingtonia Phoenix Trachycarpus Syagrus Cordyline Dracaena Brahea Yucca')]
M = {g: n for n, l in G for g in l.split()}
if sys.argv[1] == 'make':
    D = json.load(open(sys.argv[2])); F = np.array(json.load(open(sys.argv[3]))); o = []
    for t in D:
        s = (t.get('species') or '').split(' :: ')[0].strip()
        if not s or s.startswith(('Planting', 'Tree(s)', 'Potential', 'Stump', 'Paved', 'Private', '::')) or not t.get('latitude'): continue
        x, y = np.array([float(t['longitude']) + 122.407, float(t['latitude']) - 37.789, 1]) @ F; o.append([round(float(x), 1), round(float(y), 1), M.get(s.split()[0], 'other'), int(t.get('mapdbh') or 0), s])
    json.dump(o, open(H + '/street_trees.json', 'w'), separators=(',', ':'), ensure_ascii=False); print(len(o), collections.Counter(t[2] for t in o)); print(collections.Counter(t[4].split()[0] for t in o if t[2] == 'other').most_common(12))
else:
    from scipy.spatial import cKDTree
    T = json.load(open(H + '/street_trees.json')); J = json.load(open(sys.argv[2])); ox, oy = J['x'] if 'x' in J else J['origin'][0], J['y'] if 'y' in J else J['origin'][1]
    P = [(i, p) for i, p in enumerate(J['places']) if p[0].startswith('b0_')]; Q = np.array([[p[13] + ox, oy - p[15]] for _, p in P]); d, k = cKDTree(np.array([t[:2] for t in T])).query(Q); o = {}; used = {}
    for n in np.argsort(d): # the closest pair first; a listed tree is given away once
        if d[n] < 4 and k[n] not in used: used[k[n]] = 1; t = T[k[n]]; o[P[n][0]] = [t[2], t[4], t[3]]
    json.dump(o, open(sys.argv[3], 'w'), separators=(',', ':'), ensure_ascii=False); print(len(P), 'trees,', len(o), 'matched', collections.Counter(v[0] for v in o.values()))
