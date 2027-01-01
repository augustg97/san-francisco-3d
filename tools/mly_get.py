# open street photos (Mapillary, CC BY-SA 4.0) for a box: raw/mly/<id>.jpg ; list from mly_pilot.json. args: creator [jobs]
import json,urllib.request,concurrent.futures as cf,os,sys
R='/home/user/sf/raw/'; import datetime; WHO,_,DT=sys.argv[1].partition('@'); L=sorted([q for q in json.load(open(R+'mly_pilot.json')) if (q.get('creator')or{}).get('username')==WHO and q['is_pano'] and q.get('computed_rotation') and str(datetime.date.fromtimestamp(q['captured_at']/1000)).startswith(DT)],key=lambda q:q['captured_at'])[::int(sys.argv[2]) if len(sys.argv)>2 else 1]
def one(q):
    f=R+'mly/'+q['id']+'.jpg'
    if os.path.exists(f): return 1
    for t in range(4):
        try:
            u=json.load(urllib.request.urlopen(f"https://graph.mapillary.com/{q['id']}?fields=thumb_original_url",timeout=40))['thumb_original_url']; b=urllib.request.urlopen(u,timeout=90).read(); open(f+'.t','wb').write(b); os.rename(f+'.t',f); return 1
        except Exception as e: err=e
    print(q['id'],err); return 0
print(sum(cf.ThreadPoolExecutor(12).map(one,L)),'of',len(L))
