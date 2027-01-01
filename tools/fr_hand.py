# fronts modelled by hand from their photos; fr_real.py puts them in place of the read ones
import numpy as np,cv2
def letters(text,font,h,w=None,track=0.,step=.004,up=8):
    """outlines of set type as raised letters: h the height of a capital in meters -> (pieces of art outline, width)"""
    from PIL import Image,ImageDraw,ImageFont
    S=round(h/step)*up; f=ImageFont.truetype(font,int(S*1.37)); x=0; im=Image.new('L',(int(S*1.6*len(text))+80,int(S*2.4)),0); d=ImageDraw.Draw(im)
    for c in text: d.text((x+20,int(S*.4)),c,fill=255,font=f); x+=d.textlength(c,font=f)+track*S
    a=np.array(im); ys,xs=np.where(a>127); a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]; H,W=a.shape; sx=(w/step*up/W) if w else (h/step*up/H); a=cv2.resize(a,(int(W*sx),int(h/step*up)),interpolation=cv2.INTER_AREA); H,W=a.shape
    cs,_=cv2.findContours((a>127).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); out=[]
    for c in cs:
        p=cv2.approxPolyDP(c,up*.55,True)[:,0].astype(float)
        if len(p)<3: continue
        q=np.round(np.c_[p[:,0],H-p[:,1]]/up).astype(int); q=q[np.r_[True,np.abs(np.diff(q,axis=0)).sum(1)>0]]; out.append([int(v) for v in q[0]]+[int(v) for v in np.diff(q,axis=0).ravel()])
    return out,W/up*step
def shift(L,dx): 
    n=round(dx/.004); return [[p[0]+n,*p[1:]] for p in L]
SERIF='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'; HEAVY='/usr/share/fonts/opentype/inter/Inter-Black.otf'; BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; RED='#b3202c'
def trader_joes(f):
    # 1095 Hyde (Trader Joe's and CVS): a glass wall in a checkerboard of clear, white and blue panes between thin uprights, over an open garage. Heights and widths off the straightened photo, 49.9 dots to a meter
    L=32.1; K=1600/L; u=lambda x:round(x/K,3); z=lambda y:round(13.65-y/49.9,3); W=[]; X=[]; blue='#8399b0'; white='#e3e8ea'; post='#c9d0d3'; thin='#aebcc6'
    X+=[['box',0,L,5.32,5.66,-.02,.14,'#8d979e',9],['box',0,L,z(40),12.97,-.02,.1,'#b9c1c5',9],['box',-1.5,33.6,12.97,13.55,-25.5,1.9,'#d9dad4'],['box',0,L,5.6,12.95,-24,-.32,'#a9b6c1']]
    cols=[-118,110,340,567,795,1022,1250,1477,1590]
    for i,(a,b) in enumerate(zip(cols,cols[1:])):
        w=(228-14)/4
        for k in range(4):
            x0=a+7+k*w+1.5; x1=a+7+(k+1)*w-1.5
            if x1<8 or x0>1586: continue
            x0=max(x0,2); x1=min(x1,1586); A=k%2==0; G=[(40,127),(199,286)] if A else [(40,84),(157,242)]; P=(127,199) if A else (84,157)
            for y0,y1 in G: W.append([round(u(x0)*100),round(u(x1)*100),round(z(y1)*100),round(z(y0)*100),1,0])
            X.append(['box',u(x0),u(x1),z(P[1])+.03,z(P[0])-.03,-.01,.035,white,9])
            if not A: X.append(['box',u(x0),u(x1),z(356),z(353),-.01,.03,'#6f8398',9])
        for k in(1,2,3): 
            x=a+7+k*w
            if 6<x<1586: X.append(['box',u(x-1.7),u(x+1.7),5.66,z(40),-.02,.15,thin,9])
    for x in cols[1:]: X.append(['box',u(x-7),u(x+7),5.66,12.97,-.02,.27,post,9])
    # the rail the letters stand on, and the letters themselves
    X+=[['box',u(800),u(1240),z(312),z(298),.12,.24,'#8fa3b4',9],['box',u(1255),u(1467),z(312),z(298),.12,.24,'#8fa3b4',9]]
    for t,x0,x1,y0,y1,fo in(('TRADER',812,1000,283,321,SERIF),("JOE’S",1037,1172,280,321,SERIF),('CVS',1304,1430,281,328,HEAVY),('pharmacy',1256,1470,336,376,BOLD)):
        h=(y1-y0)/49.9; A,_=letters(t,fo,h,u(x1)-u(x0)); X.append(['sg','let',u(x0),u(x1),z(y1),z(y1)+h,'#8fa3b4',[[RED,A]],.25,.12])
    X+=[q for q in f['x'] if q[0]=='blade']
    # the garage under it: posts, dark bays, hedge, door, shutter
    for a,b in((130,328),(352,512),(545,818)): X+=[['box',u(a),u(b),0,4.72,-.02,.03,'#101214',9]]
    for a,b in((130,328),(352,512)): X+=[['box',u(a),u(b),0,.95,.0,.05,'#6d7176',3],['gate',u(a),u(b),.95,3.2,.03,'#2a2e31']]
    X+=[['box',u(834),u(1076),0,4.95,-.02,.32,'#3f5a2b',13],['box',u(1398),L,0,4.95,-.02,.32,'#46632c',13],['box',u(836),u(872),3.55,4.7,.32,.36,'#dfe7ea',9]]
    f.update(top=12.95,m=[9,blue],t='#aebcc6',sc='#8f9fab',w={'st':0,'k':'fx','r':.05},gz=5.5,gm=[9,'#767d84'],W=W,co=[],g=[['d',u(1086),u(1141),0,3.75,{'k':'p','c':'#5f676c'}],['r',u(1163),u(1356),0,4.75,{'c':'#87919a','k':'roll'}]],x=X); f.pop('pt',0)
