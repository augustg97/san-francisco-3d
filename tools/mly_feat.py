# street objects mapped from many photos (benches, bins, hydrants, mailboxes, cabinets, banners) -> raw/feat.json [[kind,x,y,last seen],...]
import json,urllib.request,urllib.parse,numpy as np,time; from concurrent.futures import ThreadPoolExecutor
R='/home/user/sf/raw/'; M=np.array(json.load(open(R+'fit.json'))); Mi=np.linalg.inv(M[:2]); inv=lambda x,y:(np.array([x,y])-M[2])@Mi+[-122.407,37.789]; V='bench,trash-can,fire-hydrant,mailbox,phone-booth,junction-box,banner,bike-rack'.split(',')
def get(c,s=100,d=0):
    a=inv(c[0],c[1]); b=inv(c[0]+s,c[1]+s); u='https://graph.mapillary.com/map_features?'+urllib.parse.urlencode(dict(fields='id,object_value,geometry,last_seen_at',object_values=','.join('object--'+v for v in V),bbox='%f,%f,%f,%f'%(a[0],a[1],b[0],b[1]),limit=2000))
    for k in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research-client'}),timeout=60))['data']
        except Exception as e: time.sleep(1+k*2)
    if d<2: return [q for i in(0,1) for j in(0,1) for q in get((c[0]+i*s/2,c[1]+j*s/2),s/2,d+1)]
    print('lost',c); return []
C=[(x,y) for x in range(-1400,1700,100) for y in range(-1050,1180,100)]; o={}
with ThreadPoolExecutor(16) as T:
    for r in T.map(get,C):
        for q in r: x,y=(np.array([*q['geometry']['coordinates'],1.])-[-122.407,37.789,0])@M; o[q['id']]=[q['object_value'][8:],round(x,2),round(y,2),q['last_seen_at'][:10]]
json.dump(list(o.values()),open(R+'feat.json','w'))
import collections; print(len(o),collections.Counter(v[0] for v in o.values()))
