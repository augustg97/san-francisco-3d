# parcels of the area in page meters, moved onto the building fronts -> raw/yd/lots.pkl [(mapblklot, wkb)]
import sys,json,pickle; sys.path.insert(0,'/home/user/sf/tools'); import numpy as np,shapely; from geo import *; from lotwarp import warp
from shapely.geometry import shape
S={}
for p in json.load(open('/home/user/sf/raw/parcels.json')):
    if p.get('shape') and p['mapblklot'] not in S: S[p['mapblklot']]=p['shape']
K=[];G=[]
for k,g in S.items():
    g=shapely.transform(shape(g),lambda c:xy(c)); x0,y0,x1,y1=g.bounds
    if x1>-1420 and x0<1720 and y1>-1070 and y0<1200 and g.area<60000: K.append(k); G.append(g)
W=[warp(shapely.segmentize(g,20)) for g in G]; pickle.dump([(k,shapely.to_wkb(g.buffer(0))) for k,g in zip(K,W)],open('/home/user/sf/raw/yd/lots.pkl','wb')); print(len(K),'lots')
