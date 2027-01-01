# The city's own survey forms (DPR 523), one PDF per parcel, where one exists.
import json,urllib.request,concurrent.futures as cf,os,sys
B=json.load(open('/home/user/sf/site/data/buildings.json')); P=sorted({r[12] for r in B if r[12]}); D='/home/user/sf/raw/dpr/'
log=D+'_miss.txt'; miss=set(open(log).read().split()) if os.path.exists(log) else set()
def one(p):
    f=D+p+'.pdf'
    if os.path.exists(f) or p in miss: return
    try:
        d=urllib.request.urlopen(urllib.request.Request(f'https://sfplanninggis.org/docs/DPRForms/{p}.pdf',headers={'User-Agent':'Mozilla/5.0 (research)'}),timeout=60).read()
        if d[:4]==b'%PDF': open(f,'wb').write(d); return 1
        return ('m',p)
    except urllib.error.HTTPError as e: return ('m',p) if e.code in(404,403) else ('e',p,e.code)
    except Exception as e: return ('e',p,str(e)[:40])
n=0
with cf.ThreadPoolExecutor(4) as X, open(log,'a') as L:
    for r in X.map(one,P):
        if r==1: n+=1
        elif r and r[0]=='m': L.write(r[1]+'\n')
        elif r: print(r)
print('got',n)
