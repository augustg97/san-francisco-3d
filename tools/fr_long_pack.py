import json,os,shutil,math
R='/home/user/sf/raw/'; G=json.load(open(R+'groups.json')); B=json.load(open('/home/user/sf/site/data/buildings.json')); L=json.load(open(R+'long.json')); N={q['k']:q for q in json.load(open(R+'long_fronts.json'))}
D='/home/user/arch-ue/long/'; ids=[k for k in L if os.path.exists(R+f'cards3/out/f{k}.jpg')]
ids.sort(key=lambda k:(G[int(k)]['a'][0]//150,G[int(k)]['a'][1])); n=len(ids); print(n)
for p in range(3):
    J=ids[n*p//3:n*(p+1)//3]; o=D+f'p{p+1}/'; os.makedirs(o,exist_ok=True); M={}
    for k in J:
        b=B[N[k]['b']]; g=G[int(k)]; m=json.load(open(R+f'cards3/meta/{k}.json')); M[k]=dict(width=round(g['l'],1),height=round(m.get('top') or N[k]['top'],2),built=b[4] or None,use=b[5],photos=len(m['ph'])); shutil.copy(R+f'cards3/out/f{k}.jpg',o)
    json.dump(M,open(o+'fronts.json','w'),indent=0)
t=open('/home/user/sf-inputs/fronts3/BRIEF.md').read()
t+='''

## About this set

- Each sheet here is the far part of a long front: its first 30 m (to the left) were described before. So the left red line, and often the right one, cuts through the same building; there is no seam in the wall. Give `"edge":[null,null]` unless you really see the building end, and describe everything between the red lines as on any other front.
- Parts that go on past a red line (a shop window, a cornice, a window row) are given up to the line.
- Blank garage or hotel walls are common here; say so with empty lists and a `conf` for how well you saw it.
- Write answers to `ans/p<N>.jsonl`, one line per front, in the order of `fronts.json`. Check each with `python3 check.py ans/p<N>.jsonl p<N>/fronts.json`.
'''
open(D+'BRIEF.md','w').write(t)
open(D+'check.py','w').write('''import json,sys
M=json.load(open(sys.argv[2])); ok=set(); bad=0
def no(i,t):
    global bad; bad+=1; print(i,t)
for n,l in enumerate(open(sys.argv[1]),1):
    try: a=json.loads(l)
    except Exception as e: no(n,'not JSON: %s'%e); continue
    k=str(a.get('id')); f=M.get(k)
    if not f: no(k,'unknown id'); continue
    if k in ok: no(k,'twice')
    ok.add(k)
    if a.get('v') not in('ok','none'): no(k,'v')
    w,h=f['width'],f['height']; num=lambda *v: all(isinstance(x,(int,float)) for x in v)
    for q in a.get('W') or []:
        if len(q)<6 or not num(*q[:5]) or q[1]<=q[0] or q[3]<=q[2]: no(k,'window %s'%q)
        elif q[0]<-7 or q[1]>w+7 or q[3]>h+4: no(k,'window off the wall %s'%q)
    for q in a.get('S') or []:
        if q.get('type') not in('shop','entry','garage','door','gate','louver') or not num(q.get('l'),q.get('r'),q.get('b'),q.get('t')) or q['r']<=q['l'] or q['t']<=q['b']: no(k,'street part %s'%q)
    for q in a.get('F') or []:
        if not isinstance(q,list) or not q or not isinstance(q[0],str): no(k,'F %s'%q)
print(len(ok),'of',len(M),'fronts,',bad,'faults; missing:',' '.join(x for x in M if x not in ok)[:600])
''')
