# the modelled fronts get what their photos say: paint fields (fr_paint), signs, awnings and lettering (fr_sign) -> site/data/fronts.json ; starts from raw/fronts_base.json (fr_pack + fr_atlas)
import sys,json,os,math,gzip,base64,re,numpy as np
R='/home/user/sf/raw/'; P='/home/user/sf/site/data/fronts.json'
lin=lambda c:np.where(c/255.<.04045,c/255./12.92,((c/255.+.055)/1.055)**2.4); srgb=lambda l:(np.where(l<.0031308,l*12.92,1.055*np.maximum(l,1e-6)**(1/2.4)-.055)*255).clip(0,255)
hx=lambda c:np.array([int(c[k:k+2],16) for k in(1,3,5)],float); th=lambda v:'#%02x%02x%02x'%tuple(int(round(x)) for x in v)
def load(p): j=json.load(open(p)); return json.loads(gzip.decompress(base64.b64decode(j['z'])))
GA=json.load(open(R+'ga.json')) if os.path.exists(R+'ga.json') else {}
def gain(k,c):
    g=GA.get(k); 
    if not g: return c
    l=lin(hx(c))*np.array(g[2::-1][:3]); m=l.max(); l=l*(.86/m) if m>.86 else l; return th(srgb(l))
HAND={'2136','2136L','2136R','2487'}
def lab3(c):
    r,g,b=lin(hx(c)); X=(.4124*r+.3576*g+.1805*b)/.9505; Y=.2126*r+.7152*g+.0722*b; Z=(.0193*r+.1192*g+.9505*b)/1.089; f=lambda t:t**(1/3) if t>.008856 else 7.787*t+16/116; return np.array([116*f(Y)-16,500*(f(X)-f(Y)),200*(f(Y)-f(Z))])
def clean(P,L,top,gz):
    # shade, reflections and slivers are no paint: a small or narrow field, or one that is only darker or bluer than the wall upstairs, takes the colour of what surrounds it
    B=[(max(q[0],0),min(q[1],L),max(q[2],0),min(q[3],top)) for q in P]; ar=[max(0,b[1]-b[0])*max(0,b[3]-b[2]) for b in B]; up=[i for i,b in enumerate(B) if b[2]>=gz-.6 or (b[2]+b[3])/2>gz+.4]
    K=[lab3(q[4]) for q in P]
    if up:
        G=[]
        for i in up:
            g=next((g for g in G if np.abs((K[g[0]]-K[i])*[.6,1.2,1.2]).max()<9),None)
            if g: g.append(i)
            else: G.append([i])
        sc=[sum(ar[i] for i in g)*(1 if np.median([K[i][0] for i in g])>30 else .5) for g in G]; g=G[int(np.argmax(sc))]; m=max(g,key=lambda i:ar[i]); D=K[m]; tot=sum(ar[i] for i in up)
        for i in up:
            if i==m: continue
            d=K[i]-D; ch=np.hypot(*K[i][1:])-np.hypot(*D[1:]); w,h=B[i][1]-B[i][0],B[i][3]-B[i][2]
            if d[0]<-7 and ch<9 or d[2]<-9 and K[i][2]<-6 or w<.65 or h<.3 or ar[i]<1.2 or np.abs(d*[.6,1.2,1.2]).max()<9: P[i][4]=P[m][4]; K[i]=D
    for i,b in enumerate(B):
        if i in up: continue
        w,h=b[1]-b[0],b[3]-b[2]
        if 0<ar[i]<.9 or w<.45 or h<.25:
            n=[j for j in range(len(P)) if j!=i and j not in up and min(b[1],B[j][1])-max(b[0],B[j][0])>-.02 and min(b[3],B[j][3])-max(b[2],B[j][2])>-.02 and ar[j]>ar[i]]
            if n: j=max(n,key=lambda j:ar[j]); P[i][4]=P[j][4]
