"""Checks building files. Run it before every pull request.
   python3 tools/check_city.py                  every building
   python3 tools/check_city.py --since origin/main   only what changed since that commit, and only problems that were not there before
   python3 tools/check_city.py buildings/bush-st/1011-352.json"""
import sys,os,json,re,math,subprocess
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import cityfile as C
R=C.ROOT; HEX=re.compile(r'#[0-9a-fA-F]{6}$'); TRADE=re.compile(r"\b(m\.?d|d\.?d\.?s|d\.?m\.?d|od|attorney|law offices? of|dr|drs|esq|cpa|optometrist|dentist|physician|acupuncturist|notary)\b",re.I)
NAMES=set(open(R+'tools/first_names.txt').read().split()) if os.path.exists(R+'tools/first_names.txt') else set()
WORK=re.compile(r"market|restaurant|cafe|coffee|bar|grill|hotel|shop|store|salon|spa|bank|center|studio|deli|bakery|kitchen|pizza|sushi|liquor|clean|laundr|jewel|gift|house|room|club|lounge|theat|garden|nails?\b|hair|beauty|burgers?|diner|noodle|cuisine|tailor|flower|frame|tours?|parking|garage|school|church|apartments?|building|plaza|co\b|inc|'s\b|’s\b|st\b|street|&",re.I)
def private(t,sign=1):
    """a sign or a tenant that is a private person's own name"""
    t=re.sub(r",\s*(dentist|doctors|law office|since \d+)\b","",t); w=re.findall(r"[a-z'’]+",t.lower())
    if TRADE.search(t): return bool(re.search(r"law offices? of|\b(m\.?d|d\.?d\.?s|d\.?m\.?d|dr|od)\b",t,re.I)) or any(x in NAMES for x in w)
    return bool(sign) and len(w)==2 and w[0] in NAMES and not WORK.search(t)
def colors(o,at):
    if isinstance(o,dict):
        for k,v in o.items():
            if 'color' in k and isinstance(v,str) and v and not HEX.match(v): yield f'{at}: {k} "{v}" is not a color like #a1b2c3'
            if k not in('text','lines','more'): yield from colors(v,at)
    elif isinstance(o,list):
        for v in o: yield from colors(v,at)
def rect(o): return all(k in o and C.isn(o[k]) for k in C.BOX)
def cover(a,b): 
    w=min(a['right'],b['right'])-max(a['left'],b['left']); h=min(a['top'],b['top'])-max(a['bottom'],b['bottom']); return w*h if w>.03 and h>.03 else 0
def front(f,art,b):
    n=f"front {f.get('front')}"; L=math.dist(f['from'],f['to']); H=f['height']; out=[]
    say=lambda s: out.append(f'{n}: {s}')
    if not 1<=L<=250: say(f'its wall is {L:.1f} m long')
    if not 2<=H<=340: say(f'height {H} m')
    out+=list(colors(f,n)); P=[]
    for k,room in(('windows',.05),('street_level',.05),('bays',.4),('features',1.5)):
        for i,o in enumerate(f.get(k,[])):
            w=f'{k}[{i}]'+(f" ({o['type']})" if 'type' in o else '')
            if 'left' in o and 'right' in o:
                if o['right']<=o['left']: say(f'{w}: right is not beyond left')
                if o['left']<-room-.01 or o['right']>L+room+.01: say(f'{w}: runs past the wall ({o["left"]} to {o["right"]} on a wall of {L:.2f} m)')
            if 'bottom' in o and 'top' in o:
                if o['top']<=o['bottom']: say(f'{w}: top is not above bottom')
                if o['top']>H+(6 if k=='features' else .1): say(f'{w}: stands above the wall ({o["top"]} m, the wall is {H} m high)')
            if k in('windows','street_level') and rect(o):
                for q,u in P:
                    s=cover(o,u); a=min((x['right']-x['left'])*(x['top']-x['bottom']) for x in(o,u))
                    if s>.15*a: say(f'{w} lies over {q}')
                P.append((w,o))
            t=o.get('type','')
            if t.startswith('awning'):
                if not .2<=o['depth']<=3: say(f'{w}: depth {o["depth"]} m')
                if o['bottom']-0<1.6: say(f'{w}: hangs {o["bottom"]} m above the sidewalk')
            if t=='sign' and not -.6<=o['stands_out']<=1.2: say(f'{w}: stands out {o["stands_out"]} m')
            if t=='blade_sign' and not .1<=o['width']<=3: say(f'{w}: {o["width"]} m wide')
            words=[o['text']] if isinstance(o.get('text'),str) else [str(l[0]) for l in o['lines']] if isinstance(o.get('lines'),list) else []
            for s in words:
                if private(s): say(f'{w}: "{s}" reads like a private person\'s name')
            if isinstance(o.get('art'),str) and not (re.match(r'traced:\d+$',o['art']) and int(o['art'][7:])<len(art)): say(f'{w}: {o["art"]} is not in art/')
    return out
