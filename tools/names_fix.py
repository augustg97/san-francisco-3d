# Tidy half-capitalised building names from the city's lists. Safe to run twice; run after pack.py.
import json,re,os
D='/home/user/sf/site/data/'; KEEP={'YMCA','YWCA','PG&E','PG','II','III','IBM','RKO','U.S.','S.F.','SF','A.C.T.'}
GEN=re.compile(r"(?i)^(parking( lot)?|stores?( building)?|vacant( lot)?|demolished|building|apartment building|flats|residence|store (and|with) .*|commercial stores building|flats: .*|garage|office building)$")
EX={'Tin How Temple: Sue Hing Benvlnt Assoc':'Sue Hing Benevolent Association and Tin How Temple','Glide Memorial Church Parking Lot':'Glide Memorial Church','Powell Cinema:demolished':'Powell Cinema (demolished)','C.C.Moore Building/Terminal Plaza Buidin':'C. C. Moore Building/Terminal Plaza Building','Pacific Coast Stock Exchange Trading Rm':'Pacific Coast Stock Exchange','Presidio and Ferries Railroad Car Bar':'Presidio and Ferries Railroad Car Barn','Old Flood Mansion -Pacific Union Club':'Flood Mansion, Pacific-Union Club','Sam Yup Benevlent Association':'Sam Yup Benevolent Association','R.S.Brown Hotel (Columbia Hotel)':'R. S. Brown Hotel (Columbia Hotel)'}
def nice(n):
    if not n: return n
    n=n.replace("'",'’').replace('"','').strip()
    for a,b in {'Soceity':'Society','Curch':'Church','Episocpal':'Episcopal','Arartments':'Apartments','Buildi$':'Building','Benevlent':'Benevolent',' on Tong':' On Tong',' on Dong':' On Dong','Rae or Howard':'Rae or Howard','moffatt':'Moffatt','Savage-rae':'Savage-Rae','Josepph':'Joseph',' of The ':' of the ','(Hri)':'','(Lots 3,6,7,8,9)':'','(lots 3,6,7,8,9)':'','S.':'S.'}.items(): n=re.sub(re.escape(a) if a!='Buildi$' else a,b,n).strip()
    n=re.sub(r"[A-Z][A-Z&.’]+",lambda m:m[0] if m[0] in KEEP or re.fullmatch(r"([A-Z]\.)+",m[0]) else m[0][0]+m[0][1:].lower(),n)
    n=re.sub(r"\b([A-Za-z])\.([a-z])\b\.?",lambda m:m[0].upper(),n)              # B.m.w. / S.f / C.c.moore
    n=re.sub(r"((?:[A-Z]\.)+)([a-z])\.",lambda m:m[1]+m[2].upper()+'.',n)
    n=re.sub(r"([/:(\-.])([a-z])(?=[a-z])",lambda m:m[1]+m[2].upper(),n) if '/' in n or '(' in n or re.search(r'[A-Z]\.[a-z]{2}',n) or '-navy' in n else n
    n=re.sub(r"\bMc([a-z])",lambda m:'Mc'+m[1].upper(),n); n=re.sub(r"\b([OD])’([a-z])(?=[a-z])",lambda m:m[1]+'’'+m[2].upper(),n)
    n=re.sub(r"\b(Or|And|Of)\b",lambda m:m[0].lower() if m.start() and n[m.start()-1]==' ' and m[0]!='The' else m[0],n)
    n=EX.get(n,n); return '' if GEN.match(n) else n
B=json.load(open(D+'buildings.json')); ch={}
for b in B:
    a=b[17]; b[17]=nice(a) if a else a
    if a!=b[17]: ch[a]=b[17]
json.dump(B,open(D+'buildings.json','w'),ensure_ascii=False,separators=(',',':'))
for f in os.listdir(D+'r'):
    j=json.load(open(D+'r/'+f))
    for r in j.values():
        if 'hn' in r:
            r['hn']=nice(r['hn']); 
            if not r['hn']: del r['hn']
        for l in r.get('lm',[]) if r.get('lm') and isinstance(r['lm'][0],list) else [r['lm']] if r.get('lm') else []: l[1]=nice(l[1])
    json.dump(j,open(D+'r/'+f,'w'),ensure_ascii=False,separators=(',',':'))
S=json.load(open(D+'search.json'))
for k,v in S.items(): v[1]=[x for x in map(nice,v[1]) if x]
json.dump(S,open(D+'search.json','w'),ensure_ascii=False,separators=(',',':'))
for a,b in sorted(ch.items()): print(a,'->',b)
