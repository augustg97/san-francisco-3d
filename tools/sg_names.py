# the page's typefaces are cut down copies, so they carry names of their own (Open Font License, reserved names) and the makers' copyright; run after sg_font.py; writes repo/licenses/fonts.txt
import glob,os,re; from fontTools.ttLib import TTFont,newTable
W='/home/user/sf/site/real/type/'; N='/home/user/fonts/node_modules/'; KEY=dict(a='archivo',l='roboto-slab',s='source-serif-4',n='nunito',pl='playfair-display',pa='pacifico',ka='kaushan-script',gv='great-vibes',li='limelight',un='unifrakturcook'); ofl=''; head=[]
def lic(p):
    t=open(next(f for f in(N+f'@fontsource/{p}/LICENSE',N+f'@fontsource-variable/{p}/LICENSE') if os.path.exists(f))).read(); return t
for p in('archivo','roboto-slab','source-serif-4','nunito','playfair-display','pacifico','kaushan-script','great-vibes','limelight','unifrakturcook','yuji-boku','ma-shan-zheng','lxgw-wenkai-tc'):
    t=lic(p)
    if 'Apache' in t: head.append(f'{p}: Copyright 2018 The Roboto Slab Project Authors (https://github.com/googlefonts/robotoslab). Apache License 2.0, https://www.apache.org/licenses/LICENSE-2.0'); continue
    c=' '.join(l.strip() for l in t.split('This Font Software')[0].splitlines() if l.strip()); head.append(f'{p}: {c}'); ofl=ofl or t[t.index('This Font Software'):]
head+=['noto-sans-cjk-tc: (c) 2014-2021 Adobe (http://www.adobe.com/)','noto-serif-cjk-tc: (c) 2017-2023 Adobe (http://www.adobe.com/)']
head=[re.sub(r'\S+@\S+?(?=[)|,\s])','',h).replace('|)',')') for h in head]
open('/home/user/sf/repo/licenses/fonts.txt','w').write('The typefaces in site/real/type/ are cut down to the letters that the signs use and carry names of their own ("SF3D ...").\nThey are made from the typefaces below, all under the SIL Open Font License 1.1 (text at the end) except Roboto Slab (Apache License 2.0).\n"SF3D zb" gathers letters of yuji-boku, ma-shan-zheng and lxgw-wenkai-tc.\n\n'+'\n\n'.join(head)+'\n\n\n'+ofl)
for p in sorted(glob.glob(W+'*.woff2')):
    k=os.path.basename(p)[:-6]; f=TTFont(p); n=f['name'] if 'name' in f else newTable('name'); n.names=getattr(n,'names',[]); f['name']=n; c=n.getDebugName(0) or 'see licenses/fonts.txt'
    n.names=[r for r in n.names if r.nameID in(0,13,14)]; ap=k[0]=='l' and k!='li'
    for i,v in((0,c),(1,'SF3D '+k),(2,'Regular'),(4,'SF3D '+k),(6,'SF3D-'+k),(13,'Apache License 2.0' if ap else 'SIL Open Font License 1.1'),(14,'https://www.apache.org/licenses/LICENSE-2.0' if ap else 'https://openfontlicense.org')): n.setName(v,i,3,1,0x409)
    f.flavor='woff2'; f.save(p)
