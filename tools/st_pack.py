# Ground tiles go out four to a file (a page holds at most 512 files): site/st/q_<i/2>_<j/2>.jpg is up to four JPEGs end to end, index.json says where each starts
import os,re,json,glob
R='/home/user/sf/'; S=R+'site/st/'; [os.remove(f) for f in glob.glob(S+'q_*.jpg')]; P={}; Q={}
for f in sorted(glob.glob(R+'raw/st_c/c_*.jpg')):
    i,j=map(int,re.findall(r'c_(\d+)_(\d+)',f)[0]); P.setdefault((i>>1,j>>1),[]).append((i,j,open(f,'rb').read()))
for (a,b),L in P.items():
    o=0
    with open(S+f'q_{a}_{b}.jpg','wb') as h:
        for i,j,d in L: h.write(d); Q[f'{i}_{j}']=[o,len(d)]; o+=len(d)
json.dump({'t':list(Q),'q':Q},open(S+'index.json','w'),separators=(',',':')); print(len(Q),'tiles in',len(P),'files')