def strips(P,L,g):
    # the ground floor in upright strips: shade towards the pavement is no paint, so a strip changes colour with height only where the hue changes or the step is large
    C=sorted({round(min(max(v,0),L),2) for q in P if q[2]<g for v in q[:2]}|{0,round(L,2)}); at=lambda u,z:next((q[4] for q in P if q[0]<=u<q[1] and q[2]<=z<q[3]),None); S=[]
    for a,b in zip(C,C[1:]):
        if b-a<.05: continue
        u=(a+b)/2; Z=sorted({min(max(v,.95),g) for q in P if q[0]<=u<q[1] for v in q[2:4]}|{.95,g}); R_=[]
        for y,z in zip(Z,Z[1:]):
            c=at(u,(y+z)/2)
            if c is None or z-y<.04: continue
            R_.append([y,z,c,lab3(c),z-y])
        ch=1
        while ch and len(R_)>1:
            ch=0
            for i in range(len(R_)-1):
                p,q=R_[i],R_[i+1]; d=np.abs(p[3]-q[3])
                if max(d[1:])<11 and d[0]<26 or min(p[4],q[4])<.45: m=max((p,q),key=lambda t:t[4]*(1+max(0,t[3][0])/40)); R_[i:i+2]=[[p[0],q[1],m[2],m[3],p[4]+q[4]]]; ch=1; break
        if R_: S.append([a,b,R_])
    one=lambda s,t:len(s)==len(t) and all(max(np.abs(x[3]-y[3])[1:])<10 and abs(x[3][0]-y[3][0])<17 for x,y in zip(s,t)); ch=1
    while ch and len(S)>1:
        ch=0
        for i in range(len(S)-1):
            p,q=S[i],S[i+1]
            if one(p[2],q[2]) or min(p[1]-p[0],q[1]-q[0])<.4: m=max((p,q),key=lambda t:t[1]-t[0]); S[i:i+2]=[[p[0],q[1],m[2]]]; ch=1; break
    o=[]
    for i,(a,b,R_) in enumerate(S):
        a=-9 if i==0 else a; b=999 if i==len(S)-1 else b
        for j,r in enumerate(R_): o.append([a,b,-9 if j==0 else round(r[0],2),g if j==len(R_)-1 else round(r[1],2),r[2]])
    return o+[[q[0],q[1],max(q[2],g),q[3],q[4]] for q in P if q[3]>g+.02]
def ends(o,L):   # a dark narrow strip at the wall's end is the shade or the shop next door
    for q in o:
        a,b=max(q[0],0),min(q[1],L)
        if b-a>1.6 or a>.05 and b<L-.05: continue
        z=(max(q[2],0)+min(q[3],30))/2; n=next((r for r in o if r is not q and r[2]<=z<r[3] and (abs(max(r[0],0)-b)<.03 if a<=.05 else abs(min(r[1],L)-a)<.03)),None)
        if n is None: continue
        c,d=lab3(q[4]),lab3(n[4])
        if c[0]<24 and d[0]-c[0]>14 or b-a<.7 and np.abs((c-d)*[.6,1,1]).max()>14: q[4]=n[4]; cnt('end strip')
FIX=json.load(open('/home/user/sf/tools/fr_fix.json')) if os.path.exists('/home/user/sf/tools/fr_fix.json') else {}
def paint(f):
    if 'pt' in FIX.get(f['k'],{}): f['pt']=FIX[f['k']]['pt']; return len(f['pt'])
    p=R+f"paint/{f['k']}.json"
    if sum(x[0] in('box','poly','arc','disc') for x in f['x'])>25: return 0   # built by hand with brick ornament of its own colour
    if f['k'] in HAND or f.get('est') or not os.path.exists(p): return 0
    Q=json.load(open(p))['p']; at=lambda u,z:next((q for q in Q if q[0]<=u<q[1] and q[2]<=z<q[3]),None); L=math.dist(f['a'],f['e']); o=[]
    for q in Q:
        c=q[4]
        if q[3]<.95:   # the foot of the wall in a photo is mostly pavement, cars and their shade
            u=(max(q[0],0)+min(q[1],L))/2; b=at(u,q[3]+.05)
            if b and b[3]>.95: c=b[4]
        o.append([q[0],q[1],q[2],q[3],gain(f['k'],c)])
    clean(o,L,f['top'],f.get('gz') or 4.6); o=strips(o,L,round(f.get('gz') or min(4.6,f['top']*.6),2)); ends(o,L); f['pt']=o; return len(o)
