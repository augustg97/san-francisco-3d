# contact sheets: photo above, our drawing below. ss_sheet.py name id id ... | all n-per-sheet k/n
import sys,json,cv2,numpy as np; R='/home/user/sf/raw/ss/'
def fit(im,w,h):
    k=min(w/im.shape[1],h/im.shape[0]); return cv2.resize(im,(max(1,int(im.shape[1]*k)),max(1,int(im.shape[0]*k))),interpolation=cv2.INTER_CUBIC if k>1 else cv2.INTER_AREA)
def sheet(ids,out,cols=3,W=500,H=150):
    rows=(len(ids)+cols-1)//cols; S=np.full((rows*(2*H+44),cols*(W+12),3),255,np.uint8)
    for n,i in enumerate(ids):
        x=(n%cols)*(W+12)+4; y=(n//cols)*(2*H+44)+4; cv2.rectangle(S,(x-3,y-3),(x+W+5,y+2*H+37),(150,150,150),1); cv2.putText(S,i,(x+4,y+22),0,.75,(0,0,200),2,16)
        for k,t in enumerate('pd'):
            im=cv2.imread(R+f'c/{i}_{t}.png')
            if im is None: continue
            im=fit(im,W,H); q=y+30+k*(H+3); S[q:q+im.shape[0],x:x+im.shape[1]]=im
    cv2.imwrite(out,S,[cv2.IMWRITE_JPEG_QUALITY,90])
if __name__=='__main__': sheet(sys.argv[2:],sys.argv[1])
