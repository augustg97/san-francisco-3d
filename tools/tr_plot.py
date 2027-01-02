import pickle,sys,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import shapely; from shapely.geometry import box
T='/home/user/sf/raw/traffic/'; g=pickle.load(open(T+(sys.argv[7] if len(sys.argv)>7 else 'graph.pkl'),'rb')); x0,y0,x1,y1=map(float,sys.argv[1:5]); W=float(sys.argv[6]) if len(sys.argv)>6 else 16
RD=shapely.from_wkb(pickle.load(open('/home/user/sf/raw/street.pkl','rb'))[0]).intersection(box(x0-5,y0-5,x1+5,y1+5))
f,a=plt.subplots(figsize=(W,W*(y1-y0)/(x1-x0))); 
for q in getattr(RD,'geoms',[RD]):
    a.fill(*q.exterior.xy,color='#ddd',zorder=0)
    for h in q.interiors: a.fill(*h.xy,color='w',zorder=0)
big=x1-x0>500; C={'S':'#1a7','L':'#c3c','R':'#07c'}
def dr(p,c,w,z=2):
    a.plot(p[:,0],p[:,1],color=c,lw=w,zorder=z)
    if not big and len(p)>1: m=len(p)//2; a.annotate('',p[m,:2],p[m-1,:2],arrowprops=dict(arrowstyle='->',color=c,lw=1))
for l in g['LN']: dr(l['pts'],{'car':'#333','bus':'#d22'}[l['kind']],1.2)
for l in g['LOST']: dr(l['pts'],'#f80',2)
for t in g['TU']: dr(t['pts'],C[t['m']],.8,3)
for s in g['SIGS']: a.plot(s['x'],s['y'],'o',color='red',ms=4,zorder=5)
for l in g['LN']:
    if l['stop'] and l['stop']['type']=='stop': a.plot(*l['pts'][-1,:2],'s',color='#b00',ms=4,zorder=5)
for w in g.get('WK',[]): a.plot(w['pts'][:,0],w['pts'][:,1],color='#888' if w['kind']=='walk' else '#e70',lw=1,zorder=1)
if not big:
    for l in g['LN']:
        p=l['pts'][len(l['pts'])//2]
        if x0<p[0]<x1 and y0<p[1]<y1: a.text(p[0],p[1],l['name'].split()[0][:6],fontsize=6)
a.set_xlim(x0,x1); a.set_ylim(y0,y1); a.set_aspect('equal'); plt.tight_layout(); plt.savefig(sys.argv[5],dpi=90)
