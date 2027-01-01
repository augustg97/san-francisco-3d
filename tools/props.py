# street furniture of the pilot block -> site/data/props.json. Poles were located in the 2023 laser scan and checked in the street photos; meters and signs come from city records, moved to the kerb.
import sys,json; sys.path.insert(0,'/home/user/sf/tools'); import numpy as np
from lotwarp import warp; from shapely.geometry import Point
R='/home/user/sf/raw/'; F=json.load(open('/tmp/s/furn.json')) if len(sys.argv)<2 else json.load(open(sys.argv[1])); json.dump(F,open(R+'furn.json','w'))
import base64,gzip
G=json.load(open('/home/user/sf/site/real/ground.json')); b=gzip.decompress(base64.b64decode(G['z'])); nr,nw,nk=np.frombuffer(b[:12],np.uint32); q=np.frombuffer(b[12:],np.uint16); k=q[(nr+nw)*2:(nr+nw+nk)*2].reshape(-1,2)/20.+[-1400,-1050]; A=k[0::2]; B=k[1::2]
m=(np.abs(A-[-920,164])<115).all(1); A=A[m];B=B[m]; d=B-A; L=np.maximum(1e-6,np.hypot(*d.T)); T=d/L[:,None]; N=np.c_[T[:,1],-T[:,0]]   # towards the walk
def kerb(p,back=.45):
    p=np.array(p); u=np.clip(((p-A)*T).sum(1),0,L); c=A+T*u[:,None]; i=np.argmin(np.hypot(*(p-c).T)); return c[i]+N[i]*back,T[i],float(np.hypot(*(p-c[i])))
o=[]
for p,r in F['8vzz-qzz9']:
    if r['active_meter_flag'] not in('M','P','T') : continue
    q_=warp(Point(*p)); c,t,e=kerb((q_.x,q_.y))
    if e<5: o.append(dict(t='meter',x=round(c[0],2),y=round(c[1],2),a=round(float(np.arctan2(t[1],t[0])),2)))
for p,r in F['m48z-6ji4']:
    if '2IN' not in r.get('sign_support','').replace('"','').replace(' ',''): continue
    q_=warp(Point(*p)); c,t,e=kerb((q_.x,q_.y)); l=r['legend'].upper()
    k_='nopark' if 'NPRK' in l or 'NO PARK' in l else 'tow' if l.startswith('TA') else 'noleft' if 'NO LEFT' in l else 'dne' if 'DO NOT ENTER' in l else 'stop2' if 'CABLE' in l else None
    if e<5 and k_: o.append(dict(t='post',k=k_,x=round(c[0],2),y=round(c[1],2),a=round(float(np.arctan2(t[1],t[0])),2)))