def hyde_1400(f):
    # 1400 California on its Hyde Street side: dark red brick, cream wood and terra cotta. 60.4 dots to a meter
    K=60.4; u=lambda x:round(x/K,3); z=lambda y:round(19.01-y/K,3); cream='#ddd5bc'; B='#73463b'; X=[q for q in f['x'] if q[0] in('fe',)]; 
    for q in X: q[4]='#d9d6c6'
    P=lambda s,h:[[round(a*s,3),round(b*h,3)] for a,b in((0,0),(.1,.03),(.13,.12),(.05,.16),(.05,.45),(.16,.55),(.2,.68),(.3,.78),(.33,.95),(.02,1))]
    X+=[['run',4.22,.66,24.82,P(1.15,.7),cream],['run',14.86,.66,24.82,P(1,.78),cream],['crown',.66,24.824,18.95,'cl',.98,cream]]
    for x in(430,672,915):
        c=u(x)
        for y in(459,666):
            t=z(y); X.append(['poly',[[c-.66,t-.09],[c-.3,t-.09],[c-.02,t-.24],[c+.02,t-.24],[c+.3,t-.09],[c+.66,t-.09],[c+.66,t+.14],[c+.26,t+.14],[c+.02,t+.27],[c-.02,t+.27],[c-.26,t+.14],[c-.66,t+.14]],.07,cream,9])
            X+=[['box',c-1.12,c+1.12,t+d,t+d+.07,-.01,.035,'#54291f',7] for d in(.42,-.52)]+[['box',c+s-.035,c+s+.035,t-.45,t+.42,-.01,.035,'#54291f',7] for s in(-1.08,1.08)]
    for x in(203,442,683,922,1262): X.append(['arc',u(x),17.6,.98,.22,.04,'#54291f',7])
    for w in f['W']:
        a,b,c,d=[v/100 for v in w[:4]]
        X.append(['box',a-.2,b+.2,c-.2,c-.02,-.02,.15,cream,9]); X+=[['box',q-.09,q+.09,d+.1,d+.3,-.02,.12,cream,9] for q in(a-.12,b+.12)]
    for a in(690,1445): pass
    X+=[['box',u(420),u(470),3.05,3.55,-.02,.03,'#33291f',10],['box',u(880),u(935),3.05,3.55,-.02,.03,'#33291f',10],['box',u(960),u(1015),3.2,3.7,-.02,.03,'#33291f',10]]
    for c in f['co']: c[3].update(pf='#cfc7ad',bm=[cream,9],t=cream)
    f['co'][0][3]['cap']=1
    f.update(m=[0,B],t=cream,sc='#e2dcc8',w={'st':3,'cw':.16,'t':cream,'k':'dh','r':.16},gz=4.25,gm=[9,'#64503f'],x=X,g=[['s',1.26,3.87,.55,3.05,{'b':[.35,'#64503f'],'f':'#1d1d1d','w':'dine','bl':.0,'tr':1.35}]]); f.pop('pt',0)