# what stands in the shop windows, from the names on the front and in the city's register of businesses
WK=[('laundry','laundr|laundromat|wash ?house|coin.?op'),('rack','cleaner|dry clean|tailor|alteration'),('bakery','bakery|bakeshop|donut|doughnut|pastr|patisserie|cake|mooncake|boulanger'),('jewel','jewel|gold|diamond|jade|watch|pearl co'),('herbs','herb|ginseng|trading|tea co|tea shop|dried|seafood|import'),('bar','\\bbar\\b|lounge|tavern|pub|saloon|cocktail|brew|taproom|wreck room|club|beer'),('dine','restaurant|grill|sushi|thai|ramen|pho|bistro|diner|dim sum|curry|bbq|trattoria|ristorante|osteria|pizz|noodle|cantina|taqueria|mexican|indian|cuisine|chinese|steak|burger|izakaya|kebab|kitchen|eatery|dumpling|hot ?pot|vietnam|korean'),('cafe','cafe|café|coffee|espresso|starbucks|peet|philz|boba|tea\\b|creperie|juice|smoothie|sandwich|salad|deli\\b|ice cream|gelato'),
 ('grocery','market|grocer|liquor|food|7-eleven|mart\\b|produce|wine|cvs|walgreen|pharmac|convenien|drug|spirits|smoke|cannabis|tobacco|vape'),('salon','salon|barber|hair|nail|beauty|wax|massage|lash|brow|\\bspa\\b|tattoo'),('gym','gym|fitness|yoga|martial|boxing|pilates|crunch|cycle ?bar|athletic|barre|dojo'),('gift','gift|souvenir|toy|bazaar|arts|craft|import|kite|antique|variety|novelt|party'),('clothes','boutique|cloth|apparel|fashion|shoe|vintage|dress|leather|wear|suit|bridal|lingerie|levi|\\bgap\\b|uniqlo|zara|h&m|nike|sport'),('books','book|comic|stationer|news|record|library|card'),('phone','phone|t-mobile|verizon|at&t|metro|wireless|computer|electron|camera|repair'),
 ('hardware','hardware|paint|auto|bike|bicycle|supply|electric|plumb|frame|\\block\\b|key'),('plants','flor|flower|plant|garden|nursery'),('gallery','galler|\\bart\\b|museum|design|furnitur|rug|interior|carpet|decor'),('bank','bank|credit union|chase|wells fargo|citi|hsbc|cathay|insurance|loan|financ|check cash|exchange|hotel|inn\\b|lobby|apartments|residence|tower|plaza'),('office','realty|real estate|office|clinic|dental|medical|school|center|studio|church|law|travel|tax|union|theat|agency|associat|society|foundation|service')]
def kind(t):
    for w,r in WK:
        if re.search(r,t.lower()): return w
