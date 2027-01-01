# awnings of one front that share a stretch of wall and a height are set 2 cm apart, or their faces flicker
import json,gzip,base64
P='/home/user/sf/site/data/fronts.json'
def sep(F):
    n=0
    for f in F:
        A=[x for x in f['x'] if x[0]=='aw']
        for i,x in enumerate(A):
            for y in A[:i]:
                if min(x[2],y[2])-max(x[1],y[1])>.02 and (abs(x[4]-y[4])<.015 or abs(x[3]-y[3])<.015): x[3]=round(x[3]-.02,3); x[4]=round(x[4]-.02,3); x[5]=round(x[5]-.015,3) if isinstance(x[5],(int,float)) else x[5]; n+=1
    return n
if __name__=='__main__':
    j=json.load(open(P)); F=json.loads(gzip.decompress(base64.b64decode(j['z']))); print(sep(F)); json.dump({'z':base64.b64encode(gzip.compress(json.dumps(F,separators=(',',':')).encode(),9)).decode()},open(P,'w'))
