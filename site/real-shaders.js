// Photoreal layer, part 1: materials. Windows, reveals, rooms and shopfronts are traced per pixel on real building shapes.
const RS = {};
RS.common = `
uniform sampler2D uSvf,uEnv;uniform highp sampler2DArray uMat;uniform vec4 uSvfB;uniform vec3 uSun;uniform float uNight,uDusk,uT,uFar;
float gSun=1.,gSky=1.;vec3 gEm=vec3(0.);
float h1(float p){return fract(sin(p*127.1+3.7)*43758.5453);}
float h2(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float skyAt(vec3 w){float z=w.y-uSvfB.w;return z;}
float svf(vec3 w,float ag){vec2 q=vec2((w.x-uSvfB.x)/uSvfB.z,1.-(-w.z-uSvfB.y)/uSvfB.w);if(q.x<0.||q.y<0.||q.x>1.||q.y>1.)return .95;q=clamp(q,vec2(.002),vec2(.998));
 float lv=ag<7.?clamp((ag-1.5)/5.5,0.,1.):ag<16.?1.+(ag-7.)/9.:ag<30.?2.+(ag-16.)/14.:ag<55.?3.+(ag-30.)/25.:ag<95.?4.+(ag-55.)/40.:5.+min(1.,(ag-95.)/55.);
 float a=floor(lv),f=lv-a;float y0=1.-(a+q.y)/7.,y1=1.-(min(6.,a+1.)+q.y)/7.;return mix(texture2D(uSvf,vec2(q.x,y0)).r,texture2D(uSvf,vec2(q.x,y1)).r,f);}
float lnm(vec3 c){return dot(c,vec3(.3,.59,.11));}
vec3 duskc(vec3 d){float h=max(d.y,0.),a=pow(dot(normalize(d.xz+vec2(1e-4,0.)),normalize(uSun.xz))*.5+.5,1.6),m=max(0.,dot(d,uSun));vec3 lo=mix(vec3(.46,.3,.33),vec3(1.35,.6,.22),a),mi=mix(vec3(.2,.22,.36),vec3(.56,.4,.36),a),to=vec3(.055,.1,.24);vec3 c=mix(lo,mi,smoothstep(0.,.2,h));c=mix(c,to,smoothstep(.1,.8,h));return c+vec3(1.,.48,.16)*(pow(m,8.)*.3+pow(m,60.)*.6);}
vec3 envAt(vec3 d,float lod){vec2 e=vec2(atan(d.z,d.x)*.15915494+.62,asin(clamp(d.y,-1.,1.))*.31830989+.5);vec3 c=textureLod(uEnv,e,lod).rgb;c=c*c;c=c/max(vec3(.02),1.-c);c=mix(vec3(lnm(c)),c,.55);
 float dn=smoothstep(0.02,-.12,d.y);c=mix(c*1.5,vec3(.17,.175,.18),dn);if(uDusk>.01)c=mix(c,mix(duskc(d)*mix(.8,1.15,lnm(c)),vec3(.105,.085,.085),dn),uDusk);return c*mix(1.,.028,smoothstep(.25,1.,uNight));}
// what a car mirrors in a street: the house walls up to the skyline that the open share of sky s implies, the sky above it
vec3 streetEnv(vec3 R,vec3 w,float s,float lod){float h=sqrt(clamp(1.-s,0.,.96)),a=atan(R.z,R.x)*4.;float k=smoothstep(h-.1,h+.05,R.y+.05*(vn(vec2(a*1.7,w.x*.05+w.z*.05))-.5));
 vec3 b=mix(vec3(.085,.082,.08),vec3(.235,.22,.2),vn(vec2(a*1.6+w.x*.08,w.z*.08+R.y*3.)))*(.7+.5*smoothstep(-.05,.5,R.y))*(.72+.56*vn(vec2(a*9.+w.x*.3,R.y*16.+w.z*.3)));b=mix(vec3(.11,.112,.118),b,smoothstep(-.12,.02,R.y))*mix(1.,.5,uDusk)*mix(1.,.05,uNight);return mix(b,envAt(R,lod),k);}
vec3 skyc(vec3 d){float h=max(d.y,0.),m=max(0.,dot(d,uSun));vec3 c=mix(vec3(.5,.67,.86),vec3(.05,.155,.47),pow(smoothstep(0.,.75,h),.52));vec2 q=d.xz/(h+.3);float k=smoothstep(.42,.78,vn(q*1.7+3.)*.6+vn(q*4.1)*.4)*smoothstep(.02,.25,h);c=mix(c,vec3(1.),k*.5);c+=vec3(1.,.86,.66)*(pow(m,6.)*.14+pow(m,60.)*.5);
 if(uDusk>.01)c=mix(c,mix(duskc(d),vec3(1.1,.55,.42),k*.45),uDusk);
 vec3 n=mix(vec3(.088,.068,.056),vec3(.011,.013,.022),pow(smoothstep(0.,.62,h),.6));return mix(c,n,smoothstep(.25,1.,uNight));}
// what a pane mirrors: the open sky where it can see it, the street and the buildings across where it cannot
vec3 mirror(vec3 R,vec3 w,float lod,float open_){vec3 s=skyc(vec3(R.x,abs(R.y)+.02,R.z));float hz=atan(R.z,R.x)*4.+floor(w.x*.011)*3.1+floor(w.z*.013)*1.7;float line=mix(.62,.02,open_)*(.35+.9*h1(floor(hz*2.3)));float blk=1.-smoothstep(line-.03,line+.03,R.y);vec3 city=envAt(vec3(R.x,-.04+R.y*.3,R.z),max(lod,3.))*.75+vec3(.05,.052,.055)*(1.-uNight);return mix(s,city,blk*(1.-.55*open_*step(R.y,0.)));}
vec3 mt(vec2 uv,float l){return texture(uMat,vec3(uv,l)).rgb;}
float bx(vec2 p,vec4 r,vec2 w){vec2 a=smoothstep(r.xy-w,r.xy+w,p)*(1.-smoothstep(r.zw-w,r.zw+w,p));return a.x*a.y;}
`;
// what sits behind a pane: a room, blinds or curtains, then the reflection on the glass
RS.glass = `
vec3 room(vec2 p,vec3 d,vec2 cell,vec2 id,float seed,float shop){
 vec3 sz=vec3(cell,shop>.5?7.:4.2);vec3 o=vec3(p,0.);vec3 inv=1./d;vec3 t=(step(vec3(0.),d)*sz-o)*inv;t.z=(sz.z)*inv.z;float m=min(t.x,min(t.y,t.z));vec3 q=o+d*m;
 float r=h2(id+seed*17.3),r2=h2(id*1.7+seed*5.1);vec3 wall=mix(vec3(.62,.58,.52),mix(vec3(.72,.7,.66),vec3(.58,.61,.62),step(.7,r2)),r);
 vec3 c;if(m==t.z){c=wall;float f=step(.25,fract(q.x*.9+r))*step(q.y,1.1+r*.6);c=mix(c,vec3(.2,.15,.12)+.2*h2(floor(q.xy*vec2(2.,3.))+id),f*.75);if(shop>.5){float sh=step(.12,fract(q.y*1.9));float a_=h2(floor(q.xy*vec2(5.,1.9))),b_=h2(floor(q.xy*vec2(5.,1.9))+3.);c=mix(c,mix(vec3(.55,.5,.43),vec3(.2,.2,.23),a_)*(.6+.7*b_)+vec3(.12,.02,-.04)*step(.86,b_),sh*.75*step(q.y,2.6));}}
 else if(m==t.y){c=d.y>0.?vec3(.8):vec3(.3,.25,.2);if(d.y>0.){float L=step(.35,fract(q.x*.55))*step(.6,fract(q.z*.45));c+=L*(shop>.5?3.5:2.2);}}else c=wall*.8;
 if(shop>.5){vec2 k=p+d.xy/max(.1,d.z)*.95;float ci=floor(k.x/.85);float a=h2(vec2(ci,id.x+seed*7.)),b=h2(vec2(ci+4.,id.x+seed*3.));vec2 e=vec2(fract(k.x/.85)-.5,k.y-.45);float body=(1.-smoothstep(-.06,.05,max(abs(e.x)-(.13+.1*a)*(1.-.35*smoothstep(.7,1.3,e.y)),e.y-(.5+b*1.))));float hd=0.;float on=max(body,hd)*step(.3,b)*step(0.,e.y);vec3 kc=mix(vec3(.08,.08,.1),mix(vec3(.5,.46,.4),mix(vec3(.24,.13,.1),vec3(.13,.16,.2),step(.5,fract(a*7.))),step(.45,fract(b*5.))),step(.3,fract(a*3.)));c=mix(c,kc,on*.8);q.z=mix(q.z,1.2,on);}
 float dep=exp(-q.z*(shop>.5?.12:.3));float lit=step(shop>.5?.12:1.-uFar,h2(id*2.3+seed*31.));

 vec3 day=c*(.055+.4*dep*(shop>.5?.75:.45));vec3 lamp=c*(shop>.5?vec3(1.,.9,.76):mix(vec3(1.,.66,.36),vec3(1.,.84,.62),step(.6,r)))*(shop>.5?.34:.5);
 return mix(day+lamp*lit*(shop>.5?.85:.16),c*.004+lamp*lit*(shop>.5?1.25:2.6+2.2*r2),uNight);}
vec3 pane(vec2 p,vec2 lp,vec2 cell,vec4 w,vec2 id,float seed,vec3 V3,vec3 Rw,vec3 tint,float refl,float kind,float shop,float px){
 vec3 d=normalize(vec3(-V3.xy,max(V3.z,.05)));vec3 c=room(lp,d,cell,id,seed,shop);
 if(shop<.5){float r=h2(id+seed*3.7),r5=h2(id*1.3+seed*9.),r6=h2(id*2.9+seed*4.);vec2 f=(lp-w.xy)/(w.zw-w.xy);float on=step(1.-uFar,h2(id*2.3+seed*31.));
  vec3 bc=r6<.45?vec3(.8,.78,.73):r6<.7?vec3(.74,.66,.53):r6<.85?vec3(.55,.56,.56):r6<.93?vec3(.42,.3,.2):vec3(.38,.44,.5);
  float sunny=max(0.,dot(normalize(vNw),uSun))*smoothstep(.45,.9,gSky);vec3 lay=vec3(.24+.3*sunny)*(1.-uNight)+vec3(.02)*uNight+vec3(1.,.66,.36)*((.6+.9*r6)*on*uNight);float cov=0.,sh_=1.,fade=1.-smoothstep(.02,.07,px);
  if(kind>.5){if(r>.5){cov=step(1.-(.1+.7*r5),f.y)*.94;sh_=1.-.16*step(.5,fract(lp.y*14.))*fade;bc=mix(bc,vec3(.74,.74,.71),.7);}}
  else if(r<.2){cov=0.;}
  else if(r<.46){float e=1.-(.12+.75*r5);cov=step(e,f.y)*.97;sh_=1.-.35*(1.-smoothstep(0.,.02,f.y-e));}
  else if(r<.66){float sl=fract(lp.y*20.);cov=mix(.72,mix(.35,1.,smoothstep(.2,.45,sl)),fade);sh_=mix(.85,.62+.5*sl,fade);cov*=step(r5<.5?0.:.8*(r5-.4),f.y);}
  else if(r<.88){float fo=sin(lp.x*46.+3.*sin(lp.x*9.+id.x))*.5+.5,op=.12+.3*r5;cov=step(min(f.x,1.-f.x),op-.03*sin(f.y*3.1+id.y))*.96;sh_=mix(.8,.55+.5*fo,fade);}
  else{float fo=sin(lp.x*38.+2.*sin(lp.x*7.+id.x))*.5+.5;cov=.72+.16*fo*fade;sh_=.8+.25*fo*fade;bc=vec3(.82,.81,.78);}
  c=mix(c,bc*lay*sh_,cov);
  if(kind<.5&&r6*r5>.3&&px<.06){float k=vn(vec2(lp.x*13.,id.x))*.3+vn(vec2(lp.x*31.,id.y))*.12;float y=(lp.y-w.y)*1.;c=mix(c,(r<.4?vec3(.05,.1,.035):vec3(.12,.1,.09))*(1.-.75*uNight),step(y,k-.06+.12*r5)*(1.-cov*.6)*.9);}}
 float F=refl+(1.-refl)*pow(1.-clamp(V3.z,0.,1.),4.5);vec3 ti=mix(vec3(max(tint.r,max(tint.g,tint.b))),tint,mix(.5,.2,uNight));return c*ti*(1.-F)+mix(envAt(Rw,px>.3?4.:px>.08?2.5:shop>.5?1.5:.6),mirror(Rw,vWp,2.,smoothstep(.3,.95,gSky)),smoothstep(6.,24.,vW.y))*F*mix(vec3(1.),tint*1.25,.45);}`;
