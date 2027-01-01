# building entries from three National Register nominations -> {parcel or address: facts}
import re,json,html
R='/home/user/sf/raw/nr/'
def ut():
    t=html.unescape(open(R+'ut.md').read()); out=[]
    H=list(re.finditer(r'\|\s*([^|\n]*?)\s*\|\s*([^|\n]*?)\s*\|\s*(\d{3,4}[A-Z]?/[^|\n]*?)\s*\|\s*(Contributor|Non-Contributor)[^|\n]*\|?',t))
    for i,m in enumerate(H):
        body=t[m.end():H[i+1].start() if i+1<len(H) else m.end()+1500]
        body=re.sub(r'\n---[\s\S]*?(?=\n\|)','\n',body); body=' '.join(re.sub(r'[|]+',' ',l) for l in body.split('\n') if not re.match(r'\s*\|?[\s\-|:]+$',l) and not re.search(r'United States Dep|NATIONAL REG|CONTINUATION|Section number|May 2008|San Francisco County|^#',l)); body=re.sub(r'\s+',' ',body).strip()
        b,l=m[3].split('/',1); L=re.findall(r'\d+[A-Z]?',l); out.append(dict(ad=(m[1]+' '+m[2]).strip(),ap=[b.zfill(4)+(x.zfill(3) if x.isdigit() else x[:-1].zfill(3)+x[-1]) for x in L[:3]],c=m[4]=='Contributor',b=body))
    for e in out:
        S=[s.strip() for s in re.split(r';(?![^()]*\))',e['b'])]; r={}; r['c']='' ; names=[]
        for k,s in enumerate(S):
            s=s.rstrip('.')
            lo=s.lower()
            if re.fullmatch(r'(c\. ?|ca\. ?)?1[89]\d\d([-/,& ]+(c\. ?)?\d{2,4})*( \(?[a-z ]+\)?)?',lo) and 'y' not in r: r['y']=s
            elif re.match(r'owner',lo): r['w']=re.sub(r'^owners?( and [\w ]+)?:? ?','',s)
            elif re.match(r'(resident )?owner|architects?\b|engineers?\b|builders?\b|designers?\b|contractors?\b',lo) or re.match(r'architect and|architects and',lo): r.setdefault('a',re.sub(r'^(architects?|engineers?|designers?|builders?|contractors?)( and [\w]+)?,? ?','',s,flags=re.I) + (' (engineer)' if lo.startswith('engineer') else ' (builder)' if lo.startswith('builder') else ''))
            elif re.search(r'\bstor(y|ies)\b',lo) and re.match(r'[\d½]',lo) and 'fl' not in r and not re.search('apartment|hotel|building with',lo): r['fl']=s
            elif 'ornamentation' in lo and 'vestibule' not in lo: r['o']=re.sub(r' ?ornamentation','',s)
            elif 'composition' in lo: pass
            elif lo.startswith(('vestibule','lobby','entry')): r['v']=(r.get('v','')+'; '+re.sub(r'^(vestibule|lobby|entry)[:,]? ?','',s,flags=re.I)).strip('; ')
            elif lo.startswith('alteration'): r['c']='Altered: '+re.sub(r'^alterations?:? ?','',s,flags=re.I)
            elif re.search(r'neon|sign\b|marquee',lo): r['sg']=s
            elif 'structure' in lo and len(s)<90 or 'fac' in lo and re.search('brick|stucco|terra|concrete|stone|marble|galvan|tile',lo): r['m']=(r.get('m','')+', '+s).strip(', ')
            elif k<3 and 'u' not in r:
                if re.search(r'(apartment|hotel|store|building|garage|church|theat|restaurant|office|shop|house|flats|laundry|club|bath|rooms|lofts?|warehouse|school|bank|gym|film|mission)',s) and not re.search(r'^[A-Z][\w’\'\-\.&]+ .*(Apartments|Hotel|Building|Theat|Church|Garage|House|Club|Hall)\b',s): r['u']=s
                elif k==0: names.append(s)
        if names: r['n']=names[0]
        if e['c'] is False: r['c']=(r['c']+' ').strip()
        e['r']={k:v for k,v in r.items() if v}
    return out
def lnh():
    t=html.unescape(open(R+'lnh.md').read()); t=re.sub(r'\n---\n[\s\S]*?(?=\n\d+\. )','\n',t)
    A={}
    for m in re.finditer(r'^(\d{1,3})\.\s+([\s\S]+?)(?=\n\s*\d{1,3}\.\s|\n---|\Z)',t,re.M):
        n=int(m[1]); s=re.sub(r'\s+',' ',m[2]).strip()
        if s.startswith('(See'): continue
        q=re.match(r'(?:(.*?), )?(\d[\d\-/ &]*(?:, \d+)*) ([A-Z][\w\.\' ]+?(?:Street|Avenue|Alley|Place|Terrace|Court|St|Ave|Lane|Way)s?)\b[\.,]?\s*(.*)',s)
        if not q: continue
        e=A.setdefault((q[2].strip(),q[3]),{'ad':q[2].strip()+' '+q[3]}); nm=q[1]; d=q[4]
        if nm and not re.match(r'(Apartments?|Commercial|Hotel|Office|Residential|Store|Garage|Private garage|Flats?)( building)?s?$',nm,re.I): e['n']=re.sub(r'^([\w\'\.]+), (\w+), House',r'\2 \1 House',nm)
        elif nm: e.setdefault('u',nm.lower())
        if re.match(r'(c\. ?)?1[89]\d\d',d):
            e['y']=re.match(r'(?:c\. ?)?1[89]\d\d',d)[0]; a=re.search(r'architects? ([^(,]+(?:, (?:Jr|Inc)\.?)?)',d); 
            if a and 'unknown' not in a[1]: e['a']=a[1].strip().rstrip('.')
            b=re.search(r'builder ([A-Z][^(,]+)',d)
            if b and 'a' not in e: e['a']=b[1].strip()+' (builder)'
            w=re.search(r'(?:for|owner) ([A-Z][^(,]+)',d)
            if w: e['w']=w[1].strip().rstrip('.')
            o=re.search(r'originally ([^.;]+)',d)
            if o: e['u']=o[1].strip()
        else:
            p=[x.strip() for x in d.split('. ')]; f=[x.strip() for x in p[0].split(', ')] if p else []
            if f and 'stor' in f[0]: e['fl']=f[0]
            c=[x for x in f if 'cladding' in x]; 
            if c: i=f.index(c[0]); e['m']=', '.join(x for x in f[1:i+1] if 'plan' not in x).replace(' cladding','')
            o=[x for x in f if 'ornament' in x]
            if o: e['o']=o[0].replace(' ornament','')
            if len(p)>1: e['c']='. '.join(p[1:]).strip()
    return [{'ad':e.pop('ad'),'r':e} for e in A.values()]
if __name__=='__main__':
    U=ut(); L=lnh(); print(len(U),len(L)); import collections
    for q in(U,L):
        print({k:sum(k in e['r'] for e in q) for k in 'n u y w a fl m o v c sg'.split()}); print(json.dumps(q[7],ensure_ascii=False)[:900]); print(json.dumps(q[190],ensure_ascii=False)[:900])
    print(sum(e['c'] for e in U))
