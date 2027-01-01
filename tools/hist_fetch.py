# History sources: ended business registrations, the 2007 roll, landmark reports.
import json,urllib.request,urllib.parse as p,concurrent.futures as cf,os,re
os.chdir('/home/user/sf/raw')
def raw(u,t=100):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research'}),timeout=t).read()
        except urllib.error.HTTPError as e:
            if e.code in(403,404): return None
        except Exception: pass
def g(i,**q): return json.loads(raw(f'https://data.sf.gov/resource/{i}.json?'+p.urlencode({'$'+k:v for k,v in q.items()})))
def pull(i,w,sel,n=10000):
    out=[]; o=0
    while 1:
        d=g(i,where=w,select=sel,limit=n,offset=o,order=':id'); out+=d; o+=n
        if len(d)<n: return out
Z='94102 94103 94104 94105 94108 94109 94111 94133'.split()
if not os.path.exists('biz_old.json'):
    with cf.ThreadPoolExecutor(8) as x: r=sum(x.map(lambda z:pull('g8m3-pdis',f"business_zip='{z}' AND (dba_end_date is not null OR location_end_date is not null)",'ownership_name,dba_name,full_business_address,dba_start_date,location_start_date,location_end_date,dba_end_date,naics_code_descriptions_list,location'if 0 else 'ownership_name,dba_name,full_business_address,dba_start_date,location_start_date,location_end_date,dba_end_date,self_reported_naics_code,location'),Z),[])
    json.dump(r,open('biz_old.json','w')); print('biz_old',len(r))
B=json.load(open('../site/data/buildings.json')); bl=sorted({r[12][:4] for r in B if r[12]})
if not os.path.exists('roll07.json'):
    ch=[bl[i:i+30] for i in range(0,len(bl),30)]
    with cf.ThreadPoolExecutor(6) as x: r=sum(x.map(lambda c:pull('wv5m-vpq2',"closed_roll_year='2007' AND block in("+','.join("'%s'"%b for b in c)+")",'parcel_number,current_sales_date,assessed_improvement_value,assessed_land_value,use_definition,number_of_units'),ch),[])
    json.dump(r,open('roll07.json','w')); print('roll07',len(r))
