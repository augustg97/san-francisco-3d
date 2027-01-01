"""The readable building files: one per building under buildings/<street>/, and their exact way to and from the packed data the page loads.
   python3 tools/cityfile.py open     packed data -> building files (only for the project's own pipeline)
   python3 tools/cityfile.py close    building files -> site/data/fronts.json and site/data/r/*.json
   python3 tools/cityfile.py test     checks that close(open(data)) gives back the same data"""
import json,gzip,base64,os,re,sys,glob
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'; FR='site/data/fronts.json'; BD='buildings/'
MATERIALS=['brick','stucco','stone','concrete','plaster_photo','granite','tile','solid_brick','wood_siding','paint','metal','roll_shutter','fabric','leaf']
# ---- small maps: (long name, short name). A short name that is not listed travels in "more" under its own name.
WIN=[('frame','st'),('kind','k'),('recess','r'),('surround','cw'),('surround_color','t'),('lintel','lt')]
BAY=[('bottom','z0'),('top','z1'),('depth','d'),('slant','ch'),('windows_across','n'),('floors','F'),('reaches_roof','rt'),('cap','cap'),('wall','bm'),('panel_color','pf'),('trim_color','t')]
SHOP=[('base','b'),('frame_color','f'),('door','d'),('second_door','d2'),('transom_height','tr'),('goods','w'),('blinds','bl'),('blinds_color','blc'),('posters','p'),('pane_width','pw'),('panes','v')]
ENTRY=[('arched','ar'),('trim_material','tl'),('trim_width','cw'),('recess','r'),('steps','steps'),('door_color','c'),('door_frame_color','f'),('door_kind','k'),('trim_color','t')]
DOOR=[('kind','k'),('recess','r'),('frame_color','f'),('color','c')]
ROLL=[('color','c'),('kind','k')]
GK={'s':('shop',SHOP),'n':('entry',ENTRY),'d':('door',DOOR),'r':('garage',ROLL)}
BOX=['left','right','bottom','top']
# features: type -> (short type, the names of its fields in order)
XK={'cornice':('crown',['left','right','at','style','size','color','end_left','end_right','color_2']),
    'molding':('run',['at','left','right','profile','color']),
    'awning':('aw',BOX+['depth','color','text','options']),
    'awning_traced':('cl',BOX+['depth','color','art','hanging_edge','options']),
    'sign':('sign',BOX+['stands_out','color','lines','mount','thickness']),
    'sign_traced':('sg',['mount']+BOX+['color','art','stands_out','thickness']),
    'letters':('let',BOX+['stands_out','text','color','font','options']),
    'blade_sign':('blade',['at','bottom','top','width','color','lines','thickness','from_wall']),
    'fire_escape':('fe',['left','right','floors','color','ladder_down','ladder_length']),
    'box':('box',BOX+['from_wall','to_wall','color','material']),
    'shape':('poly',['points','stands_out','color','material']),
    'disc':('disc',['at','height','radius','stands_out','color','material']),
    'arch':('arc',['at','springs_at','radius','width','stands_out','color','material']),
    'gate':('gate',BOX+['stands_out','color']),
    'patch':('pat',BOX+['color','material']),
    'grooves':('lines',BOX+['spacing','kind']),
    'column':('col',['at','bottom','top','thickness','color']),
    'pilaster':('pil',BOX+['color']),
    'corner_blocks':('quo',['at','direction','bottom','top','color']),
    'panel':('pan',BOX+['color']),
    'gable':('gab',BOX+['kind','color']),
    'pent_roof':('pent',BOX+['depth','kind','color']),
    'balcony':('bal',['left','right','floor','depth','kind','color']),
    'canopy':('can',['left','right','height','thickness','depth','color']),
    'ornament':('orn',['at','height','size','kind','color']),
    'wall_lamp':('lamp',['at','height','color']),
    'air_conditioner':('ac',['at','height']),
    'pipe':('pipe',['at','bottom','top','color']),
    'flag':('flag',['at','height','stripe_1','stripe_2','stripe_3']),
    'mural':('mural',BOX+['color_1','color_2','color_3','color_4']),
    'street_goods':('out',['kind','at','width','extra'])}
XS={v[0]:(k,v[1]) for k,v in XK.items()}
isn=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool)
def names(o,M):
    r={}; s={b:a for a,b in M}; more={}
    for k,v in o.items():
        if k in s: r[s[k]]=v
        else: more[k]=v
    if more: r['more']=more
    return r
