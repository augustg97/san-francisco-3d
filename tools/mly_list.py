# every open 360 photo of the area -> raw/mly_box.json
import json,numpy as np,urllib.request,time,concurrent.futures as cf,datetime; from collections import Counter
R='/home/user/sf/raw/'; M=np.array(json.load(open(R+'fit.json'))); Ai=np.linalg.inv(M[:2])
def ll(x,y): d=(np.array([x,y])-M[2])@Ai; return d[0]-122.407,d[1]+37.789
F='id,computed_geometry,computed_rotation,computed_altitude,captured_at,creator,is_pano,sequence,sfm_cluster,width,height,quality_score'
def get(b):
    x,y=b; a=ll(x,y); c=ll(x+60,y+60); lo=[min(a[0],c[0]),min(a[1],c[1]),max(a[0],c[0]),max(a[1],c[1])]
    u='https://graph.mapillary.com/images?limit=2000&is_pano=true&fields='+F+'&bbox='+','.join('%.6f'%v for v in lo)
    for t in range(6):
        try: return b,json.load(urllib.request.urlopen(u,timeout=60))['data']
        except Exception as e: err=e; time.sleep(1+t)
    print(b,err); return b,[]
B=[(x,y) for x in range(-1420,1720,60) for y in range(-1070,1200,60)]; Q={}; full=0
with cf.ThreadPoolExecutor(24) as P:
    for b,r in P.map(get,B):
        full+=len(r)>=2000
        for q in r:
            if q.get('is_pano') and q.get('computed_rotation') and q.get('computed_geometry'): Q[q['id']]=q
json.dump(list(Q.values()),open(R+'mly_box.json','w')); print(len(Q),'full cells',full)
print(Counter((q['creator']['username'],str(datetime.date.fromtimestamp(q['captured_at']/1000))[:4],q['width']) for q in Q.values()).most_common(24))
