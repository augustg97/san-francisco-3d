# who walks the streets: g 1 man 0 woman, age, r origin shares (african, asian, caucasian), m muscle, w weight, cm height, c clothes, top/bot cloth colours, sc shoe colour, hair, hc hair colour
af=lambda a=0,c=0:{'african':1-a-c,'asian':a,'caucasian':c}; as_=lambda c=0:{'african':0,'asian':1-c,'caucasian':c}; ca=lambda a=0,b=0:{'african':b,'asian':a,'caucasian':1-a-b}; lat=lambda:{'african':.2,'asian':.35,'caucasian':.45}; sa=lambda:{'african':.4,'asian':.2,'caucasian':.4}
BK,DB,BR,LB,BL,GR,WH,RD='#14110f','#2a1c14','#4a3020','#7a5a3a','#b8935a','#8d8a86','#d2cfc9','#7a3a1e'
M=lambda n:f'male_casualsuit0{n}'; F=lambda n:f'female_casualsuit0{n}'; S=lambda n:f'shoes0{n}'
PEOPLE=[
 dict(pat=('thin','#c9c4b8'),g=1,age=31,r=as_(),m=.5,w=.45,cm=175,c=[M(2),S(2)],top='#2f3b4a',bot='#23262d',hair='short02',hc=BK),
 dict(g=0,age=28,r=ca(),m=.5,w=.42,cm=168,c=[F(1),S(3)],top='#8a4a3a',bot='#2b3648',hair='long01',hc=LB,eye='blue'),
 dict(pat=('stripe','#2c3e5c'),g=1,age=44,r=af(),m=.62,w=.58,cm=183,c=[M(4),S(1)],top='#d6d2c6',bot='#3a4152',hair='short04',hc=BK),
 dict(g=0,age=36,r=as_(),m=.45,w=.4,cm=160,c=['female_elegantsuit01',S(3)],hair='bob02',hc=BK),
 dict(g=1,age=67,r=as_(.05),m=.35,w=.45,cm=165,c=[M(5),S(1),'fedora_cocked'],top='#7d7a6c',bot='#4a4741',hair='short04',hc=GR),
 dict(g=0,age=71,r=as_(),m=.35,w=.55,cm=152,c=[F(1),S(1)],top='#6b3f5a',bot='#2b2b30',hair='short02',hc=GR),
 dict(pat=('check','#1d2a24'),g=1,age=24,r=ca(),m=.55,w=.4,cm=181,c=[M(1),S(2)],top='#3f5a46',bot='#51617a',hair='short01',hc=BL,eye='bluegreen'),
 dict(g=0,age=23,r=lat(),m=.5,w=.48,cm=163,c=[F(1),S(2)],top='#22252c',bot='#1b1c20',hair='ponytail01',hc=DB),
 dict(g=1,age=52,r=ca(.0,.0),m=.5,w=.72,cm=178,c=[M(3),S(1)],top='#4c6a8c',bot='#6e6657',hair='short03',hc=GR,eye='grey'),
 dict(g=0,age=45,r=af(),m=.5,w=.62,cm=167,c=[F(1),S(3)],top='#b8862f',bot='#22232a',hair='afro01',hc=BK),
 dict(g=1,age=38,r=sa(),m=.5,w=.52,cm=174,c=['male_elegantsuit01',S(1)],hair='short02',hc=BK),
 dict(pat=('stripe','#e8e2d2'),g=1,age=9,r=as_(.3),m=.45,w=.45,cm=133,c=[M(2),S(2)],top='#c23b2e',bot='#34455c',hair='short01',hc=DB),
 dict(pat=('stripe','#f2e9e2'),g=0,age=7,r=ca(.1,.1),m=.45,w=.45,cm=121,c=[F(1),S(2)],top='#e3a3b4',bot='#5a6d8c',hair='ponytail01',hc=LB),
 dict(g=1,age=6,r=af(0,.15),m=.45,w=.45,cm=116,c=[M(4),S(2)],top='#f0b83a',bot='#3b4454',hair='short04',hc=BK),
 dict(pat=('thin','#e8eef2'),g=0,age=11,r=as_(),m=.45,w=.42,cm=143,c=[F(1),S(2)],top='#5a8fae',bot='#2c3340',hair='long01',hc=BK),
 dict(g=1,age=15,r=lat(),m=.45,w=.42,cm=168,c=[M(3),S(2)],top='#1e2126',bot='#3a3d44',hair='short02',hc=BK),
 dict(pat=('thin','#3a3f4c'),g=0,age=16,r=af(.1,.1),m=.45,w=.42,cm=163,c=[F(1),S(2)],top='#d9d5cb',bot='#40506b',hair='Braid01',hc=BK),
 dict(g=1,age=34,r=lat(),m=.68,w=.6,cm=172,c=['male_worksuit01',S(1)],top='#c8742a',bot='#38424f',hair='short02',hc=BK),
 dict(g=0,age=58,r=ca(),m=.45,w=.6,cm=164,c=['female_elegantsuit01',S(3)],top='#2f3a4a',bot='#2f3a4a',hair='bob02',hc=WH,eye='blue'),
 dict(g=1,age=78,r=ca(),m=.3,w=.45,cm=171,c=[M(5),S(1)],top='#8c8063',bot='#5a5548',hair='short03',hc=WH,eye='lightblue'),
 dict(pat=('stripe','#e0dccf'),g=0,age=32,r=sa(),m=.5,w=.5,cm=162,c=[F(1),S(3)],top='#2f6b66',bot='#2a2c33',hair='long01',hc=BK),
 dict(g=1,age=29,r=af(),m=.62,w=.42,cm=186,c=[M(6),S(2)],top='#3a3f47',bot='#1f2126',hair='afro01',hc=BK),
 dict(g=0,age=26,r=as_(.4),m=.5,w=.4,cm=166,c=[F(1),S(2)],top='#7a8ea3',bot='#2a2e38',hair='long01',hc=BR),
 dict(g=1,age=41,r=as_(),m=.5,w=.6,cm=171,c=[M(1),S(2)],top='#6d747c',bot='#2a2d34',hair='short01',hc=BK),
 dict(pat=('stripe','#2b4a6b'),g=0,age=39,r=ca(),m=.5,w=.55,cm=170,c=[F(1),S(1)],top='#e4e0d6',bot='#51617a',hair='ponytail01',hc=RD,eye='green'),
 dict(g=1,age=60,r=af(),m=.45,w=.6,cm=177,c=[M(3),S(1),'fedora_cocked'],top='#5a2f2c',bot='#33343a',hair='short04',hc=GR),
 dict(g=0,age=66,r=lat(),m=.4,w=.66,cm=156,c=[F(1),S(1)],top='#a8573f',bot='#34363d',hair='bob02',hc=DB),
 dict(g=1,age=26,r=ca(),m=.6,w=.45,cm=184,c=[M(5),S(2)],top='#20232a',bot='#6a7486',hair='short02',hc=BR,eye='brownlight'),
 dict(g=0,age=30,r=af(0,.2),m=.5,w=.45,cm=170,c=['female_elegantsuit01',S(3)],top='#a33a4a',bot='#1f2024',hair='Braid01',hc=BK),
 dict(g=1,age=48,r=ca(),m=.5,w=.55,cm=179,c=['male_elegantsuit01',S(1)],top='#39424f',bot='#39424f',hair='short01',hc=LB,eye='blue'),
 dict(pat=('block','#e9dfb8'),g=0,age=9,r=lat(),m=.45,w=.48,cm=132,c=[F(1),S(2)],top='#8a5fa8',bot='#38465c',hair='ponytail01',hc=DB),
 dict(pat=('check','#232a33'),g=1,age=35,r=ca(.1),m=.5,w=.85,cm=180,c=[M(4),S(2)],top='#46505c',bot='#4b4f58',hair='short03',hc=RD,eye='green'),
]