def shorts(o,M,skip=()):
    l=dict(M); r={}
    for k,v in o.items():
        if k in skip: continue
        if k=='more': r.update(v)
        elif k in l: r[l[k]]=v
        else: raise ValueError(f'unknown name "{k}" (known: {", ".join(l)})')
    return r
def mat(m): return {'material':MATERIALS[m[0]],'color':m[1]}
def unmat(m):
    if m.get('material') not in MATERIALS: raise ValueError(f'unknown material "{m.get("material")}" (known: {", ".join(MATERIALS)})')
    return [MATERIALS.index(m['material']),m['color']]
def open_front(f,art):
    f=dict(f); r={'front':f.pop('k'),'from':f.pop('a'),'to':f.pop('e'),'set_back':f.pop('d'),'sidewalk_level':f.pop('z0'),'height':f.pop('top'),'wall':mat(f.pop('m')),'trim_color':f.pop('t'),'window_frame_color':f.pop('sc')}; f.pop('b')
    if 'gz' in f: r['ground_floor']={'up_to':f.pop('gz'),**mat(f.pop('gm'))}
    if 'pt' in f: r['paint']=[{**dict(zip(BOX+['color'],p)),**({'material':MATERIALS[p[5]]} if len(p)>5 else {})} for p in f.pop('pt')]
    r['window_style']=names(f.pop('w'),WIN)
    W=f.pop('W'); r['windows']=[{**{k:round(v/100,2) for k,v in zip(BOX,w)},'across':w[4] if len(w)>4 else 1,**({'arched':w[5]} if len(w)>5 and w[5] else {})} for w in W]
    r['bays']=[{'left':c[0],'right':c[1],**({'kind':'windows'} if c[2]=='w' else {}),**names(c[3],BAY)} for c in f.pop('co')]
    r['street_level']=[{'type':GK[g[0]][0],**dict(zip(BOX,g[1:5])),**names(g[5],GK[g[0]][1])} for g in f.pop('g')]
    X=[]
    for x in f.pop('x'):
        t,F=XS[x[0]]; q={'type':t,**dict(zip(F,x[1:]))}
        if len(x)-1>len(F): raise ValueError(x)
        if q.get('art'): art.append(q['art']); q['art']=f'traced:{len(art)-1}'
        X.append(q)
    r['features']=X
    if 'tr' in f: r['wall_ends']=dict(zip(['left','right','joins_left','joins_right'],f.pop('tr')))
    if f.pop('est',0): r['guessed']=True
    if f: r['more']=f
    return r
def rows(o,F,what):
    r=[]; gap=None
    for k in F:
        if k in o:
            if gap: raise ValueError(f'{what}: "{k}" is given, so "{gap}" before it is needed too')
            r.append(o[k])
        elif gap is None: gap=k
    bad=[k for k in o if k not in F and k!='type']
    if bad: raise ValueError(f'{what}: unknown name "{bad[0]}" (known: {", ".join(F)})')
    return r
def close_front(r,b,art):
    r=dict(r); r.pop('note',0); f={'k':r.pop('front'),'b':b,'a':r.pop('from'),'e':r.pop('to'),'d':r.pop('set_back'),'z0':r.pop('sidewalk_level'),'top':r.pop('height'),'m':unmat(r.pop('wall')),'t':r.pop('trim_color'),'sc':r.pop('window_frame_color')}
    if 'ground_floor' in r: g=r.pop('ground_floor'); f['gz']=g['up_to']; f['gm']=unmat(g)
    if 'paint' in r: f['pt']=[[*(p[k] for k in BOX+['color']),*([MATERIALS.index(p['material'])] if 'material' in p else [])] for p in r.pop('paint')]
    f['w']=shorts(r.pop('window_style'),WIN); f['W']=[[*(round(w[k]*100) for k in BOX),w.get('across',1),w.get('arched',0)] for w in r.pop('windows')]
    f['co']=[[c['left'],c['right'],'w' if c.get('kind')=='windows' else 'b',shorts(c,BAY,('left','right','kind'))] for c in r.pop('bays')]
    G={v[0]:(k,v[1]) for k,v in GK.items()}; f['g']=[]
    for g in r.pop('street_level'):
        if g.get('type') not in G: raise ValueError(f'unknown street_level type "{g.get("type")}" (known: {", ".join(G)})')
        k,M=G[g['type']]; f['g'].append([k,*[g[q] for q in BOX],shorts({a:v for a,v in g.items() if a not in BOX and a!='type'},M)])
    f['x']=[]
    for q in r.pop('features'):
        if q.get('type') not in XK: raise ValueError(f'unknown feature type "{q.get("type")}" (known: {", ".join(XK)})')
        s,F=XK[q['type']]; q=dict(q)
        if isinstance(q.get('art'),str):
            n=int(q['art'].split(':')[1])
            if not 0<=n<len(art): raise ValueError(f'{q["art"]} is not in the art file')
            q['art']=art[n]
        f['x'].append([s,*rows(q,F,q['type'])])
    if 'wall_ends' in r: t=r.pop('wall_ends'); f['tr']=[t[k] for k in('left','right','joins_left','joins_right')]
    if r.pop('guessed',0): f['est']=1
    f.update(r.pop('more',{}))
    if r: raise ValueError(f'unknown name "{next(iter(r))}" in the front')
    return f
