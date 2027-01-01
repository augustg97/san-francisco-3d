# small aerial requests: ~0.0025 deg tiles, retry, resumable. NAIPPlus, 4326, square ground pixels ~0.3 m
import urllib.request,urllib.parse,os,time,sys,concurrent.futures as cf
os.makedirs('naip',exist_ok=True)
W0,S0,E0,N0=-122.4240,37.7780,-122.3860,37.8010
DX,DY=0.0038,0.0023  # 10 x 10
def one(a):
    i,j=a; f=f'naip/{i}_{j}.jpg'
    if os.path.exists(f): return 1
    w=W0+i*DX; s=S0+j*DY
    q=urllib.parse.urlencode({'bbox':f'{w:.6f},{s:.6f},{w+DX:.6f},{s+DY:.6f}','bboxSR':4326,'imageSR':4326,'size':'1115,851','adjustAspectRatio':'false','format':'jpg','compressionQuality':92,'interpolation':'RSP_BilinearInterpolation','f':'image'})
    for t in range(3):
        try:
            b=urllib.request.urlopen('https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage?'+q,timeout=70).read()
            if b[:2]==b'\xff\xd8': open(f,'wb').write(b); return 1
        except Exception as e: time.sleep(2)
    return 0
with cf.ThreadPoolExecutor(5) as x: r=list(x.map(one,[(i,j) for i in range(10) for j in range(10)]))
print(sum(r),'of',len(r))
