# modelled fronts -> site/data/fronts.json entries (photo fronts stay until they are replaced)
import json,sys; sys.path.insert(0,'/home/user/sf/tools'); import front_hand
P='/home/user/sf/site/data/fronts.json'; L=json.load(open(P)); N={f['k']:f for f in front_hand.F}
L=[f for f in L if f['k'] not in N and 'p' in f]+list(N.values()); json.dump(L,open(P,'w'),separators=(',',':')); print(len(L),[f['k'] for f in L if 'p' not in f])