for k_,p_ in enumerate(PEOPLE):
    if S(1) in p_['c']: p_.setdefault('sc',['#3b2317','#1c1a19','#4e3322','#2a2523'][k_%4])
    if S(2) in p_['c'] and k_%3==0: p_.setdefault('sc','#b9b6ae')

# ninety-six more, drawn by rule: ages, origins, builds and clothes in about the mix of a weekday in these streets
def more(n,seed=7):
    import numpy as np; R=np.random.default_rng(seed); ch=lambda L,p=None:L[int(R.choice(len(L),p=None if p is None else np.array(p)/sum(p)))]; o=[]
    TOP=['#2c3f55','#1f2126','#d9d5cb','#6b3a34','#3f5a46','#8b8f94','#b8a27c','#4c6a8c','#7a5a6a','#e6e2d8','#33363c','#5d6b4a','#a8553a','#2f5f66','#c9b48a','#54415f','#8a2f36','#9fb0bf']; BOT=['#23262d','#30333a','#3a4a63','#51617a','#2b3648','#6e6657','#4a4741','#8a7d66','#1b1c20','#5a6470']; DR=['#7d2f3a','#2f4a63','#3a3f3a','#a8553a','#1f2126','#54415f','#8a9a7a','#c9a08a','#2f5f66']; CO=['#1c1e23','#8a7355','#5a5e63','#2f3a4a','#6b4a38','#3d4238','#a89a84']; BG=['#2a2523','#5a3a28','#8a7355','#c9bda4','#39424f','#6b3a34','#3f5a46']; PU=['#1f2126','#2c3f55','#8a2f36','#3f5a46','#6d747c','#b8863a']
    AG=[4,6,8,10,12,3,7,9,11,5,8,13]
    for i in range(n):
        kid=i<12; teen=12<=i<20; old=20<=i<40; g=i%2; age=AG[i] if kid else int(R.integers(14,19)) if teen else int(R.integers(63,86)) if old else int(R.integers(20,60))
        k=ch(['as','ca','lat','af','sa'],[36,36,14,8,8]); r={'as':as_(),'ca':ca(float(R.uniform(0,.12)),float(R.uniform(0,.1))),'lat':lat(),'af':af(0,float(R.uniform(0,.2))),'sa':sa()}[k]; mix=R.random()<.12
        if mix: r=as_(.5)
        cm=int({3:96,4:103,5:110,6:116,7:122,8:128,9:133,10:138,11:144,12:150,13:157}[age] if kid else R.normal(175 if g else 162,6.5)-(4 if k=='as' else 0)-(4 if old else 0)); cm=max(148,min(195,cm)) if not kid else cm
        t={'ca':R.uniform(.8,.98),'as':R.uniform(.84,1),'lat':R.uniform(.8,1),'af':R.uniform(.8,1.15),'sa':R.uniform(.75,1)}[k]; p=dict(g=g,age=age,r=r,cm=cm,m=float(np.clip(R.normal(.5,.1),.3,.75)),w=float(np.clip(R.normal(.5 if not kid else .45,.14),.3,.92 if not kid else .6)),tone=(t,t*R.uniform(.94,1.),t*R.uniform(.88,1.)),sc=ch(['#1c1a19','#3b2317','#4e3322','#2a2523','#b9b6ae','#8a8d90']))
        hc=BK if k in('as','af','sa') else ch([DB,BR,LB,BL,RD,BK],[4,4,2,3,1,1]) if k=='ca' else ch([BK,DB,BR],[4,3,1]); 
        if mix: hc=ch([BK,DB])
        if age>62: hc=ch([GR,WH,GR,hc],[4,4,3,1])
        elif age>47 and R.random()<.45: hc=GR
        p['hc']=hc; sn=S(ch([2,4,5,6])) if kid or teen or R.random()<.62 else S(ch([1,3])); 
        if sn in(S(4),S(5),S(6)): p.pop('sc')
        if g:
            u=ch(['1','2','3','4','5','suit','work'],[4,5,4,5,4,0 if kid or teen else 5,0 if kid or teen else 1.5]); c={'suit':'male_elegantsuit01','work':'male_worksuit01'}.get(u) or M(u); p.update(c=[c,sn if u!='suit' else S(1)],top=ch(TOP),bot=ch(BOT))
            if u=='suit': q=ch(['#23262d','#2f3a4a','#4a4d52','#1b1c20']); p.update(top=q,bot=q)
            if u=='work': p.update(top=ch(['#c8742a','#b8a02f','#39424f']))
            if u in'14' and R.random()<.55: p['pat']=(ch(['check','stripe','thin','block']),ch(['#e6e2d8','#23262d','#8a2f36','#2c3f55']))
            z=R.random()
            if age>45 and z<.22: p['buzz']=0
            elif z<.35 and not kid: p['buzz']=.8 if k!='af' else .9
            else: p['hair']=ch(['short01','short02','short03']) if k!='af' else ch(['afro01','short04'])
            if age>19 and R.random()<.38: p['beard']=ch([.35,.5,.8,.8])
        else:
            u=ch(['f1','m2','m3','m5','el','dress'],[7,4,3,3,0 if kid else 3,0 if kid else 4]); p.update(top=ch(TOP),bot=ch(BOT))
            if u=='f1': p['c']=[F(1),sn]
            elif u=='el': p['c']=['female_elegantsuit01',S(3)]; p['top']=p['bot']=ch(DR+CO)
            elif u=='dress': d=ch(DR); p['c']=['female_elegantsuit01',S(3) if R.random()<.6 else sn]; p['top']=p['bot']=d; p['skirt']=(ch([d,d,ch(DR)]),float(R.uniform(.75,1.5)),ch(['plain','flower','dots','check','plain']),ch(['#e8d8c0','#f0ece2','#c9a08a']))
            else: p['c']=[M(int(u[1])),sn]
            if u in('f1','m2') and R.random()<.35: p['pat']=(ch(['stripe','thin','block']),ch(['#e6e2d8','#2c3f55','#6b3a34']))
            p['hair']=ch(['long01','bob01','bob02','ponytail01','Braid01','short02'],[4,2,3,4,1,1+4*old]) if k!='af' else ch(['afro01','Braid01','ponytail01','bob02'])
            if (k in('sa','af') or R.random()<.02) and R.random()<.3 and not kid: p.pop('hair'); p['scarf']=ch(['#8a5a6a','#2f3a4a','#c9b48a','#5d6b4a','#1f2126'])
        top=p['c'][0]
        if top in(M(2),M(5)) and R.random()<.45: q=ch(PU); p.update(puff=.26 if not kid else .2,top=q); p.pop('pat',0)
        elif not kid and top in(M(2),M(3),'male_elegantsuit01','female_elegantsuit01') and 'skirt' not in p and R.random()<.4: q=ch(CO); p.update(coat=(q,float(R.uniform(.45,1.))),top=q); p.pop('pat',0)
        if 'scarf' not in p and R.random()<(.3 if g else .16): z=ch(['cap','beanie','sun','bucket'],[4,3,1.5 if old or not g else 0,.7]); p['hat']=(z,ch(['#1f2a44','#1f2126','#8a2f36','#5a5e63','#3f5a46','#b8a27c','#d9d5cb'])) 
        if 'hat' in p and p.get('hair') in('bob01','bob02','afro01'): p['hair']='long01' if not g else 'short02'
        if R.random()<(.42 if old else .22 if not kid else .08): p['glasses']=(ch(['#111111','#2a1c14','#6a5a3a','#5a5e63']),int(R.random()<.35 and not kid))
        z=R.random()
        if kid or teen: 
            if z<.6: p['pack']=ch(['#c23b2e','#2f74b5','#3f7f4f','#7a4a9a','#1f2126','#d88a3a'] if kid else ['#1f2126','#39424f','#5a3a28'])
        elif 'scarf' not in p and z<.2: p['pack']=ch(['#1f2126','#39424f','#5a5e63','#6b4a38'])
        elif z<.36: p['cross']=ch(BG)
        elif z<.62: p['bag']=(ch(['tote','shop','brief'],[4,3,2 if g else .5]),ch(BG+['#c9c2b2','#b8b4aa']),ch([-1,1]))
        p.setdefault('hair',None); o.append(p)
    return o
PEOPLE+=more(96)