RS.facadeFrag = `
 float D0=vD.x,Hh=vD.y;vec4 b0=vB0,b1=vB1,b2=vB2,b3=vB3,b4=vB4,b5=vB5;float kind=b0.x,mtl=b0.y,seed=b1.w;
 vec3 Nw=normalize(vNw);vec3 T=vec3(Nw.z,0.,-Nw.x);vec3 Vw=normalize(cameraPosition-vWp);if(dot(Vw,Nw)<0.){Nw=-Nw;}
 vec3 Vt=vec3(dot(Vw,T),Vw.y,max(dot(Vw,Nw),.06));vec3 St=vec3(dot(uSun,T),uSun.y,dot(uSun,Nw));vec2 sl=St.z>.02?St.xy/St.z:vec2(0.);
 vec2 p=vW.xy;float px=max(length(dFdx(p)),length(dFdy(p)));gSky=svf(vWp+Nw*3.,max(1.5,vW.y));
 vec3 wall=b1.rgb,trim=b2.rgb;float gf=b3.w,par=b2.w;vec2 nT=vec2(0.);float rough=.86,metal=0.;vec3 col;vec3 nW=Nw;bool gl=false;
 bool back=!gl_FrontFacing;
 float sc=mtl<.5?2.6:mtl<1.5?3.:mtl<2.5?3.6:mtl<3.5?4.:1.6;
 vec3 tx=mt(p/sc+seed*3.1,mtl<3.5?mtl:5.);float grim=vn(vec2(p.x*1.3+seed*9.,p.y*.11))*.5+vn(p*.23+seed*4.)*.5;
 col=wall*(tx.r/.64)*(.86+.24*grim);nT=(tx.gb-.5)*2.*(1.-smoothstep(.02,.12,px));if(mtl>3.5)rough=.42;
 if(kind>5.5){ // the open crown of Salesforce Tower: shelves, ribs and perforated panels
  float cw=b0.z,ch=b0.w;vec2 id=floor(p/vec2(cw,ch)),q=p-id*vec2(cw,ch);float w_=px*.7;float s0=1.-smoothstep(.26-w_,.26+w_,q.y),s1=1.-smoothstep(.07,.07+w_,abs(q.y-1.72)),rb=1.-smoothstep(.13,.13+w_,min(q.x,cw-q.x)),sb=1.-smoothstep(.05,.05+w_,abs(fract(q.x/cw*3.+.5)-.5)*cw/3.);
  vec2 h_=fract(p*3.2)-.5;float pf=mix(1.-smoothstep(.2,.3,length(h_)),.33,smoothstep(.06,.2,px));vec3 in_=mix(skyc(reflect(-Vw,Nw))*.22*(1.-uNight)+vec3(.02),wall*.3,.5);float low=step(q.y,1.7);float gls=(1.-low)*step(p.y,10.2);
  vec3 pan=mix(wall*.9,in_,pf*(low>.5?.55:.8));pan=mix(pan,vB6.rgb*.2,gls);float fr=max(max(s0,s1),max(rb,sb*.85));if(back)fr=.6;col=mix(pan,wall,fr);gEm+=mirror(reflect(-Vw,Nw),vWp,2.,1.)*.34*gls*(1.-fr);rough=.5;nT*=0.;gSky=1.;
  vec2 c_=floor(p/vec2(cw,ch*.5));float n_=vn(c_*vec2(.16,.3)+vec2(uT*.12,uT*.05)),m_=vn(c_*.11+7.-uT*.07);gEm+=uNight*mix(mix(vec3(.05,.16,.6),vec3(.75,.2,.5),smoothstep(.3,.7,n_)),vec3(1.,.72,.35),smoothstep(.55,.8,m_))*(.12+.75*n_)*step(p.y,40.);}
 else if(back||kind>3.5&&kind<4.5||D0<1.6&&b5.y<.5){if(D0<1.6||kind>3.5){col=mix(col,wall*.9,.3);col*=.9;}}
 else{
  bool gz=p.y<gf;float bw=gz?b5.w:b0.z,fh=b0.w;float n=max(1.,floor(D0/bw+.35));float cw=D0/n;float top=Hh-par;float nf=max(1.,floor((top-gf)/fh+.4));float ch=gz?gf:(top-gf)/nf;
  vec2 c0=vec2(p.x/cw,gz?p.y/gf:(p.y-gf)/ch);vec2 id=floor(c0);vec2 q=fract(c0)*vec2(cw,ch);if(p.y>top){id.y=99.;}
  vec4 w;float dp,sp=0.,shop=0.;float nl=max(1.,b3.z);
  if(gz){shop=b5.x;if(shop>.5){w=vec4(.28,.42,cw-.28,gf-1.05);dp=.42;nl=max(1.,floor(cw/1.7));}else{float a=min(1.25,cw*.3);w=vec4(cw*.5-a*.5-.1,1.25,cw*.5+a*.5+.1,min(gf-.5,3.3));dp=.3;}}
  else if(kind<.5){float ww=b3.x*cw,wh=b3.y*ch;float r=h2(vec2(id.x,seed*77.));if(b4.w>.5&&mod(id.x,3.)==1.)ww*=.62;w=vec4((cw-ww)*.5,ch*.24,(cw+ww)*.5,ch*.24+wh);dp=.24;}
  else if(kind<1.5){w=vec4(.045,.0,cw-.045,ch);dp=.07;sp=.27*ch;}
  else if(kind<2.5){float a=b3.x*cw;w=vec4((cw-a)*.5,b5.z,(cw+a)*.5,ch);dp=b5.z>0.?.5:.42;sp=(1.-b3.y)*ch;}
  else if(kind<3.5){w=vec4(0.,ch*(1.-b3.y)*.7,cw,ch*(1.-b3.y)*.7+b3.y*ch);dp=.1;}
  else{w=vec4(.35,1.15,cw-.35,ch-.35);dp=3.;}
  bool in_=p.y<=top&&id.y<90.;vec2 aa=vec2(px*.6);float far=smoothstep(.35,1.15,px*2.2/min(cw,ch)*1.6);
  bool arch=!gz&&kind<.5&&b4.y>.5&&id.y>nf-1.5;float O=in_?bx(q,w,aa):0.;
  if(arch){float R=(w.z-w.x)*.5;vec2 a=vec2(q.x-(w.x+w.z)*.5,q.y-(w.w-R));if(a.y>0.)O*=1.-smoothstep(R-px,R+px,length(a));}
  // trim around openings: sill, lintel, and the shadow they throw
  if(kind<.5&&in_&&!gz){vec4 si=vec4(w.x-.13,w.y-.17,w.z+.13,w.y);vec4 li=vec4(w.x-.09,w.w,w.z+.09,w.w+(b4.z>.5?.34:.2));float ts=max(bx(q,si,aa),arch?0.:bx(q,li,aa)*step(.01,b4.z));vec2 qs=q+sl*.1;float sh=max(bx(qs,si,aa),bx(qs,li,aa)*step(.01,b4.z))*(1.-ts);gSun*=1.-sh*.85*step(.02,St.z);
   col=mix(col,trim*(.86+.2*tx.r),ts*(1.-far*.5));col*=1.-.22*(1.-smoothstep(0.,1.1,w.y-.17-q.y))*step(q.y,w.y-.17)*bx(vec2(q.x,.5),vec4(w.x,0.,w.z,1.),vec2(.2))*(.4+.6*grim);nT*=1.-ts;}
  if(b5.z>.25&&in_&&!gz){float k=1.-smoothstep(.05,.05+px,abs(q.y-1.12));O*=1.-k*(1.-far*.6);}
  if(!gz&&in_&&par>0.&&nf>2.&&b4.z>.5){float k=1.-smoothstep(.0,px+.02,abs(p.y-(gf+ch*(nf-1.)))-.12);col=mix(col,trim,k*.8);}
  if(gz&&shop>.5){float r=h2(vec2(id.x+3.,seed*53.));vec3 pc=mix(b5.rgb*0.+trim*.8,vec3(.1,.11,.12),step(.55,r));vec3 fas=r<.2?vec3(.05,.12,.1):r<.36?vec3(.2,.03,.03):r<.5?vec3(.04,.07,.14):r<.62?vec3(.42,.3,.1):vec3(.06);float s0=bx(q,vec4(.12,gf-.98,cw-.12,gf-.3),aa);col=mix(mix(pc,wall*.9,.45)*(.85+.25*tx.r),fas,s0*(1.-b4.x));float bk=step(q.y,.42);col=mix(col,vec3(.13,.12,.12),bk*.7);}
  if(O>.004){
   vec2 q2=q-Vt.xy/Vt.z*dp;bool hit=q2.x>w.x&&q2.x<w.z&&q2.y>w.y&&q2.y<w.w;if(arch){float R=(w.z-w.x)*.5;vec2 a=vec2(q2.x-(w.x+w.z)*.5,q2.y-(w.w-R));if(a.y>0.&&length(a)>R)hit=false;}
   vec3 o;float orough=.86;vec3 on=Nw;float osun=1.;vec3 em=vec3(0.);
   if(!hit&&far<.9){float tx_=q2.x<w.x?(q.x-w.x)/max(1e-3,Vt.x/Vt.z):q2.x>w.z?(w.z-q.x)/max(1e-3,-Vt.x/Vt.z):1e3;float ty=q2.y<w.y?(q.y-w.y)/max(1e-3,Vt.y/Vt.z):q2.y>w.w?(w.w-q.y)/max(1e-3,-Vt.y/Vt.z):1e3;
     if(tx_<ty){on=q2.x<w.x?T:-T;}else on=q2.y<w.y?vec3(0,1,0):vec3(0,-1,0);o=(kind<.5?mix(wall,trim,on.y>.5?1.:.35):kind>4.5?wall:wall*.9)*.92;osun=1.;}
   else{ if(far>=.9)q2=clamp(q,w.xy,w.zw);
     vec2 qs=q2+sl*dp;osun=bx(qs,w,vec2(.03));
     if(kind>4.5&&!gz){vec3 d=normalize(vec3(-Vt.xy,Vt.z));float dz=2.;o=vec3(.035,.034,.032);float L=step(.8,fract(q2.x*.21+id.y*.3))*step(q2.y,ch-.5)*step(ch-.75,q2.y);em=vec3(1.,.93,.75)*(L*1.2+.012+uNight*.05);osun=0.;float cr=step(q2.y,1.5)*step(.35,h2(vec2(floor(q2.x/2.6)+id.x*7.,id.y)));o=mix(o,vec3(.05,.06,.07)+.12*h2(vec2(floor(q2.x/2.6),id.y+id.x)),cr);}
     else if(sp>0.&&q2.y<sp){o=kind<1.5?b4_glass(vB6.rgb)*.35:mix(vB6.rgb*.28,trim*.35,.4);orough=.35;em=kind<1.5?mirror(reflect(-Vw,Nw),vWp,2.5,gSky)*.16*vB6.rgb:vec3(0.);}
     else{ vec4 g=vec4(w.x,w.y+sp,w.z,w.w);float rf_=gz&&shop>.5?.045:vB6.w;float mw=(g.z-g.x)/nl;float fr=.055;float mx=abs(fract((q2.x-g.x)/mw+.5)-.5)*mw;float ed=min(min(q2.x-g.x,g.z-q2.x),min(q2.y-g.y,g.w-q2.y));float fm=1.-smoothstep(fr-px,fr+px,min(ed,mx*1.6));
      if(kind<.5&&!gz)fm=max(fm,1.-smoothstep(.03,.03+px,abs(q2.y-mix(g.y,g.w,.52))));if(gz&&shop>.5)fm=max(fm,1.-smoothstep(.035,.035+px,abs(q2.y-(g.w-.62))));fm*=1.-far*.7;
      vec3 wob=vec3(vn(vec2(id*3.1+seed)+q2*.6)-.5,vn(vec2(id*5.3+seed)+q2*.5)-.5,0.)*(kind<.5?.05:.022);vec3 Ng=normalize(Nw+T*wob.x+vec3(0,wob.y,0));vec3 R=reflect(-Vw,Ng);
      o=vec3(0.);em=pane(p,q2,vec2(cw,ch),g,id+vec2(floor((q2.x-g.x)/(mw*(kind>.5?2.:99.)))*13.,gz?50.:0.),seed,Vt,R,gz&&shop>.5?vec3(.9):vB6.rgb,rf_,kind,gz?shop:0.,px)*mix(.55,1.,clamp(gSky*1.6,0.,1.));orough=.06;
      vec3 fc=kind<.5?(gz?vec3(.06,.065,.07):mix(trim,vec3(.12,.13,.13),step(.6,h1(seed*7.)))):kind<1.5?vec3(.42,.44,.45):vec3(.16,.16,.16);o=mix(o,fc,fm);em*=1.-fm;orough=mix(orough,.5,fm);gl=fm<.5;}
   }
   float occ=mix(1.,.62,step(.2,dp))*1.;if(gl)occ=1.;
   col=mix(col,o*occ,O);rough=mix(rough,orough,O);gEm+=em*O;gSun=mix(gSun,osun,O);nT*=1.-O;if(O>.5)nW=on;gl=gl&&O>.5;
  }
  if(p.y>top&&b4.z>.5){float k=(p.y-top)/max(.1,par);col=mix(trim,wall,step(.8,k)*.4)*(.8+.25*tx.r);}
 }
 col*=mix(.72,1.,smoothstep(0.,1.6,vW.y));
 // pools of street light after dark
 if(uNight>.01)gEm+=col*lampAt(vWp+Nw*.6,Nw)*uNight;
 diffuseColor.rgb=col;`;