def wares(f,ten,sg):
    S_=[g for g in f['g'] if g[0]=='s']; T_=[t for t in ten if kind(t)]
    for i,g in enumerate(S_):
        near=[' '.join(q[-1]) for q in(sg.get('aw',[])+[x[1:] for x in sg.get('sg',[])]) if q[1]>g[1]-.4 and q[0]<g[2]+.4]
        near+=[str(x[7]) if x[0]=='aw' else ' '.join(str(l[0]) for l in x[7]) for x in f['x'] if x[0] in('aw','sign') and x[7] and x[2]>g[1]-.4 and x[1]<g[2]+.4]
        w=kind(' '.join(near)) if near else None; h=(f['b']*7919+int(g[1]*31)+i*131)%1000/1000
        if not w and T_: st=[t for t in T_ if kind(t) not in('office','bank')]; w=kind(st[i%len(st)]) if st and len(st)<=len(S_)+1 else kind(T_[0]) if len(T_)<=2 else None
        if not w:
            for k,p in(('slats',.24),('curtain',.12),('film',.14),('empty',.14),('generic',.12),('office',.1),('bank',.05),('gallery',.05),('paper',.04)):
                h-=p; w=k
                if h<0: break
        g[5]['w']=w; WC[w]=WC.get(w,0)+1
        if w in('slats','curtain','paper','film'): g[5].pop('bl',0)
# signs and awnings traced from the photo take the place of the ones the first reading guessed
ov=lambda a,b:max(0,min(a[1],b[1])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[2],b[2]))/max(1e-6,min((a[1]-a[0])*(a[3]-a[2]),(b[1]-b[0])*(b[3]-b[2])))
SC={}
def cnt(k): SC[k]=SC.get(k,0)+1
TXF={'Heng King Long':'Heng Xing Long'}   # words the reader got wrong, seen by eye
def packed(k,A):   # outlines as steps from point to point, colours in the light of the other fronts
    o=[]
    for q in A:
        if q[0]=='t': o.append(['t',TXF.get(q[1],q[1]),*q[2:6],gain(k,q[6])]); continue
        L=[]
        for P in q[1]:
            a=b=0; r=[]
            for i in range(0,len(P),2): r+=[P[i]-a,P[i+1]-b]; a,b=P[i],P[i+1]
            L.append(r)
        o.append([gain(k,q[0]),L])
    return o
def full_name(t,nm):   # a private person's name, also when the reader ran its words together
    import fr_sign as S
    if S.person(t): return True
    n=S.norm(t)
    return n.isalpha() and len(n)>8 and not S.BIZ.search(t) and any(n[:i] in S.FN for i in range(4,min(9,len(n)-4))) and not any(S.sim(n,q)>.7 or n in S.norm(q) for q in nm)
def hang(A,h):     # how much of an awning's picture is its hanging edge: the cut goes where no lettering is
    H=h*250; R_=np.zeros(max(2,int(H)+1))
    for q in A:
        for a,b in ([(q[3]-q[4]/2,q[3]+q[4]/2)] if q[0]=='t' else [(min(P[1::2]),max(P[1::2])) for P in q[1]]): R_[int(max(0,a)):int(max(0,b))+1]+=1
    c=[(R_[max(0,y-1):y+2].max(),abs(y-62)/H,y) for y in range(12,max(13,int(min(.62*H,150))))]; r,_,y=min(c); return round((y/250 if r==0 else .03),3)
# words that shops here do use: the register of businesses, and what stands on many signs
VO=set()
def vocab():
    if VO: return VO
    from collections import Counter; c=Counter(w for b in BS for t in tenants(b) for w in re.findall(r"[a-z]{3,}",re.sub("['’]","",t.lower()))); VO.update(c)
    VO.update('open closed welcome parking hotel food foods spices market grocery groceries beer wine craft fresh produce organic salon nails hair waxing facial massage restaurant japanese chinese korean thai indian mexican italian vietnamese cuisine sushi sake bar grill pizza coffee tea espresso bakery cafe deli sandwiches burgers noodles lunch dinner breakfast delivery take out takeout catering service auto repair laundry laundromat cleaners alterations dry shoe shoes jewelry gifts souvenirs liquors spirits tobacco vape cigars rent sale lease entrance exit push pull hours daily monthly hourly available public garage valet tow away atm bank check cashing money transfer flowers florist art gallery framing pharmacy dental clinic yoga fitness training personal gym live music club lounge cocktails theatre theater apartments suites rooms inn hostel the and for now street post sutter bush pine california hyde jones leavenworth larkin polk taylor mason powell stockton grant kearny montgomery sansome battery front davis drumm market mission geary ofarrell ellis eddy turk clay sacramento washington jackson pacific broadway columbus commercial merchant sale since est san francisco city college academy university church school center house company express mini mart smoke shop store corner convenience stop'.split()); VO.update(open(R+'words.txt').read().split()); return VO