# ---- facts, kept per parcel. The rest of the city's records travels under "city_records", which a script fills.
FACT=[('summary','sm'),('history','hs'),('timeline','tl'),('before_this_building','pr'),('news','nk'),('today','t'),('once_here','ex'),('films','fx'),('sources','so'),('house_name','hn')]
def open_facts(r):
    s={b:a for a,b in FACT}; o={a:r[b] for a,b in FACT if b in r}; c={k:v for k,v in r.items() if k not in s}
    if 't' in r: o['today']={'on_the_street':r['t'][0],'inside':r['t'][1]}
    for a in('timeline','before_this_building','news'):
        if a in o: o[a]=[dict(zip(('when','what','source'),x)) for x in o[a]]
    if 'sources' in o: o['sources']=[dict(zip(('name','link'),x)) for x in o['sources']]
    if 'once_here' in o: o['once_here']=[dict(zip(('from','to','name'),x)) for x in o['once_here']]
    if c: o['city_records']=c
    return o
def close_facts(o):
    o=dict(o); r=dict(o.pop('city_records',{}))
    for a,b in FACT:
        if a not in o: continue
        v=o.pop(a)
        if a=='today': v=[v['on_the_street'],v['inside']]
        elif a in('timeline','before_this_building','news'): v=[[x['when'],x['what'],x['source']] for x in v]
        elif a=='sources': v=[[x['name'],x['link']] for x in v]
        elif a=='once_here': v=[[x['from'],x['to'],x['name']] for x in v]
        r[b]=v
    if o: raise ValueError(f'unknown name "{next(iter(o))}" in facts (known: {", ".join(a for a,_ in FACT)})')
    return r
# ---- reading and writing
def nice(o,ind=0,W=150):
    """JSON a person can read: short things on one line, long ones opened up."""
    s=json.dumps(o,ensure_ascii=False)
    if len(s)+ind<=W or not isinstance(o,(dict,list)): return s
    if isinstance(o,list) and all(isn(v) for v in o): return s
    p=' '*(ind+1)
    if isinstance(o,dict): return '{\n'+',\n'.join(p+json.dumps(k,ensure_ascii=False)+': '+nice(v,ind+1,W) for k,v in o.items())+'\n'+' '*ind+'}'
    return '[\n'+',\n'.join(p+nice(v,ind+1,W) for v in o)+'\n'+' '*ind+']'
def even(f):
    """numbers cut to a millimeter and windows given in full, so that both forms can be compared"""
    rd=lambda v:round(v,3) if isinstance(v,float) else [rd(x) for x in v] if isinstance(v,list) else {k:rd(x) for k,x in v.items()} if isinstance(v,dict) else v
    f=rd(f); f['W']=[[*w,*[1,0][len(w)-4:]] if len(w)<6 else w for w in f['W']]; return f
def packed(P=None): j=json.load(open(P or ROOT+FR)); return json.loads(gzip.decompress(base64.b64decode(j['z']))) if 'z' in j else j
def pack(F,P): 
    Z=json.dumps(F,separators=(',',':'),ensure_ascii=False).encode(); json.dump({'z':base64.b64encode(gzip.compress(Z,9,mtime=0)).decode()},open(P,'w'))
    if os.path.abspath(P)==ROOT+FR: from fr_split import split; split(F)
