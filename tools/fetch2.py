import sys; sys.argv=['x']
src=open('/home/user/sf/tools/fetch.py').read().split('J=[')[0]; exec(src)
P=json.load(open('parcels.json')); blocks=sorted({p['blklot'][:-3] for p in P}); print(len(blocks))
def chunks(l,n): return [l[i:i+n] for i in range(0,len(l),n)]
inl=lambda b:'('+','.join("'%s'"%x for x in b)+')'
def multi(name,id,wh,sel,page=20000):
    f=name+'.json'
    if os.path.exists(f): return print(name,'have')
    def one(w):
        out=[];o=0
        while 1:
            d=get(D+id+'.json?'+urllib.parse.urlencode({'$where':w,'$limit':page,'$offset':o,'$order':':id','$select':sel})); out+=d; o+=page
            if len(d)<page: return out
    with cf.ThreadPoolExecutor(6) as x: r=sum(x.map(one,wh),[])
    json.dump(r,open(f,'w')); print(name,len(r),flush=True)
print(get(D+'wv5m-vpq2.json?$select=max(closed_roll_year)'))
yr=get(D+'wv5m-vpq2.json?$select=max(closed_roll_year)%20as%20y')[0]['y']
multi('roll','wv5m-vpq2',[f"closed_roll_year='{yr}' AND block in {inl(b)}" for b in chunks(blocks,40)],'parcel_number,property_location,use_code,use_definition,property_class_code_definition,year_property_built,number_of_stories,number_of_units,number_of_rooms,property_area,lot_area,construction_type,zoning_code,current_sales_date,assessed_improvement_value,assessed_land_value,closed_roll_year')
multi('permits','i98e-djp9',[f"block in {inl(b)}" for b in chunks(blocks,12)],'permit_number,permit_type_definition,block,lot,street_number,street_name,street_suffix,description,status,filed_date,issued_date,completed_date,estimated_cost,revised_cost,existing_use,proposed_use,number_of_existing_stories,number_of_proposed_stories')
multi('biz','g8m3-pdis',[f"location_end_date IS NULL AND dba_end_date IS NULL AND business_zip='{z}'" for z in '94102 94103 94104 94105 94108 94109 94111 94133 94107 94120 94126'.split()],'ownership_name,dba_name,full_business_address,business_zip,dba_start_date,location_start_date,naic_code_description,naics_code_description,location') if 0 else None
print(json.dumps(get(D+"g8m3-pdis.json?$limit=2&business_zip=94109&$where=location%20IS%20NOT%20NULL"))[:1500])
