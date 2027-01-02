import json,collections,numpy as np
R='/home/user/sf/'; M=np.array(json.load(open(R+'raw/fit.json'))); xy=lambda c:(np.c_[np.atleast_2d(c)[:,0]+122.407,np.atleast_2d(c)[:,1]-37.789,np.ones(len(np.atleast_2d(c)))]@M)[:,:2]
T=R+'raw/traffic/'; S=json.load(open(T+'signs.json')); print(len(S)); print(collections.Counter(s.get('status_code') for s in S))
inb=lambda p:-1016<p[0]<304 and -220<p[1]<700
n=0
for s in S:
    p=xy(s['shape']['coordinates'])[0]
    if inb(p) and s['sign_code'][:3] in('R3-','R13','R33') : 
        n+=1
        if n<40: print(p.round(0),s['legend'][:60],'|',s.get('loc_spec'),'|',s.get('corner_side_facing'),'|',s.get('arrow_dir'),'|',s.get('intersection'),'|',s.get('street_block'),s.get('from_st'),s.get('to_st'),s.get('cnn'),s.get('status_code'))
print(n)
m=json.load(open(R+'site/data/meta.json'))['streets']; A=[t for t in m if any(inb((t[3][i]/10,t[3][i+1]/10)) for i in range(0,len(t[3]),2))]; print(len(A)); print(collections.Counter((t[0]) for t in A).most_common(70)); print(A[5])
d=json.load(open(R+'site/data/street.json')); print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in d.items()}); print(d['sig'][0]); print(d['stop'][:3])
g=[s for s in d['sig'] if inb((s['x'],s['y']))]; print(len(g))
P=json.load(open(R+'raw/st_lanes.json')); print(P[0]['g'],collections.Counter(q['g'] for q in P))
s=[x for x in json.load(open(T+'signals.json')) if 'shape' in x and inb(xy(x['shape']['coordinates'])[0])]; print(len(s),collections.Counter(x.get('type') for x in s),collections.Counter(x.get('ped_signal') for x in s))
s=[x for x in json.load(open(T+'stops.json')) if 'shape' in x and inb(xy(x['shape']['coordinates'])[0])]; print(len(s),s[:2])