def cable_car(f):
    # the corner across from it: blue shop with a teal awning, cream corrugated canopy, black brick bar, hotel entry with yellow posts. 63 dots to a meter
    u=lambda x:round(x/63,3); z=lambda y:round(5.75-y/63,3); X=[]
    for q in f['x']:
        if q[0]=='cl' and q[1]<3: q[:]=['cl',u(185),u(437),z(157),z(95),.95,'#0f6e66',[],.2,{}]
        if q[0]=='cl' and 18<q[1]<20: q[9:]=[{'k':'dome'}]
        if q[0]=='let' or q[0]=='box' and len(q)>7: pass
        X.append(q)
    y='#d9a514'; k='#1d1e21'
    X+=[['cl',6.95,11.95,3.38,4.85,1.1,'#cfcbb9',[],.05,{}],['box',18.84,19.08,1.95,4.55,-.02,.1,y,9],['box',19.5,19.68,2.1,4.65,-.02,.1,y,9],['box',21.62,21.9,2.2,4.55,-.02,.1,y,9],['box',22.08,23.62,2.92,3.26,-.02,.05,'#c9b53a',9],['box',2.35,2.88,3.45,3.95,-.02,.05,'#c8ccd0',9],['box',7.1,8.85,.85,1.62,-.02,.03,'#4a3a30',9],['box',9.85,11.9,1.0,1.6,-.02,.03,'#2b2d2e',6]]
    X+=[['box',22.08+i*.128,22.1+i*.128,3.42,4.72,.02,.05,'#d8dadb',10] for i in range(13)]+[['box',22.08,23.62,3.42+i*.18,3.44+i*.18,.02,.05,'#d8dadb',10] for i in range(8)]
    f['pt']=[[-9,6.95,-9,4.98,'#1f5a9c'],[6.95,12,-9,5.,'#4a423b'],[12,99,-9,5.3,k,0]]+[q for q in f['pt'] if q[2]>4]
    f['g']=[['d',2.42,2.9,.55,3.02,{'k':'g','c':'#1f5a9c'}],['s',3.55,6.25,.78,3.02,{'b':[.02,'#1f5a9c'],'f':'#20457c','w':'plants'}],['s',7.25,8.85,1.62,3.32,{'b':[.02,'#4a3a30'],'f':'#8f887a','w':'plain'}],['d',9.,9.78,.9,3.32,{'k':'p','c':'#4f646c'}],['s',9.9,11.9,1.6,3.32,{'b':[.02,'#4a3a30'],'f':'#b9762f','w':'bar'}],['d',14.1,15.75,1.55,3.9,{'k':'g','c':'#1a1a1c'}],['s',17.3,18.65,2.8,4.05,{'b':[.02,k],'f':'#101113','w':'bar'}],['d',19.75,21.5,2.15,4.6,{'k':'g','c':'#16171a'}],['s',22.1,23.6,3.4,4.75,{'b':[.02,k],'f':'#c9ccce','w':'plain'}]]
    f['x']=X; f['W']=[w for w in f['W'] if w[3]>500]
BY={'2469':cable_car,'2136':trader_joes,'2487':hyde_1400}
