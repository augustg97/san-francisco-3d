# the wider bay: coarse aerial and terrain around the detailed area
import urllib.request,urllib.parse,os,time,concurrent.futures as cf
W0,S0,E0,N0=-122.46,37.745,-122.375,37.830; K=5
def get(u,f,ok):
    if os.path.exists(f): return 1
    for t in range(3):
        try:
            b=urllib.request.urlopen(u,timeout=55).read()
            if ok(b): open(f,'wb').write(b); return 1
        except Exception as e: err=e; time.sleep(1)
    return 0
def one(a):
    i,j=a; d=(E0-W0)/K; w,s=W0+i*d,S0+j*d
    q=urllib.parse.urlencode({'bbox':f'{w:.6f},{s:.6f},{w+d:.6f},{s+d:.6f}','bboxSR':4326,'imageSR':4326,'size':'512,648','adjustAspectRatio':'false','format':'jpg','compressionQuality':90,'f':'image'})
    return get('https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage?'+q,f'far/m{i}_{j}.jpg',lambda b:b[:2]==b'\xff\xd8')
q=urllib.parse.urlencode({'bbox':f'{W0},{S0},{E0},{N0}','bboxSR':4326,'imageSR':4326,'size':'520,660','adjustAspectRatio':'false','format':'tiff','pixelType':'F32','f':'image','interpolation':'RSP_BilinearInterpolation'})
with cf.ThreadPoolExecutor(6) as x:
    r=list(x.map(one,[(i,j) for i in range(K) for j in range(K)]))
print(sum(r),'of',len(r))
