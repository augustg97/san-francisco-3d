import sys,os,pyarrow.dataset as ds,pyarrow.fs as fs,pyarrow.compute as pc,pyarrow.parquet as pq,time
pr=os.environ.get('HTTPS_PROXY'); f=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=pr or None,connect_timeout=20,request_timeout=60)
th,ty=sys.argv[1:3]; t=time.time()
d=ds.dataset(f'overturemaps-us-west-2/release/2026-12-16.0/theme={th}/type={ty}/',filesystem=f,format='parquet')
b=(-122.4245,-122.3860,37.7780,37.8005)
q=(pc.field('bbox','xmin')<b[1])&(pc.field('bbox','xmax')>b[0])&(pc.field('bbox','ymin')<b[3])&(pc.field('bbox','ymax')>b[2])
T=d.to_table(filter=q); pq.write_table(T,f'/home/user/sf/raw/ov/{ty}.parquet'); print(ty,T.num_rows,round(time.time()-t),T.schema.names)
