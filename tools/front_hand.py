# hand-written descriptions of building fronts, read off the measured pictures raw/fronts/*.png (tools/front_out.py packs them)
CREAM='#d6cdb6'; GRAY='#5d5b52'
def conv(w,h,px,ih,iw):
    k=w*0+iw; return (lambda x: x/iw*w),(lambda y: (ih-y)/ih*h)
def r(v): return round(v,3)
F=[]
# Nob Hill Manor, 1400-1412 California: south front, picture 1321 x 1100 for 27.62 x 22.98 m
X=lambda x: r(x/47.83); Z=lambda y: r((1100-y)/47.87)
def nobhill():
    cols=[(283,373),(462,549),(637,730),(819,908),(1003,1093)]
    fl=[[Z(755),Z(672)],[Z(599),Z(519)],[Z(444),Z(367)],[Z(306),Z(214)]]
    co=[[X(a),X(b),'w',{'n':2,'ac':1}] for a,b in cols]
    by=dict(d=.72,ch=.62,fl=[0,1,2],bm=['#d2c9b2',9],n=1,pn=2,up=[3],uw=1.75,un=2,t=CREAM,z0=Z(782),z1=Z(338))
    co=[[X(104),X(222),'b',{**by}]]+co+[[X(1147),X(1266),'b',{**by,'bal':1}]]
    x=[]
    cor=[[0,0],[.1,.03],[.13,.1],[.05,.13],[.05,.36],[.16,.42],[.2,.5],[.3,.56],[.32,.66],[.03,.72]]
    x.append(['run',Z(792),0,27.62,cor]); 
    for i in range(int(27.4/.2)): x.append(['box',.1+i*.2,.2+i*.2,Z(792)+.19,Z(792)+.3,.04,.085]) if True else 0
    x.append(['run',Z(318),0,27.62,[[0,0],[.12,.03],[.16,.12],[.2,.2],[.22,.27],[.02,.3]]])
    # ornament between the floors, corner blocks, piers of the top floor
    for a,b in cols:
        m=(X(a)+X(b))/2; u0,u1=X(a),X(b)
        for zz in (Z(473),Z(626)): x.append(['poly',[[m-.66,zz+.02],[m-.5,zz-.16],[m-.2,zz-.13],[m,zz-.24],[m+.2,zz-.13],[m+.5,zz-.16],[m+.66,zz+.02],[m+.5,zz+.16],[m+.2,zz+.13],[m,zz+.24],[m-.2,zz+.13],[m-.5,zz+.16]],.055])
        for zz in (Z(473),Z(626)): 
            for q in ([u0-.02,u1+.02,zz-.4,zz-.33],[u0-.02,u1+.02,zz+.33,zz+.4],[u0-.02,u0+.05,zz-.33,zz+.33],[u1-.05,u1+.02,zz-.33,zz+.33]): x.append(['box',*q,-.02,.035,'#4e2a20',7])
        for u in (u0-.32,u1+.1): x.append(['box',u,u+.22,Z(355),Z(343),-.02,.09])
        x.append(['box',u0-.1,u1+.1,Z(355),Z(345),-.02,.03,'#5e3224',7])
        x.append(['box',u0-.2,u1+.2,Z(213),Z(206),-.02,.1])
        x.append(['arc',m,Z(206),(u1-u0)/2-.05,.24,.05,'#54291f',7]); x.append(['box',m-.13,m+.13,Z(163),Z(146),-.02,.14])
        for s in (-1,1):
            x.append(['disc',m+s*.98,Z(158),.15,.05]); p=m+s*1.42
            x.append(['box',p-.27,p+.27,Z(300),Z(153),-.02,.16,'#5b3023',0]); x.append(['box',p-.33,p+.33,Z(153),Z(140),-.02,.26]); x.append(['box',p-.29,p+.29,Z(158),Z(153),-.02,.2])
    for a,b in ((104,222),(1147,1266)):
        m=(X(a)+X(b))/2; x.append(['box',m-1.1,m+1.1,Z(207),Z(200),-.02,.1]); x.append(['box',m-.13,m+.13,Z(158),Z(139),-.02,.14]); x.append(['arc',m,Z(200),.95,.24,.05,'#54291f',7])
    x+=[['crown',0,27.3,Z(64),'cl',1.12,CREAM,1,1]]
    zs=[Z(782)+.1,Z(612),Z(456),Z(296)]
    x+=[['fe',4.6,8.2,zs,CREAM,0,5.2],['fe',20.2,23.4,zs,CREAM,0,5.2]]
    dark='#17181b'
    # shops: Nob Hill Hardware, the arched entrance, Hair on Hyde, the corner restaurant
    g=[['s',X(93),X(570),Z(1068),Z(905),{'f':'#c9ccd0','b':[.55,dark,9],'v':5,'pw':1.55,'d':[X(262),X(330),.55,'g'],'w':'hardware','bed':'#6d675c','bl':.2,'blc':'#cfd6dc','p':[[X(345),X(415),Z(1034),Z(976),'jars'],[X(420),X(492),Z(1034),Z(976),'paint'],[X(497),X(566),Z(1034),Z(976),'veg'],[X(262),X(310),Z(960),Z(915),['#1c2126',[['OPEN',.5,.35,.4,'#ff5a4a',0],['7 DAYS',.5,.75,.24,'#e8e4d8',0]]]]]}],
       ['n',X(634),X(737),Z(1036),Z(846),{'ar':1,'t':'#d6cdb8','tl':2,'cw':.46,'r':1.0,'steps':2,'c':'#1d1714','f':'#1d1714','k':'gp'}],
       ['s',X(800),X(962),Z(1018),Z(876),{'f':'#8795a2','b':[.32,'#7f8e9b',9],'v':2,'w':'salon','bl':1,'blc':'#cad3d8'}],
       ['d',X(962),X(1026),Z(1022),Z(876),{'k':'g','r':.45,'f':'#4a5157'}],
       ['s',X(1052),X(1262),Z(1000),Z(896),{'f':'#241c18','b':[.45,'#1b1715',6],'v':3,'d':[X(1222),X(1262),.3,'g'],'w':'cafe','bl':.75,'blc':'#7d6a58'}]]
    x+=[['sign',X(93),X(570),Z(903),Z(821),.12,'#1a1b20',[['NOB HILL HARDWARE',.585,.33,.36,'#f4f3ee',0,{'mw':.74,'w':800}],['TOOLS  PAINT  HOUSEWARES  PLUMBING',.5,.75,.21,'#f4f3ee',0,{'mw':.92,'w':800}]],'box',.14],
        ['sign',X(121),X(184),Z(862),Z(830),.15,'#b3202a',[['Do it Best',.5,.52,.5,'#f6f2e6',0,{'it':1,'mw':.88,'w':800}]],'box',.05],
        ['sign',X(800),X(1024),Z(858),Z(828),.1,'#1e1f2b',[['HAIR  ON  HYDE',.5,.54,.74,'#e9ecf2',0,{'it':1,'w':800,'mw':.92}]],'box',.1],
        ['box',X(800),X(1026),Z(876),Z(862),-.02,.05,'#8795a2',9],['gate',X(966),X(1022),Z(1020),Z(884),-.2,'#2a2c2f'],
        ['box',X(1050),X(1300),Z(896),Z(800),-.02,.04,'#4a3222',9],['box',X(1262),X(1300),Z(1010),Z(896),-.02,.04,'#33241b',9],
        ['box',X(48),X(93),Z(1090),Z(1046),-.02,.05,'#191a1c',6],['box',X(570),X(610),Z(1062),Z(1026),-.02,.05,'#191a1c',6],['box',X(762),X(800),Z(1050),Z(1018),-.02,.05,'#191a1c',6],
        ['out','garden',X(178),3.0-.6,],['out','produce',X(100),1.4],['out','bench',X(1100),2.2,'#2f2b27']]
    F.append(dict(k='1305s',b=1305,a=(-953.2,173.8),e=(-925.9,178.0),d=-.65,z0=65.34,top=Z(80),m=[0,'#5a3024'],t=CREAM,sc='#cfc8b6',w=dict(r=.2,st=1,lt=1),fl=fl,co=co,g=g,x=x))
nobhill()