print(len(o),{x['t'] for x in o}); C=.157; H=C+np.pi/2
o+=[
 dict(t='lamp',x=-919.1,y=153.0,h=9.4,a=C,l=2.4,sign='California',sa=C,sig=[C,H],ped=1,oneway=1),
 dict(t='lamp',x=-928.5,y=176.0,h=9.4,a=-H,l=3.4,sign='California',sa=H,sig=[C,-H],ped=1,box=1),
 dict(t='lamp',x=-909.6,y=180.3,h=8.6,a=C+np.pi,l=2.2,sign=None),
 dict(t='lamp',x=-902.4,y=158.3,h=8.8,a=H,l=3.2,sign='Hyde',sa=H,sig=[C+np.pi],ped=1,oneway=1,ban=1),
 dict(t='sig',x=-905.1,y=178.7,sig=[C+np.pi,-H],ped=1), dict(t='sig',x=-904.4,y=155.3,sig=[H,C+np.pi],ped=1),
 dict(t='util',x=-911.0,y=185.4,h=13.2,a=C,tr=1), dict(t='util',x=-904.2,y=151.0,h=13.0,a=C), dict(t='util',x=-914.6,y=203.2,h=13.4,a=C), dict(t='util',x=-899.7,y=122.2,h=12.8,a=C), dict(t='util',x=-895.3,y=95,h=12.8,a=C), dict(t='util',x=-918.6,y=229,h=13.2,a=C),
 dict(t='pylon',x=-922.7,y=151.9,a=H), dict(t='shelter',x=-927.7,y=153.9,a=C,w=4.1,d=1.5,c='red'), dict(t='shelter',x=-924.6,y=186.4,a=H+np.pi,w=4.1,d=1.5,c='red'),
 dict(t='canopy',x=-928.9,y=147.3,a=C,w=7.9,d=1.5,h=2.7), dict(t='booth',x=-942.0,y=146.5,a=C,w=4,d=4,h=3.2),
 dict(t='cab',x=-924.6,y=153.3,a=C), dict(t='bench',x=-931.6,y=176.6,a=C), dict(t='bench',x=-902.9,y=149.0,a=H), dict(t='hyd',x=-925.7,y=176.4), dict(t='can',x=-903.2,y=179.6), dict(t='can',x=-920.4,y=151.6), dict(t='can',x=-900.6,y=158.9),
 dict(t='lot',x=-922.0,y=141.7,h=6.2,a=0), dict(t='lot',x=-932.2,y=113.2,h=6,a=0), dict(t='exit',x=-922.4,y=141.6,a=H), dict(t='dne',x=-920.6,y=135.6,a=H), dict(t='dne',x=-923.0,y=114.6,a=H),
 dict(t='fence',p=[-919.9,149.4,-921.4,142.4]), dict(t='fence',p=[-920.3,135.6,-917.3,116.2]), dict(t='fence',p=[-922.5,150.6,-934.5,148.7]), dict(t='fence',p=[-942.9,110.7,-931.2,112.6]),
 dict(t='hedge',x=-920.7,y=142.7,a=H,w=1.6,d=.9), dict(t='hedge',x=-920.4,y=134.5,a=H,w=1.6,d=.9), dict(t='hedge',x=-919.5,y=129,a=H,w=2.2,d=.9), dict(t='hedge',x=-917.3,y=115.8,a=H,w=1.6,d=.9),
]
o.append(dict(t='wall',p=[-936.7,108.25,-916.05,111.62],z=77.6,c=[.33,.335,.335],s=[['board',13.6,6.6,7.3,3.3],['paint',13.9,3.3,6.4,2.9],['pside',18.6,1.9,1.1,1.6]])); o.append(dict(t='globe',x=-914.9,y=115.4))
for x,y in((-919.6,157.6),(-923.4,157.3),(-927.4,156.7),(-917.6,155.2),(-905.6,161.4),(-901.6,162.6),(-906.0,158.0)): o.append(dict(t='boll',x=x,y=y))
for a,b,z in(((-914.6,203.2),(-911.0,185.4),0),((-911.0,185.4),(-904.2,151.0),0),((-904.2,151.0),(-899.7,122.2),0),((-899.7,122.2),(-895.3,95),0),((-918.6,229),(-914.6,203.2),0)): o.append(dict(t='wire',p=[*a,*b]))
# cars and trees where the city's 2025 aerial photo shows them: x, y, heading in degrees, body (0 sedan 1 SUV or pickup 2 van), paint
S_,N_=99,279; W=9; E=189
CARS=[(-937.6,141.1,75,1,'k'),(-934.5,142.2,78,0,'r'),(-931.8,142.1,76,1,'g'),(-929.2,142.8,78,1,'g'),(-926.6,142.7,74,0,'k'),(-923.9,142.9,74,0,'s'),(-924.5,133.9,118,1,'w'),(-930.2,131.6,120,0,'w'),(-926.9,127.1,122,1,'g'),(-940.3,129.6,90,1,'r'),(-937,115.2,78,1,'w'),(-934.4,115.4,72,0,'s'),(-931.7,116.1,70,0,'s'),(-929.1,116.5,73,0,'s'),(-925.9,117.3,68,0,'r'),(-922.9,117.5,66,1,'k'),(-920.3,117.4,70,0,'w'),
 (-916.6,147.1,279,0,'w'),(-904.7,145.7,279,2,'w'),(-902.6,132.9,279,1,'k'),(-901.4,126.5,279,0,'w'),(-900.7,119.3,279,2,'k'),(-899.3,112.6,279,1,'k'),(-897.5,99.9,279,0,'g'),(-896.2,93.4,279,1,'w'),(-894.7,82.2,279,2,'w'),(-910.5,110.2,279,0,'w'),(-908.6,96.3,279,0,'w'),(-912.2,139.8,279,1,'k'),(-907.4,111,279,1,'d'),
 (-927.2,220,279,0,'w'),(-925.9,211.1,279,1,'g'),(-932.7,256,279,1,'w'),(-912.2,187.4,99,0,'w'),(-912.9,191.5,99,0,'b'),(-913.7,196.2,99,0,'w'),(-914.4,201.5,99,0,'k'),(-916.3,213,99,2,'w'),(-917.4,220,99,0,'w'),(-918.5,226.4,99,1,'g'),(-919.4,232,99,0,'k'),(-920.4,239,99,1,'w'),(-922.7,254.5,99,0,'w'),(-921.2,205.6,99,0,'s'),
 (-942.9,170.6,189,1,'w'),(-951.2,169.5,189,0,'w'),(-957.3,168.5,189,1,'k'),(-963.5,168.1,189,1,'k'),(-969.7,166.8,189,1,'g'),(-976,165.8,189,1,'r'),(-982,164.8,189,0,'k'),(-992.6,162.8,189,0,'b'),(-986.2,147.6,9,1,'w'),(-975.3,149.7,9,2,'w'),(-960,151.9,9,0,'w'),(-939,155.6,9,0,'s'),(-931.5,159.6,9,0,'k'),
 (-895.3,178.5,189,1,'k'),(-890,179.6,189,0,'s'),(-883.3,180.6,189,1,'g'),(-877.5,181.6,189,1,'w'),(-871.4,182.5,189,0,'k'),(-866.7,183.2,189,0,'w'),(-852.5,185.2,189,0,'k'),(-847.3,186.2,189,0,'b'),(-842,187.3,189,0,'w'),(-837,188,189,0,'s'),(-825.7,189.8,189,1,'k'),(-897.2,175.4,189,0,'w'),
 (-898.2,161.7,9,1,'g'),(-893,162.6,9,0,'k'),(-888,163.1,9,0,'k'),(-882.9,163.9,9,1,'k'),(-874.6,165.2,9,0,'d'),(-869.6,166,9,0,'b'),(-855.5,168.1,9,0,'w'),(-844.5,170.2,9,0,'g'),(-824,173.3,9,1,'s')]
