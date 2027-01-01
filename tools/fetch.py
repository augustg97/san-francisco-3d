import json,urllib.request,urllib.parse,concurrent.futures as cf,os,time
S,W,N,E=37.7790,-122.4232,37.8000,-122.3880
D='https://data.sf.gov/resource/'
def get(u,n=5):
    for i in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'city-model/1.0'}),timeout=100) as r: return json.load(r)
        except Exception as e: err=e; time.sleep(2+3*i)
    raise err
def soda(name,id,where,sel=None,page=5000):
    f=name+'.json'
    if os.path.exists(f): return name,len(json.load(open(f)))
    out=[];o=0
    while 1:
        q={'$where':where,'$limit':page,'$offset':o,'$order':':id'}
        if sel:q['$select']=sel
        d=get(D+id+'.json?'+urllib.parse.urlencode(q)); out+=d; o+=page
        if len(d)<page: break
    json.dump(out,open(f,'w')); return name,len(out)
box=lambda g:f'within_box({g},{N},{W},{S},{E})'
poly=lambda g:f"intersects({g},'POLYGON(({W} {S},{E} {S},{E} {N},{W} {N},{W} {S}))')"
def arc(name,layer,fields='*',geom=True,page=1000):
    f=name+'.json'
    if os.path.exists(f): return name,len(json.load(open(f)))
    out=[];o=0;B='https://sfplanninggis.org/arcgiswa/rest/services/PlanningData/MapServer/%d/query?'%layer
    while 1:
        d=get(B+urllib.parse.urlencode({'where':'1=1','geometry':f'{W},{S},{E},{N}','geometryType':'esriGeometryEnvelope','inSR':4326,'outSR':4326,'spatialRel':'esriSpatialRelIntersects','outFields':fields,'returnGeometry':str(geom).lower(),'resultOffset':o,'resultRecordCount':page,'f':'json'}))
        if 'features' not in d: raise Exception(name+str(d)[:200])
        out+=[{**x['attributes'],**({'g':x.get('geometry')} if geom else {})} for x in d['features']]; o+=page
        if not d.get('exceededTransferLimit') and len(d['features'])<page: break
    json.dump(out,open(f,'w')); return name,len(out)
J=[lambda:soda('foot','ynuv-fyni',poly('shape'),'sf16_bldgid,mblr,gnd_min_m,gnd_maxcm,gnd_mediancm,median_1st_m,hgt_median_m,hgt_maxcm,hgt_meancm,hgt_majoritycm,peak_1st_m,shape'),
 lambda:soda('parcels','acdm-wktn',poly('shape')+' AND active=true','mapblklot,blklot,from_address_num,to_address_num,street_name,street_type,odd_even,zoning_code,zoning_district,analysis_neighborhood,shape'),
 lambda:soda('lines','3psu-pn9h',poly('line')),
 lambda:soda('trees','tkzw-k3nq',f"latitude > '{S}' AND latitude < '{N}' AND longitude < '{abs(E)*-1}' AND longitude > '{W}'",'species,description,siteinfo,planttype,mapdbh,latitude,longitude') ,
 lambda:soda('landmarks','rzic-39gi',poly('the_geom')),
 lambda:soda('film','yitu-d5am',poly('point')),
 lambda:soda('hoods','j2bu-swwd',poly('the_geom')),
 lambda:arc('pres',35), lambda:arc('surveys',30,geom=False), lambda:arc('cultural',109), lambda:arc('nrd',6), lambda:arc('a10d',17), lambda:arc('a11d',16), lambda:arc('hrer',32,geom=False), lambda:arc('blocks',43)]
with cf.ThreadPoolExecutor(6) as x:
    fs=[x.submit(j) for j in J]
    for f in cf.as_completed(fs):
        try: print(*f.result(),flush=True)
        except Exception as e: print('ERR',repr(e)[:300],flush=True)