// how much lamp light falls after dark on the things that stand in the street
RS.LAMP = { car: .36, cg: .1, ct0: .4, ct1: .4, prop: .28, gate: .34, leaf2: .3, bark: .24, kerb: .5, solid: .34, folk: .3, cablecar: .22, bus: .26, bladerim: .3, wbrick: .32, track: .4 };
RS.inject = (m, o) => { // shared lighting changes: traced shadow term and baked sky visibility
  const B = THREE.ShaderChunk;
  m.onBeforeCompile = s => { Object.assign(s.uniforms, RS.U, o.u || {});
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;varying vec3 vNw;' + (o.vh || '')).replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (o.vb || '')).replace('#include <fog_vertex>', '#include <fog_vertex>\n{vec4 q_=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nq_=instanceMatrix*q_;\n#endif\nvWp=(modelMatrix*q_).xyz;}vec3 on_=objectNormal;\n#ifdef USE_INSTANCING\non_=mat3(instanceMatrix)*on_;\n#endif\nvNw=normalize(mat3(modelMatrix)*on_);' + (o.ve || ''));
    let f = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;varying vec3 vNw;' + RS.common + (o.fh || ''));
    f = f.replace('#include <color_fragment>', '#include <color_fragment>\n' + (o.fc || 'gSky=svf(vWp+normalize(vNw)*1.5,1.5+max(0.,vWp.y-0.)*0.);') + (RS.LAMP[o.k] ? `\n{vec3 ln_=normalize(vNw);gEm+=mix(vec3(lnm(diffuseColor.rgb)),diffuseColor.rgb,.8)/(1.+1.2*max(diffuseColor.r,diffuseColor.b))*lampAt(vWp,ln_)*${(RS.LAMP[o.k] * 2.2).toFixed(3)}*uNight;${o.k === 'car' ? 'gEm+=(lampAt(vWp,vec3(0.,1.,0.))+.03)*.16*uNight*smoothstep(.35,.95,reflect(normalize(vWp-cameraPosition),ln_).y);' : ''}}` : ''));
    f = f.replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + (o.fr || ''));
    if (o.fm) f = f.replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n' + o.fm);
    f = f.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + (o.fn || ''));
    if (o.fl) f = f.replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n' + o.fl);
    f = f.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=gEm;');
    f = f.replace('#include <lights_fragment_begin>', B.lights_fragment_begin.replace(/getShadow\( directionalShadowMap/g, 'gSun*mix(1.,mix(1.,smoothstep(.45,.85,gSky),smoothstep(130.,175.,distance(vWp,cameraPosition))),uDusk)*movers(vWp,normalize(vNw))*getShadow( directionalShadowMap'));
    f = f.replace('#include <lights_fragment_maps>', B.lights_fragment_maps + '\n#if defined( RE_IndirectDiffuse )\n float sk_=.2+gSky*.86;vec3 sw_=sk_*mix(vec3(1.1,1.,.88),vec3(1.),gSky);irradiance*=sw_;iblIrradiance*=sw_;\n#endif\n#if defined( RE_IndirectSpecular )\n radiance*=mix(.25,1.,gSky);\n#endif\n');
    if (o.hz) f = f.replace('#include <fog_fragment>', '#include <fog_fragment>\n{vec2 e_=max(abs(vec2(vWp.x-150.,-vWp.z-65.))-vec2(1430.,995.),0.);gl_FragColor.rgb=mix(gl_FragColor.rgb,fogColor,smoothstep(0.,300.,length(e_)));}');
    s.fragmentShader = f; m.userData.s = s; };
  m.customProgramCacheKey = () => o.k; return m;
};
RS.facade = () => RS.inject(new THREE.MeshStandardMaterial({ side: THREE.DoubleSide }), { k: 'fac',
  vh: 'attribute vec4 aW;attribute float aI;varying vec4 vW;flat varying vec2 vD;flat varying vec4 vB0,vB1,vB2,vB3,vB4,vB5,vB6;uniform highp sampler2D uB;uniform highp sampler2D uHide;',
  vb: 'vW=aW;vD=aW.zw;int r_=int(aI+.5);\n#define TB(k) texelFetch(uB,ivec2(k+7*(r_%4),r_/4),0)\nvB0=TB(0);vB1=TB(1);vB2=TB(2);vB3=TB(3);vB4=TB(4);vB5=TB(5);vB6=TB(6);float hh=texelFetch(uHide,ivec2(r_%128,r_/128),0).r;if(hh>900.)transformed=vec3(0.,-900.,0.);else if(hh>0.){float dz=max(0.,hh-transformed.y);transformed.y+=dz;vW.y+=dz;}else if(hh<-.5)transformed-=normal*.6;',
  fh: 'varying vec4 vW;flat varying vec2 vD;flat varying vec4 vB0,vB1,vB2,vB3,vB4,vB5,vB6;vec3 b4_glass(vec3 c){return c*.5;}float gR=.86;vec3 gN;' + RS.glass,
  fc: RS.facadeFrag + 'gR=rough;gN=normalize(nW+(gl?0.:1.)*(T*nT.x+vec3(0.,nT.y,0.))*.75);', fr: 'roughnessFactor=gR;', fn: 'normal=normalize((viewMatrix*vec4(gN,0.)).xyz);' });
