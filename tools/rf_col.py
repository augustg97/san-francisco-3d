# colours of every roof level and object, and flat patches of another tone -> raw/roof/col_<part>.pkl. rf_col.py part parts
from rf_cand import *
import time
if __name__=='__main__':
    a,n=int(sys.argv[1]),int(sys.argv[2]); Z={}; t=time.time()
    for j,i in enumerate(sorted(S)[a::n]):
        try: v=one(i)
        except Exception as x: print(i,repr(x)); v=None
        if v: Z[i]=([o for o,*_ in v[0]],)+tuple(v[1:])
        if j%200==0: print(j,round(time.time()-t),flush=True)
    pickle.dump(Z,open(R+f'roof/col_{a}.pkl','wb')); print('done',len(Z))
