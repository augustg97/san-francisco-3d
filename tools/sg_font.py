# the typefaces of the signs, cut down to the letters in use -> raw/fonts/<key>.ttf and site/real/type/<key>.woff2, keys in KEYS order
import sys,json,re,os,glob; from fontTools.ttLib import TTFont,TTCollection; from fontTools import subset; from fontTools.varLib import instancer; from fontTools.ttLib.removeOverlaps import removeOverlaps
N='/home/user/fonts/node_modules/'; R='/home/user/sf/raw/'; OUT=R+'fonts/'; WEB='/home/user/sf/site/real/type/'; os.makedirs(OUT,exist_ok=True); os.makedirs(WEB,exist_ok=True)
V=lambda p,f:N+f'@fontsource-variable/{p}/files/{p}-latin-{f}.woff2'; S=lambda p,w=400:N+f'@fontsource/{p}/files/{p}-latin-{w}-normal.woff2'
SRC={f'a{w}{k}':(V('archivo','wdth-normal') ,dict(wdth=w,wght=g)) for w in(62,82,100,125) for k,g in(('r',500),('b',800))}
SRC|={'l4':(V('roboto-slab','wght-normal'),dict(wght=500)),'l8':(V('roboto-slab','wght-normal'),dict(wght=800)),'s4':(V('source-serif-4','wght-normal'),dict(wght=450)),'s8':(V('source-serif-4','wght-normal'),dict(wght=800)),'n8':(V('nunito','wght-normal'),dict(wght=850)),'pl':(S('playfair-display',700),None),'pa':(S('pacifico'),None),'ka':(S('kaushan-script'),None),'gv':(S('great-vibes'),None),'li':(S('limelight'),None),'un':(S('unifrakturcook',700),None)}
KEYS=list(SRC)+['zs','zf','zb']
def cut(f,chars):
    o=subset.Options(); o.layout_features=['kern']; o.name_IDs=[0,1,2,13,14]; o.notdef_outline=False; o.hinting=False; s=subset.Subsetter(o); s.populate(unicodes=[ord(c) for c in chars]); s.subset(f); return f
def main():
    T=''.join(l[0] for f in('astra','gemini') for a in map(json.loads,open(R+f'ss/ans/{f}.jsonl')) for l in a.get('L',[])); Z=''.join(sorted(set(re.findall(r'[^\x00-\u024f]',T)))+['環球舖']); L=''.join(sorted(set(re.findall(r'[\x20-\u024f]',T))))+'’‘“”•·–—©®™'
    import gzip,base64; X=gzip.decompress(base64.b64decode(json.load(open('/home/user/sf/site/data/fronts.json'))['z'])).decode(); Z=''.join(sorted(set(Z)|set(re.findall(r'[\u3005-\u30ff\u3400-\u9fff]',X))|set('+,-./:&~')))   # letters of the fronts read later
    for k,(p,ax) in SRC.items():
        f=TTFont(p)
        if ax: f=instancer.instantiateVariableFont(f,{**{a.axisTag:None for a in f['fvar'].axes},**ax})
        cut(f,L)
        try: removeOverlaps(f)
        except Exception as e: print(k,e)
        f.flavor=None; f.save(OUT+k+'.ttf'); f.flavor='woff2'; f.save(WEB+k+'.woff2')
    for k,p in(('zs','NotoSansCJK-Bold.ttc'),('zf','NotoSerifCJK-Bold.ttc')):
        c=TTCollection('/usr/share/fonts/opentype/noto/'+p); i=next(i for i,f in enumerate(c.fonts) if 'TC' in f['name'].getDebugName(1)); f=TTFont('/usr/share/fonts/opentype/noto/'+p,fontNumber=i); cut(f,Z+'0123456789 '); f.flavor=None; f.save(OUT+k+'.ttf'); f.flavor='woff2'; f.save(WEB+k+'.woff2')
    # brush: two typefaces in slices, gathered into one
    from fontTools.fontBuilder import FontBuilder; from fontTools.pens.ttGlyphPen import TTGlyphPen; from fontTools.pens.transformPen import TransformPen; from fontTools.pens.cu2quPen import Cu2QuPen
    G={}; need=set(Z); who={}
    for p,fs in(('yuji-boku',sorted(glob.glob(N+'@fontsource/yuji-boku/files/*.woff2'))),('ma-shan-zheng',sorted(glob.glob(N+'@fontsource/ma-shan-zheng/files/*.woff2'))),('lxgw-wenkai-tc',sorted(glob.glob(N+'@fontsource/lxgw-wenkai-tc/files/*-700-*.woff2')))):
        for q in fs:
            if not need: break
            f=TTFont(q,lazy=True); cm=f.getBestCmap(); h=[c for c in need if ord(c) in cm]
            if not h: continue
            gs=f.getGlyphSet(); u=1000/f['head'].unitsPerEm
            for c in h:
                pen=TTGlyphPen(None); gs[cm[ord(c)]].draw(TransformPen(Cu2QuPen(pen,1.),(u,0,0,u,0,0))); G[c]=(pen.glyph(),round(gs[cm[ord(c)]].width*u)); who[p]=who.get(p,0)+1
            need-=set(h)
    print('brush',who,'missing',''.join(sorted(need))); e=TTGlyphPen(None).glyph(); nm={c:f'u{ord(c):04X}' for c in G}; b=FontBuilder(1000,isTTF=True); b.setupGlyphOrder(['.notdef']+list(nm.values())); b.setupCharacterMap({ord(c):n for c,n in nm.items()}); b.setupGlyf({'.notdef':e,**{nm[c]:g[0] for c,g in G.items()}}); b.setupHorizontalMetrics({'.notdef':(1000,0),**{nm[c]:(g[1],0) for c,g in G.items()}}); b.setupHorizontalHeader(ascent=880,descent=-120); b.setupNameTable(dict(familyName='SF Brush',styleName='Regular')); b.setupOS2(sTypoAscender=880); b.setupPost(); b.save(OUT+'zb.ttf'); f=TTFont(OUT+'zb.ttf'); f.flavor='woff2'; f.save(WEB+'zb.woff2')
    for k in KEYS: print(k,os.path.getsize(WEB+k+'.woff2')//1000,end='KB ')
if __name__=='__main__': main()