def trusted(t):
    if re.search(r'[\u4e00-\u9fff]',t): return True
    if re.fullmatch(r'\W*\d{2,5}(-\d{2,5})?\W*',t): return True
    V=vocab(); W=re.findall(r"[a-z]+",re.sub("['’]","",t.lower())); n=sum(map(len,W)); g=0
    for w in W:
        if w in V and len(w)>1 or w in('of','at','in','by','to','st','no','co','a'): g+=len(w); continue
        b=[0]*(len(w)+1)      # words that the reader ran together
        for i in range(1,len(w)+1): b[i]=max([b[i-1]]+[b[j]+i-j for j in range(max(0,i-14),i-2) if w[j:i] in V and i-j>3])
        g+=b[-1] if b[-1]>=.85*len(w) else 0
    return n>2 and (g>=.6*n or 'www' in t.lower())
BS=[]
def SIM(a,b): import fr_sign as S; return S.sim(a,b)
def signs(f,sg):
    if f['k'] in HAND: return
    sg=sg or {'aw':[],'sg':[]}
    k=f['k']; L=math.dist(f['a'],f['e']); nm=tenants(f['b']); fx=FIX.get(k,{})
    A=[a for a in sg['aw'] if a[2]>1.9 and .25<a[3]-a[2]<2.6 and a[1]-a[0]>.5 and not any(full_name(t,nm) for t in a[7])]; G=[g for g in sg['sg'] if g[3]>-.5 and g[2]-g[1]>.12 and not any(full_name(t,nm) for t in g[7]) and i_drop(fx,g) and (not g[7] and g[0]=='box' or any(trusted(t) for t in g[7]))]
    A=[a for a in A if not any(ov(a[:4],b)>.3 for b in fx.get('no',[]))]; A=[a for a in A if a[7] or a[1]-a[0]>1.]; [a.__setitem__(6,[q for q in a[6] if q[0]!='t' or trusted(q[1])]) for a in A if a[7] and not any(q[0]=='aw' and q[7] and SIM(q[7],' '.join(a[7]))>.6 for q in f['x'])]; A+=fx.get('aw',[]); G=[g for g in G if not any(ov(g[1:5],a[:4])>.4 for a in A)]+fx.get('sg',[]); X=[]
    BUS=re.compile(r'zero.?emis|emissions?.?veh|samtrans|golden gate transit|clean air veh|hybrid electric',re.I); bus=[q for q in f['x'] if q[0] in('aw','sign') and BUS.search(str(q[7]))]
    if bus:   # the side of a bus that stood before the shop
        f['x']=[q for q in f['x'] if q not in bus and not(q[0]=='aw' and not q[7] and any(q[0]==b[0] and np.abs(lab3(q[6])-lab3(b[6])).max()<22 for b in bus))]; A=[a for a in A if a[7] or not any(ov(a[:4],b[1:5])>.3 for b in bus)]; cnt('bus taken off')
    for q in f['x']:
        b=q[1:5]
        if q[0]=='aw':
            a=next((a for a in A if ov(b,a[:4])>.3),None)
            if a is not None:
                if not a[6] and len(a)<9 and q[7] and not full_name(q[7],nm): a+=[0]*(8-len(a))+[{'tx':q[7],**(q[8] if len(q)>8 else {})}]
                cnt('awning replaced'); continue
        if q[0]=='sign' and (any(ov(b,g[1:5])>.3 and (g[7] or not q[7]) for g in G) or any(ov(b,a[:4])>.5 for a in A)): cnt('sign replaced'); continue
        if q[0]=='sign' and q[7]:   # the same words traced a little to the side
            w=set(re.findall(r'[a-z]{3,}',' '.join(str(l[0]) for l in q[7]).lower())); c=((q[1]+q[2])/2,(q[3]+q[4])/2)
            if w and any(len(w&set(re.findall(r'[a-z]{3,}',' '.join(t).lower())))>=max(1,.5*len(w)) and abs((e[0]+e[1])/2-c[0])<max(3,(q[2]-q[1])*.8) and abs((e[2]+e[3])/2-c[1])<1.3 for e,t in[(g[1:5],g[7]) for g in G]+[(x[:4],x[7]) for x in A]): cnt('sign replaced'); continue
        if q[0]=='sign' and not q[7]: cnt('blank board dropped'); continue
        if q[0]=='sign' and any(full_name(str(l[0]),nm) for l in q[7]): cnt('name dropped'); continue
        X.append(q)
    left=[q[1:5] for q in X if q[0]=='sign']
    def apart(Z,b,d):   # two readings of one cloth are one; where two do meet, one hangs a little further out so that they do not flicker
        o=[]
        for z in sorted(Z,key=lambda z:(-bool(z[7]),-(b(z)[1]-b(z)[0])*(b(z)[3]-b(z)[2]))):
            if any(ov(b(z),b(q))>.55 for q in o): cnt('second reading dropped'); continue
            m=sum(ov(b(z),b(q))>.001 or min(b(z)[1],b(q)[1])-max(b(z)[0],b(q)[0])>.01 and min(b(z)[3],b(q)[3])-max(b(z)[2],b(q)[2])>.01 for q in o)
            if m: d(z,m)
            o.append(z)
        return o
    A=apart(A,lambda z:z[:4],lambda z,m:z.__setitem__(4,round(z[4]+.035*m,3))); G=apart(G,lambda z:z[1:5],lambda z,m:z.__setitem__(8,round(.1+.03*m,2)) if len(z)>8 else z.append(round(.1+.03*m,2)) if z[0]=='box' else None)
    for a in A: a[0]+=.008; a[1]-=.008; h=a[3]-a[2]; P=a[6]; X.append(['cl',*a[:5],gain(k,a[5]),packed(k,P),a[9] if len(a)>9 else hang(P,h) if P else round(min(.24,.3*h),2),*(a[8:9])]); cnt('awning')
    for g in G:
        if any(ov(g[1:5],b)>.3 for b in left): continue
        X.append(['sg',g[0],*[round(max(0,min(L,v)),2) if i<2 else v for i,v in enumerate(g[1:5])],gain(k,g[5]),packed(k,g[6]),*(g[8:9])]); cnt(g[0])
    f['x']=X