key=lambda f:(f['b'],int(re.match(r'\d+',f['k'])[0]),f['k'])
def records(D=None): return {os.path.basename(p)[:-5]:json.load(open(p)) for p in sorted(glob.glob((D or ROOT+'site/data/r')+'/*.json'))}
def slug(s): return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
def place(b):
    a=b[11] or ''; m=re.match(r'\s*(\d+[A-Za-z]?(?:\s*[-–]\s*\d+)?)\s+(.*)',a)
    return (slug(m[2]),slug(m[1])+f'-{b[0]}') if m else ('no-address',str(b[0]))
def open_all(F,RR,B):
    by={}; out={}; art={}; seen={}; at={p:(c,r) for c,q in RR.items() for p,r in q.items()}
    for f in F: by.setdefault(f['b'],[]).append(f)
    for b in B:
        i,p=b[0],b[12]
        if i not in by and p not in at: continue
        d,n=place(b); P=f'{d}/{n}'; o={'building':i,'address':b[11],'parcel':p}
        if b[1]: o['name']=b[1]
        if b[4]: o['built']=b[4]
        if b[5]: o['use']=b[5]
        if p in at:
            if p in seen: o['facts_in']=seen[p]
            else: seen[p]=P; o['facts']=open_facts(at[p][1])
        A=[]; o['fronts']=[open_front(f,A) for f in by.get(i,[])]; out[P]=o
        if A: art[P]=A
    left=[p for p in at if p not in seen]
    return out,art,left
def close_all(out,art,cells):
    F=[]; RR={c:{} for q in cells.values() for c in q}
    for P,o in out.items():
        try:
            for r in o['fronts']: F.append(close_front(r,o['building'],art.get(P,[])))
            if 'facts' in o:
                for c in cells[o['parcel']]: RR[c][o['parcel']]=close_facts(o['facts'])
        except (ValueError,KeyError,TypeError,IndexError) as e: raise SystemExit(f'buildings/{P}.json: {"missing " if isinstance(e,KeyError) else ""}{e}')
    return sorted(F,key=key),RR
def read(): 
    G=lambda D:{os.path.relpath(p,ROOT+D)[:-5]:json.load(open(p)) for p in glob.glob(ROOT+D+'*/*.json')}
    return G(BD),G('art/')
def cells(RR):
    r={}
    for c,q in RR.items():
        for p in q: r.setdefault(p,[]).append(c)
    return r
if __name__=='__main__':
    c=sys.argv[1] if len(sys.argv)>1 else ''; B=json.load(open(ROOT+'site/data/buildings.json'))
    if c in('open','test'):
        F=[even(f) for f in sorted(packed(),key=key)]; RR=records(); out,art,left=open_all(F,RR,B)
        if c=='test':
            out=json.loads(json.dumps(out)); G,R2=close_all(out,art,cells(RR)); bad=[f['k'] for f,g in zip(F,G) if f!=g]
            for k,q in RR.items():
                for p,r in q.items():
                    if p not in left and R2[k].get(p)!=r: bad.append(p)
            print(len(out),'buildings',len(F),'fronts',len(bad),'differ',bad[:5],len(left),'parcels without a building'); 
            if bad:
                i=next((i for i,(f,g) in enumerate(zip(F,G)) if f!=g),None)
                if i is not None: print({k:(F[i].get(k),G[i].get(k)) for k in {*F[i],*G[i]} if F[i].get(k)!=G[i].get(k)})
            sys.exit(bool(bad))
        for D,O in((BD,out),('art/',art)):
            have={os.path.relpath(p,ROOT+D)[:-5] for p in glob.glob(ROOT+D+'*/*.json')}
            for P,o in O.items():
                os.makedirs(os.path.dirname(ROOT+D+P),exist_ok=True); s=nice(o)+'\n' if D==BD else '[\n'+',\n'.join(json.dumps(a,separators=(',',':'),ensure_ascii=False) for a in o)+'\n]\n'; q=ROOT+D+P+'.json'
                if not os.path.exists(q) or open(q).read()!=s: open(q,'w').write(s)
            for P in have-set(O): os.remove(ROOT+D+P+'.json')
        print(len(out),'building files,',len(art),'art files')
    elif c=='close':
        out,art=read(); old=records(); C=cells(old); F,RR=close_all(out,art,C); pack(F,ROOT+FR); n=0
        for k,q in RR.items():
            m={p:q.get(p,r) for p,r in old[k].items()}
            if m!=old[k]: json.dump(m,open(ROOT+f'site/data/r/{k}.json','w'),separators=(',',':'),ensure_ascii=False); n+=1
        print(len(F),'fronts packed,',n,'record files changed')
    else: print(__doc__)
