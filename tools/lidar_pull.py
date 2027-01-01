import json,os,sys,concurrent.futures as cf
from lidar_get import get,O
H=json.load(open('/home/user/sf/raw/ept_h.json')); K=[k for k in H if int(k.split('-')[0])<=9 and H[k]>0]
def one(k):
    p=O+k+'.laz'
    if not os.path.exists(p): b=get(f'ept-data/{k}.laz'); open(p+'.t','wb').write(b); os.rename(p+'.t',p)
with cf.ThreadPoolExecutor(32) as ex: list(ex.map(one,K))
print('done',len(K))