def facts(F):
    out=[]; S=F.get('summary')
    if S is not None and not 15<=len(S)<=420: out.append(f'facts.summary has {len(S)} letters (15 to 420)')
    for k in('timeline','before_this_building','news'):
        for i,x in enumerate(F.get(k,[])):
            if not str(x.get('source') or '').strip(): out.append(f'facts.{k}[{i}] names no source')
            if not re.search(r'(1[78]|19|20)\d\d',str(x.get('when'))): out.append(f'facts.{k}[{i}] has no year in "when"')
            if not 8<=len(str(x.get('what')))<=600: out.append(f'facts.{k}[{i}] is too short or too long')
    if F.get('history') and not F.get('sources'): out.append('facts.history needs at least one entry in facts.sources')
    for x in F.get('sources',[]):
        if not str(x.get('link','')).startswith('https://'): out.append(f'facts.sources: "{x.get("name")}" has no https link')
        if re.search(r'google\.[a-z.]+/maps|streetview',x.get('link','')): out.append('facts.sources: Google Maps and Street View may not be used')
    for w,l in(F.get('today') or {}).items():
        for t in l:
            if private(t,0): out.append(f'facts.today.{w}: "{t}" reads like a private person\'s name')
    return out
def problems(P,o,art,B):
    out=[]
    try:
        b=B.get(o.get('building'))
        if not b: return [f'building {o.get("building")} is not in site/data/buildings.json']
        if (o.get('address'),o.get('parcel'))!=(b[11],b[12]): out.append('address and parcel come from the city and stay as they are')
        for r in o['fronts']: C.close_front(r,o['building'],art); out+=front(r,art,b)
        if 'facts' in o: C.close_facts(o['facts']); out+=facts(o['facts'])
    except KeyError as e: out.append(f'missing {e}')
    except (ValueError,TypeError,IndexError,AttributeError) as e: out.append(str(e))
    return out
def main(a):
    B={b[0]:b for b in json.load(open(R+'site/data/buildings.json'))}; git=lambda *q:subprocess.run(['git','-C',R,*q],capture_output=True,text=True)
    old=None
    if a[:1]==['--since']:
        old=git('merge-base',a[1],'HEAD').stdout.strip() or a[1]; L=[p for p in git('diff','--name-only',old,'--','buildings','art').stdout.split('\n') if p]+git('ls-files','-o','--exclude-standard','buildings','art').stdout.split()
        L=sorted({re.sub('^art/','buildings/',p) for p in L})
    elif a: L=[os.path.relpath(os.path.abspath(p),R) for p in a]
    else: L=sorted('buildings/'+os.path.relpath(os.path.join(d,f),R+'buildings') for d,_,F in os.walk(R+'buildings') for f in F if f.endswith('.json'))
    n=0
    for p in L:
        q='art/'+p[10:]
        if not os.path.exists(R+p): print(p+': the file is gone. Building files stay, also when a building has no fronts'); n+=1; continue
        try: o=json.load(open(R+p)); art=json.load(open(R+q)) if os.path.exists(R+q) else []
        except ValueError as e: print(f'{p}: not valid JSON, {e}'); n+=1; continue
        E=problems(p,o,art,B)
        if old and E:
            t,u=git('show',f'{old}:{p}'),git('show',f'{old}:{q}')
            if t.returncode==0: S=lambda e:re.sub(r'\[\d+\]','[]',e); K=[S(e) for e in problems(p,json.loads(t.stdout),json.loads(u.stdout) if u.returncode==0 else [],B)]; E=[e for e in E if S(e) not in K]
        for e in E: print(f'{p}: {e}')
        n+=len(E)
    print(f'{len(L)} files checked, {n} problems'); return n>0
if __name__=='__main__': sys.exit(main(sys.argv[1:]))