TREES=[(-954.8,151.2,6.8,2.7),(-948.4,151.2,6,2.1),(-942.6,152.7,6.4,2.4),(-938,152.8,6.6,2.4),(-931.8,154.4,7.4,3.1),(-952.7,171.6,4.6,1.2),(-963.9,169.7,5.2,1.7),(-982.6,166.4,6.8,2.5),(-998.7,163.4,6.6,2.6),(-1013.6,161.4,5.6,2),(-918.1,148,4.6,1.5),(-915.4,129,5.8,2.1),(-917,135.2,2.9,.6),(-932.8,244.5,8.6,3.2),(-929.4,234.6,8.8,3.6),(-928.3,226.4,8.4,3.4),(-921.4,255,5,1.7),(-895.2,160.7,6,2.2),(-893.6,180.5,7.6,2.3),(-879.6,182.8,6.4,2.1),(-865.6,184.8,5.4,1.8),(-855.4,186.8,6.4,2.2),(-850.8,187.2,6,2),(-846.8,188.8,6.2,2),(-842.9,188.7,5.6,1.8),(-838.6,189.6,5.6,1.8),(-833.7,190.6,5.4,1.6),(-827.6,191.8,5.2,1.7),(-880.2,162.9,5,1.6),(-864.8,165.8,6,2.1),(-850.4,168.4,4.8,1.3)]
o.append(dict(t='cars',l=[[x,y,a,k,c] for x,y,a,k,c in CARS])); o.append(dict(t='trees',l=TREES))
for i in o:
    for z in('a','sa'):
        if z in i: i[z]=round(float(i[z]),3)
    if 'sig' in i: i['sig']=[round(float(v),3) for v in i['sig']]
json.dump(o,open('/home/user/sf/site/data/props.json','w'),separators=(',',':'))
