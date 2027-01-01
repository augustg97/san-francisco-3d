import json,re,glob,collections
MON='January|February|March|April|May|June|July|August|September|October|November|December'
DATE=re.compile(r'^((?:(?:by|before|after|not before|c\.|about|early|late|mid|between|from|until)[ -])?(?:(?:%s)(?: \d{1,2},)? )?\d{4}s?(?:(?:[–-]| to | and )(?:(?:%s)(?: \d{1,2},)? )?\d{2,4}s?)?)\s+(.*)$'%(MON,MON),re.S)
SRC=re.compile(r"\s+((?:McCord's Edwards|The San Francisco Call,? \d|San Francisco Call,? \d|The San Francisco Call[,;(]|Building and (?:Engineering|Industrial) News|Daily Pacific Builder|Pacific Constructor|Organized Labor,|Architecture, Planning & Pres|National Register of Historic Places|Draft National Register|San Francisco (?:City )?Planning (?:Commission|Department)|San Francisco Department of City Planning|San Francisco Department of Public|San Francisco (?:Board|Historic Pres|Landmarks|Entertainment|Subjects|Business,|News ?Letter|Bay Guardian|neighborhood newsp|Filipino Heritage|Redevelopment|Arts Comm|Examiner|Chronicle|City Directory|Architectural|Heritage)|Board of Supervisors Journal|Bay Area Reporter archive|Crocker-Langley|Polk's|Transit Center District Survey|SF Planning|SF Treasurer|Tall Building Inventory|Legacy Business|Film Locations|Assessor-Recorder|[A-Z][A-Za-z&' –-]{3,80}(?:Historic Context Statement|Context Statement|survey, adopted|Survey, adopted|Survey \(19)|NoeHill|The Architect and Engineer|The Coast Review|Municipal Record|Office of Community|Art Commission|Modern Architecture and|East/West|Donna J\. Graves|Nina Bogdan,|Christina Dikas|Christopher VerPlanck|Department of City Planning,|Wikipedia,|PCAD|Affordable Housing Portfolio|MOHCD|Building permits? \d|Historic American|Redevelopment Agency|Journal of Electricity|Chinatown and |U\.S\. |URS |DataSF|Project notice|Preliminary |Pacific Coast Architecture|[A-Z][\w&'’\. -]{2,70}(?:Environmental Impact Report|DEIR|Draft EIR|Initial Study|Mitigated Negative Declaration|HABS|District Record)|Little, Inc|Arthur D\. Little|California Office|National Park|Swinerton,|SocketSite,|Angus Macfarlane|Van Ness Auto|Jackson Square|The Rincon Hill|The Downtown Plan|\d+ [A-Z][a-z]+ Street[^.]{0,80}(?:Report|Study|DEIR|Declaration)))")
HEAD=re.compile(r'^(.{15,200}?) — ([A-Z][^—]{2,45})$')
def load():
    D={}
    for f in sorted(glob.glob('/home/user/sf/raw/kt/*')):
        r=open(f).read(); i=r.find('{'); d=json.loads(r[i:r.rfind('}')+1])
        for x in d.get('data',[]):
            u=x['metadata'].get('sourceURL') or x['metadata'].get('url')
            if x.get('parsed'): D[re.sub(r'https?://[^/]+','',u)]=x['parsed']
    return D
def events(p):
    out=[]
    for t in p.get('t') or []:
        t=re.sub(r'\s+',' ',t.strip()); t=re.sub(r'^By ','by ',t); t=re.sub(r'^circa ','c. ',t)
        m=DATE.match(t)
        if not m: continue
        d,x=m[1],m[2]
        if re.search(r'\bPermit [\dA-Z]{5,}',x[:45]): continue
        h=HEAD.match(x)
        if h and re.search(r'20\d\d',d): out.append((d,h[1],h[2],'news')); continue
        s=''
        # earliest source starter preceded by sentence end
        for m2 in SRC.finditer(x):
            if x[:m2.start()].rstrip()[-1:] in '.)”"\'' : s=x[m2.start(1):]; x=x[:m2.start()].rstrip(); break
        if not s and (not x.endswith('.') or re.search(r'(?:Report|Statement|Study)[^.]*\b(?:19|20)\d\d\.$',x)):
            i=x.rstrip('.').rfind('. ')
            if i>0: s=x[i+2:]; x=x[:i+1]
        out.append((d,x,s,''))
    return out
def yr(d):
    m=re.findall(r'\d{4}',d); return int(m[0]) if m else 0