i_drop=lambda fx,g:not any(ov(g[1:5],b)>.3 for b in fx.get('no',[]))
WC={}
TEN={}
def tenants(b):
    if not TEN:
        import io,contextlib
        with contextlib.redirect_stdout(io.StringIO()): import fr_spec as FS
        TEN['f']=FS
    if b not in TEN: TEN[b]=TEN['f'].tenants(b)
    return TEN[b]
SG=lambda k:next((json.load(open(p)) for p in(R+f'sign2/{k}.json',R+f'sign/{k}.json') if os.path.exists(p)),{})   # the second look counts where there is one
def mend(f):
    """openings that lie over each other, stand past the wall's edge or above its top"""
    L=math.dist(f['a'],f['e']); g=[]
    for c in f.get('co',[]):   # a bay's own paint is written color first
        b=c[3].get('bm') if len(c)>3 else None
        if b and not isinstance(b[0],str): c[3]['bm']=b[::-1]
    for q in f['x']:   # moldings end with the wall
        if q[0]=='run' and q[3]>L+.9: q[3]=round(L+.3,3); cnt('mend: molding cut')
    for q in f['g']:
        q[1]=max(0,q[1]); q[2]=min(L,q[2])
        if q[3]>9 or q[2]-q[1]<.35: cnt('mend: opening dropped'); continue
        g.append(q)
    f['g']=g; hi=max([q[4] for q in g] or [0])
    if hi+.25>f['top']: f['top']=round(hi+.35,2); cnt('mend: wall raised')
    T=f['top']*100; W=[]; ov=lambda a,b:(min(a[1],b[1])-max(a[0],b[0]),min(a[3],b[3])-max(a[2],b[2])); ar=lambda w:(w[1]-w[0])*(w[3]-w[2])
    for w in sorted((list(w) for w in f['W']),key=lambda w:-ar(w)):
        w+=[1,0][len(w)-4:] if len(w)<6 else []; w[0]=max(5,w[0]); w[1]=min(round(L*100)-5,w[1]); w[3]=min(w[3],round(T)-12); ok=1
        for q in g:   # a shop or door below keeps its place
            x,y=ov(w,[q[1]*100,q[2]*100,q[3]*100,q[4]*100])
            if x>3 and y>3: w[2]=round(q[4]*100)+12 if w[3]-q[4]*100>60 else 1e6
        if w[1]-w[0]<30 or w[3]-w[2]<30: cnt('mend: window dropped'); continue
        for v in W:
            x,y=ov(w,v)
            if x<=3 or y<=3: continue
            if x*y>.55*ar(w): ok=0; break
            same=abs(w[2]-v[2])<45 and abs(w[3]-v[3])<45
            if same and min(w[1]-w[0],v[1]-v[0])>300: # two strips of glass read as one
                n=(w[4]+v[4])*(max(w[1],v[1])-min(w[0],v[0]))/(w[1]-w[0]+v[1]-v[0]); v[0],v[1]=min(w[0],v[0]),max(w[1],v[1]); v[4]=max(1,round(n)); ok=0; break
            if x/(w[1]-w[0])<y/(w[3]-w[2]): # stands beside it
                if w[0]<v[0]: w[1]=v[0]-10
                else: w[0]=v[1]+10
            elif w[2]<v[2]: w[3]=v[2]-10
            else: w[2]=v[3]+10
            if w[1]-w[0]<35 or w[3]-w[2]<40: ok=0; break
        if ok: W.append(w)
        else: cnt('mend: window dropped')
    for i in range(len(W)-1,-1,-1):   # a merged strip may now reach another one
        if any(min(ov(W[i],v))>3 for v in W[:i]): W.pop(i); cnt('mend: window dropped')
    f['W']=sorted(W,key=lambda w:(w[2]//60,w[0])); C=[]
    for c in f['co']:
        c[0]=max(-.3,c[0]); c[1]=min(L+.3,c[1]); o=c[3]
        if 'z1' in o and c[2]=='b':
            o['z1']=min(o['z1'],round(f['top']-.02,3)); 
            if o['z1']-o['z0']<1.2: cnt('mend: bay dropped'); continue
            if 'F' in o: o['F']=[q for q in o['F'] if q[1]<o['z1']]
        C.append(c)
    f['co']=C; f['x']=[x for x in f['x'] if not(x[0]=='fe' and x[2]-x[1]<.8)]
    for x in f['x']:
        if x[0]=='fe': x[1]=max(-.5,x[1]); x[2]=min(L+.5,x[2])
        if x[0] in('crown',) : x[1]=max(-1.4,x[1]); x[2]=min(L+1.4,x[2])
SM={}
def record(b):
    """what the records say the wall is made of"""
    if not SM:
        import glob; r={}
        for q in glob.glob('/home/user/sf/site/data/r/*.json'):
            for a,o in json.load(open(q)).items(): r[a]=o.get('sm','').split('. ')[0]
        for x in json.load(open('/home/user/sf/site/data/buildings.json')): SM[x[0]]=(re.search(r'\b(brick|concrete|steel|wood|frame|stone)\b',r.get(x[12],'')) or [''])[0]
    return SM.get(b,'')
def walls(f):
    """bays in their own paint, and brick where the photos or the records show it"""
    k=f['k']; p=R+f'wall/{k}.json'; j=json.load(open(p)) if os.path.exists(p) else {}; gz=f.get('gz') or 4.6; P=f.get('pt',[]); D=lambda a,b:float(np.linalg.norm((lab3(a)-lab3(b))*[.7,1,1])); up=[q for q in P if (max(q[2],0)+min(q[3],f['top']))/2>gz and q[3]>gz+.5]; B=[c for c in f['co'] if c[2]=='b']
    bc=None
    if j.get('bay'):
        K=[b[1] for b in j['bay']]; K=[gain(k,c) for c in K]; w=gain(k,j['wall']); bc=min(K,key=lambda c:sum(D(c,q) for q in K)); de=float(np.median([D(c,w) for c in K]))
        if de>8.5:
            for q in up:
                if D(q[4],w)<24 or D(q[4],bc)<D(q[4],w): q[4]=w
            for c in B: c[3].setdefault('bm',[bc,9])
            f['m']=[f['m'][0],w]; cnt('bays in their own paint')
        else: bc=None
    T=j.get('br',[]); hi=[t for t in T if t[1]>gz-.1]; sh=lambda t:sum(q[2]>.6 for q in t)/len(t); rec=record(f['b']); br=len(hi)>=8 and sh(hi)>.22 or rec=='brick' and not(len(hi)>=20 and sh(hi)<.03)
    if br and f['m'][0] in(1,3,8,2):
        f['m']=[0,f['m'][1]]; cnt('wall is brick'); 
        for c in B: c[3].setdefault('bm',[bc or (up[0][4] if up else f['m'][1]),9])
    elif f['m'][0]==0 and len(hi)>=20 and sh(hi)<.03 and rec!='brick': f['m']=[1,f['m'][1]]; cnt('no brick after all')
    elif f['m'][0]==8 and rec in('brick','concrete','steel','stone'): f['m']=[1,f['m'][1]]; cnt('no wood siding by the records')
    for q in P:
        if q in up or len(q)>5: continue
        t=[t for t in T if q[0]<=t[0]<q[1] and q[2]<=t[1]<q[3]]
        if len(t)>=5 and sh(t)>.3: q.append(0); cnt('brick at street level')
def rnd(v): return round(v,3) if isinstance(v,float) else [rnd(x) for x in v] if isinstance(v,(list,tuple)) else {k:rnd(x) for k,x in v.items()} if isinstance(v,dict) else round(float(v),3) if hasattr(v,'dtype') else v
if __name__=='__main__':
    F=load(R+'fronts_base.json'); n=0; BS+=sorted({f['b'] for f in F})
    for f in F: f.pop('sk',0); n+=paint(f); sg=SG(f['k']); wares(f,tenants(f['b']),sg); signs(f,sg)
    for f in F:
        if f['k'] not in HAND and not f['k'].endswith('s'): mend(f); walls(f)
    import fr_hand
    for f in F:
        if f['k'] in fr_hand.BY: fr_hand.BY[f['k']](f)
    F=sorted(rnd(F),key=lambda f:(f['b'],int(re.match(r'\d+',f['k'])[0]),f['k'])); print(sorted(WC.items(),key=lambda t:-t[1])); print(SC)
    Z=json.dumps(F,separators=(',',':'),ensure_ascii=False).encode(); json.dump({'z':base64.b64encode(gzip.compress(Z,9)).decode()},open(P,'w')); print(len(F),'fronts',n,'fields',os.path.getsize(P)//1024,'KB')
