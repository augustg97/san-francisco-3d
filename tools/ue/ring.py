"""The outer city for Unreal: reads site/real/ring.json, ring.bin and ring_tr.bin and writes two plain tables in Unreal's centimetres from page point (-925, 130).
usage: python3 ring.py <site folder> <out folder>  ->  ring_boxes.npy (x, y, z of the foot, yaw in degrees, length, depth, height, chance 0-1) and ring_trees.npy (x, y, z of the crown's middle, radius, chance)
Boxes belong in instanced meshes of a unit cube (foot at 0), one component per row of ring_tiles.json; the chance number picks the wall color. Ground and piers come from export.js, mode 'bridge'."""
import sys,json,gzip,os,numpy as np
S,O=sys.argv[1:3]; os.makedirs(O,exist_ok=True); j=json.load(open(S+'/real/ring.json')); OX,OY=j['o']
def runs(b,n,k): a=np.frombuffer(b[:n*2*k],np.uint8).reshape(k,2,n).astype(np.uint32); return (a[:,0]+256*a[:,1]).astype(float)
b=gzip.decompress(open(S+'/real/ring.bin','rb').read()); v=runs(b,j['n'],6); Z=np.frombuffer(b[j['n']*12:],'<i2').reshape(j['ny'],j['nx'])/4
def at(x,y):
    a=np.clip((x-OX)/j['s'],0,j['nx']-1.001); c=np.clip((y-OY)/j['s'],0,j['ny']-1.001); i,k=a.astype(int),c.astype(int); u,w=a-i,c-k
    return (Z[k,i]*(1-u)+Z[k,i+1]*u)*(1-w)+(Z[k+1,i]*(1-u)+Z[k+1,i+1]*u)*w
U=lambda x,y:((x+925)*100,(130-y)*100); ch=lambda x,y:np.modf(np.abs(np.sin(np.floor(x*2)*12.9898+np.floor(y*2)*78.233)*43758.5))[0]
x,y,w,d,a,h=OX+v[0]/8,OY+v[1]/6.5,v[2]/10,v[3]/10,v[4]/65535*np.pi,v[5]/10+3; c,s=np.cos(a),np.sin(a); z=np.maximum(np.minimum.reduce([at(x,y),at(x+c*w/2,y+s*w/2),at(x-c*w/2,y-s*w/2)]),3)-3
np.save(O+'/ring_boxes.npy',np.stack([*U(x,y),z*100,-np.degrees(a),w*100,d*100,h*100,ch(x,y)],1).astype('<f4'))
t=runs(gzip.decompress(open(S+'/real/ring_tr.bin','rb').read()),j['tn'],3); x,y,r=OX+t[0]/8,OY+t[1]/6.5,t[2]/40
np.save(O+'/ring_trees.npy',np.stack([*U(x,y),(at(x,y)+1.6+r)*100,r*100,ch(x,y)],1).astype('<f4')); json.dump({'boxes':j['at'],'trees':j['ta']},open(O+'/ring_tiles.json','w')); print(j['n'],'boxes',j['tn'],'trees')
