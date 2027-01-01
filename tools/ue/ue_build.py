# Builds the pilot block in Unreal. Run inside the editor of an empty project:
#   UnrealEditor SFPilot.uproject -ExecutePythonScript="ue_build.py <data folder> <stage>[,<stage>...]"
# stages: tex mat mesh folk level cams   (each can be run again; "all" runs them in order)
import unreal, sys, os, json, math, traceback
ARGS = [a for a in sys.argv[1:]]; DATA = ARGS[0] if ARGS else os.environ.get('SF_DATA', ''); STAGES = (ARGS[1] if len(ARGS) > 1 else os.environ.get('SF_STAGES', 'all')).split(',')
R = '/Game/SF'; EAL = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); ACT = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); SME = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
MP = unreal.MaterialProperty; log = lambda *a: unreal.log('SF ' + ' '.join(str(x) for x in a)); bad = lambda *a: unreal.log_error('SF ' + ' '.join(str(x) for x in a))
def sp(o, **k):
    for n, v in k.items():
        try: o.set_editor_property(n, v)
        except Exception as e: bad('property', type(o).__name__, n, e)
def load(p): return EAL.load_asset(p) if EAL.does_asset_exist(p) else None

# ---------------------------------------------------------------- textures
TEX = ['asphalt_02', 'aerial_asphalt_01', 'granular_concrete', 'dirty_concrete', 'brushed_concrete', 'concrete_floor_worn_02', 'factory_brick', 'white_stucco_02', 'painted_plaster_wall', 'tarred_gravel', 'bitumen', 'blue_metal_plate', 'painted_metal_shutter']
def task(f, dst, name=None):
    t = unreal.AssetImportTask(); sp(t, filename=f, destination_path=dst, automated=True, replace_existing=True, save=True)
    if name: t.set_editor_property('destination_name', name)
    return t
def tex():
    T = [task(f'{DATA}/tex/{n}_{k}.jpg', R + '/Tex', f'{n}_{k}') for n in TEX for k in ('diff', 'nor_dx', 'arm')]; AT.import_asset_tasks(T)
    for n in TEX:
        for k in ('diff', 'nor_dx', 'arm'):
            a = load(f'{R}/Tex/{n}_{k}')
            if not a: bad('no texture', n, k); continue
            if k == 'nor_dx': sp(a, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_NORMALMAP)
            if k == 'arm': sp(a, srgb=False, compression_settings=unreal.TextureCompressionSettings.TC_MASKS)
            EAL.save_loaded_asset(a)

# ---------------------------------------------------------------- materials: a few short HLSL bodies, all in world metres
LIB = '''
struct FN_{ float h1(float p){return frac(sin(p*127.1+3.7)*43758.5453);} float h2(float2 p){float3 q=frac(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return frac((q.x+q.y)*q.z);}
float vn(float2 p){float2 i=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(h2(i),h2(i+float2(1,0)),f.x),lerp(h2(i+float2(0,1)),h2(i+float2(1,1)),f.x),f.y);}
float fbm(float2 p){return vn(p)*.5+vn(p*2.03+7.1)*.27+vn(p*4.1+3.3)*.15+vn(p*8.3+1.7)*.08;}
float lum(float3 c){return dot(c,float3(.3,.59,.11));} float3 nm(float4 t){float2 a=t.xy*2-1;return float3(a,sqrt(saturate(1-dot(a,a))));}
// one surface without a visible repeat: two turned copies, mixed by slow noise
float4 two(Texture2D T,SamplerState S,float2 p,float s){float k=smoothstep(.35,.65,vn(p*.37+11.));float2 q=float2(p.x*.8-p.y*.6,p.x*.6+p.y*.8);return lerp(T.Sample(S,p/s),T.Sample(S,q/s+.37),k);}
float3 twoN(Texture2D T,SamplerState S,float2 p,float s){float k=smoothstep(.35,.65,vn(p*.37+11.));float2 q=float2(p.x*.8-p.y*.6,p.x*.6+p.y*.8);float3 a=nm(T.Sample(S,p/s)),b=nm(T.Sample(S,q/s+.37));b.xy=float2(b.x*.8+b.y*.6,-b.x*.6+b.y*.8);return normalize(lerp(a,b,k));} };
FN_ f;
'''
# the frame of a wall or floor from its world normal: T along, B up (Unreal axes, z up)
FRAME = 'float3 N_=normalize(N);if(dot(N_,V)<0)N_=-N_;float3 T_=abs(N_.z)>.9?float3(1,0,0):normalize(cross(float3(0,0,1),N_));float3 B_=cross(N_,T_);'
def expr(m, cls, x, y, **k):
    e = MEL.create_material_expression(m, cls, x, y); sp(e, **k); return e
def material(name, color, normal=None, rough='.8', metal='0', emis=None, mask=None, tex={}, sh=None, blend=None, extra=None, two=True, opacity=None, cc=None, sss=None):
    '''color, normal (world), rough, metal, emis, mask: HLSL bodies ending in return. Inputs: U0..U3 (uv sets), W (world metres), N (world normal), V (to the eye), CP (own colour of an instance), NIGHT; textures by name with sampler <name>Sampler'''
    p = f'{R}/Mat/{name}'
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    m = AT.create_asset(name, R + '/Mat', unreal.Material, unreal.MaterialFactoryNew()); sp(m, two_sided=two, tangent_space_normal=normal is None)
    if sh: sp(m, shading_model=sh)
    if blend: sp(m, blend_mode=blend)
    I = {}
    for i in range(4): I[f'U{i}'] = expr(m, unreal.MaterialExpressionTextureCoordinate, -1400, i * 120, coordinate_index=i)
    wp = expr(m, unreal.MaterialExpressionWorldPosition, -1700, 500)
    try: tr = expr(m, unreal.MaterialExpressionTruncateLWC, -1550, 500); MEL.connect_material_expressions(wp, '', tr, ''); I['W'] = tr
    except Exception as e: log('no TruncateLWC', e); I['W'] = wp
    I['N'] = expr(m, unreal.MaterialExpressionVertexNormalWS, -1400, 640); I['V'] = expr(m, unreal.MaterialExpressionCameraVectorWS, -1400, 760)
    cp = [expr(m, unreal.MaterialExpressionScalarParameter, -1700, 900 + i * 90, parameter_name=f'P{i}', default_value=1., use_custom_primitive_data=True, primitive_data_index=i) for i in range(3)]
    a = expr(m, unreal.MaterialExpressionAppendVector, -1500, 900); MEL.connect_material_expressions(cp[0], '', a, 'A'); MEL.connect_material_expressions(cp[1], '', a, 'B'); b = expr(m, unreal.MaterialExpressionAppendVector, -1400, 900); MEL.connect_material_expressions(a, '', b, 'A'); MEL.connect_material_expressions(cp[2], '', b, 'B'); I['CP'] = b
    col = load(R + '/Mat/MPC_City')
    if col: n_ = expr(m, unreal.MaterialExpressionCollectionParameter, -1400, 1100, collection=col, parameter_name='Night'); I['NIGHT'] = n_
    for k, (path, kind) in tex.items():
        t = load(path); st = {'n': unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, 'm': unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, 'c': unreal.MaterialSamplerType.SAMPLERTYPE_COLOR}[kind]
        I[k] = expr(m, unreal.MaterialExpressionTextureObjectParameter, -1400, 1250 + 200 * len(I), parameter_name=k, texture=t, sampler_type=st)
    def custom(code, typ, y):
        used = [k for k in I if k in code or k in FRAME and 'N_' in code]; src = code
        for k in tex: src = src.replace(f'S({k},', f'f.two({k},{k}Sampler,')
        body = LIB + (FRAME if 'N_' in code else '') + src
        c = expr(m, unreal.MaterialExpressionCustom, -700, y); L = []
        for k in used: q = unreal.CustomInput(); q.set_editor_property('input_name', k); L.append(q)
        sp(c, code=body, output_type=typ, inputs=L, description=name)
        for k in used: MEL.connect_material_expressions(I[k], '', c, k) or bad(name, 'cannot connect', k)
        return c
    F3, F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT1
    out = lambda c, pr: MEL.connect_material_property(c, '', pr) or bad(name, 'cannot connect', pr)
    out(custom(color, F3, 0), MP.MP_BASE_COLOR); out(custom(rough if 'return' in rough else f'return {rough};', F1, 300), MP.MP_ROUGHNESS)
    if metal != '0': out(custom(metal if 'return' in metal else f'return {metal};', F1, 450), MP.MP_METALLIC)
    if normal: out(custom(normal, F3, 600), MP.MP_NORMAL)
    if emis: out(custom(emis, F3, 800), MP.MP_EMISSIVE_COLOR)
    if mask: out(custom(mask, F1, 950), MP.MP_OPACITY_MASK)
    if opacity: out(custom(opacity, F1, 950), MP.MP_OPACITY)
    if cc: out(custom(f'return {cc[0]};', F1, 1100), MP.MP_CUSTOM_DATA0); out(custom(f'return {cc[1]};', F1, 1200), MP.MP_CUSTOM_DATA1)
    if sss: out(custom(sss, F3, 1100), MP.MP_SUBSURFACE_COLOR)
    if extra: extra(m)
    MEL.recompile_material(m); EAL.save_loaded_asset(m); return m
def T(n, k='diff'): return (f'{R}/Tex/{n}_{k}', {'diff': 'c', 'nor_dx': 'n', 'arm': 'm'}[k])
# slow dirt on anything upright: streaks that run down, splash near the foot is not known here
DIRT = 'float st=f.vn(float2(U0.x*6.3,U0.y*.22+3.))*.45+f.vn(float2(U0.x*1.1,U0.y*.5))*.2+f.vn(U0*.31)*.35;float w1=f.vn(float2(U0.x*11.,U0.y*.35+8.)),w2=f.vn(U0*float2(.9,1.3)+20.);float dirt=(1.-.22*smoothstep(.42,.9,st));float3 tint=lerp(float3(1,1,1),float3(.72,.7,.66),smoothstep(.58,.95,w1)*smoothstep(.35,.8,w2)*.8);'
C = 'float3 c=float3(U1.x,U1.y,U2.x);float ao=saturate(U2.y);'
def front(layer, t, s, mean, amt, rough, nk=.8, metal='0', body='', nbody=''):
    tx = {'D': T(t), 'NO': T(t, 'nor_dx'), 'AR': T(t, 'arm')}
    material('M_' + layer, C + DIRT + f'float3 d=S(D,U0,{s}).rgb;float g=f.lum(d)/{mean};{body}c*=lerp(1.,g,{amt});c*=dirt*tint*lerp(.55,1.,ao);return saturate(c);',
        f'float3 n=f.twoN(NO,NOSampler,U0,{s});n.xy*={nk};{nbody}return normalize(T_*n.x+B_*n.y+N_*n.z);', f'float a=S(AR,U0,{s}).g;return saturate({rough}+(a-.6)*.5+.1*f.vn(U0*.8));', metal, tex=tx)
def mats():
    if not load(R + '/Mat/MPC_City'):
        c = AT.create_asset('MPC_City', R + '/Mat', unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); q = unreal.CollectionScalarParameter(); q.set_editor_property('parameter_name', 'Night'); q.set_editor_property('default_value', 0.); sp(c, scalar_parameters=[q]); EAL.save_loaded_asset(c)
    A = {'A': T('asphalt_02'), 'AN': T('asphalt_02', 'nor_dx'), 'AA': T('aerial_asphalt_01')}
    # roadway: worn asphalt, long tone changes, patches, oil in the lanes, sealed cracks
    ROAD = 'float2 p=U0;float3 a=S(A,p,3.).rgb;float3 ae=AA.Sample(AASampler,p/23.+.3).rgb;float m=f.lum(ae)/.126;float big=f.fbm(p*.045),mid=f.fbm(p*.33+4.);float3 c=a*lerp(1.,m,.7)*(.72+.75*big);c*=.86+.3*mid;float2 q=float2(p.x*.987+p.y*.158,-p.x*.158+p.y*.987);float2 pc=q/float2(5.3,2.9);float2 id=floor(pc);float on=step(.84,f.h2(id));float2 e=abs(frac(pc)-.5)*float2(5.3,2.9);float in_=on*step(e.x,1.9*(.5+.5*f.h2(id+3)))*step(e.y,1.1*(.5+.5*f.h2(id+9)));'
    material('M_ROAD', ROAD + 'c=lerp(c,c*.62,in_);float oil=smoothstep(.62,.9,f.fbm(p*.9+30.))*smoothstep(.4,.7,f.vn(p*.21));c*=1.-.5*oil;float sp_=smoothstep(.985,.995,f.h2(floor(p*9.)));c=lerp(c,c*.4,sp_*.5);return c*1.15;', 'float3 n=f.twoN(AN,ANSampler,U0,3.);n.xy*=.9;return normalize(float3(n.x,-n.y,0)+N_*n.z);', ROAD + 'float oil=smoothstep(.62,.9,f.fbm(p*.9+30.))*smoothstep(.4,.7,f.vn(p*.21));return saturate(.86-.34*oil-.15*in_-.12*mid);', tex=A)
    W = {'A': T('granular_concrete'), 'AN': T('granular_concrete', 'nor_dx'), 'D': T('dirty_concrete'), 'B': T('brushed_concrete')}
    # sidewalk: poured concrete scored every 0.9 m along the street grid of Nob Hill, slabs of different age, gum, stains, dirt in the joints
    WALK = 'float2 p=U0;float2 q=float2(p.x*.987+p.y*.158,-p.x*.158+p.y*.987);float2 j=q/.914;float2 id=floor(j);float2 e=(.5-abs(frac(j)-.5))*.914;float jn=1.-smoothstep(.003,.011,min(e.x,e.y));float2 sid=floor(q/float2(3.656,1.828));float age=f.h2(sid+5.),til=f.h2(id);'
    material('M_WALK', WALK + 'float3 a=S(A,p,2.4).rgb/float3(.156,.135,.100)*float3(.245,.232,.212);float3 d=S(D,p,3.).rgb/float3(.257,.235,.193);float3 b=S(B,p,2.5).rgb/float3(.147,.125,.097);float3 c=a*lerp(float3(1,1,1),d,.45*f.vn(p*.4+2.))*lerp(float3(1,1,1),b,.35);c*=.74+.42*age+.1*til;c*=.8+.35*f.fbm(p*.5);float gum=0;for(int i=0;i<2;i++){float2 g=p*(3.1+i*1.7)+i*9.;float2 gi=floor(g);float2 o=float2(f.h2(gi),f.h2(gi+4.))*.6+.2;gum=max(gum,step(.72,f.h2(gi+7.))*(1.-smoothstep(.05,.075,length(frac(g)-o))));}c*=1.-.55*gum;float st=smoothstep(.6,.85,f.fbm(p*.8+50.));c*=1.-.38*st;c*=1.-.62*jn;c*=1.-.25*smoothstep(.06,0.,min(e.x,e.y))*f.vn(p*3.);return c;', WALK + 'float3 n=f.twoN(AN,ANSampler,U0,2.4);n.xy*=.7;float2 s_=sign(frac(j)-.5);float2 k=(1.-smoothstep(.002,.012,e))*s_;n.xy+=float2(k.x*.987-k.y*.158,k.x*.158+k.y*.987)*.5;return normalize(float3(n.x,-n.y,0)+N_*n.z);', WALK + 'float st=smoothstep(.6,.85,f.fbm(p*.8+50.));return .86-.2*st;', tex=W)
    material('M_LOT', 'float2 p=U0;float3 a=S(A,p,2.4).rgb/float3(.156,.135,.1)*float3(.17,.165,.15);float3 d=S(D,p,3.).rgb/float3(.257,.235,.193);return a*lerp(float3(1,1,1),d,.6)*(.6+.7*f.fbm(p*.2));', 'float3 n=f.twoN(AN,ANSampler,U0,2.4);return normalize(float3(n.x,-n.y,0)+N_*n.z);', '.9', tex=W)
    material('M_KERB', C + 'float2 p=W.xy*.01;float3 a=S(A,p,2.4).rgb/float3(.156,.135,.1);float3 d=S(D,p+W.z*.01,2.).rgb/float3(.257,.235,.193);c*=lerp(float3(1,1,1),a,.7)*lerp(float3(1,1,1),d,.6);float ch=smoothstep(.55,.8,f.fbm(p*5.));c=lerp(c,float3(.2,.19,.175),ch*.6);return c*.85;', None, '.8', tex=W)
    PAINT = 'float2 p=U0;float w=f.fbm(p*2.3)*.6+f.vn(p*19.)*.4;float a=f.lum(S(A,p,3.).rgb)/.1;float wear=smoothstep(.28,.55,w*.8+a*.18-.25*U2.x);'
    material('M_PAINT', PAINT + 'float ye=step(.5,U1.x)*step(U1.y,.5);float3 c=lerp(float3(.55,.55,.53),float3(.62,.36,.05),ye);return c*(.7+.4*w);', None, '.7', mask=PAINT + 'return wear;', blend=unreal.BlendMode.BLEND_MASKED, tex={'A': T('asphalt_02')})
    TR = 'float kd=step(2.,U0.y),y=U0.y-4.*kd,a=abs(y);float rail=smoothstep(.503,.507,a)*(1.-smoothstep(.563,.567,a));float slot=(1.-smoothstep(.009,.012,a))*(1.-kd);float gr=smoothstep(.462,.466,a)*(1.-smoothstep(.5,.505,a));float pl=(1.-smoothstep(.098,.102,a))*(1.-kd);'
    material('M_TRACK', TR + 'float2 p=U0;float3 c=S(A,p,2.4).rgb/float3(.156,.135,.1)*float3(.15,.143,.132)*(.7+.5*f.fbm(p*.7));c=lerp(c,float3(.16,.15,.14),pl);c=lerp(c,float3(.34,.33,.32),rail);return lerp(c,float3(.006,.006,.006),max(slot,gr));', None, TR + 'return lerp(.85,.3,max(rail,pl*.6));', TR + 'return max(rail,pl*.7);', tex=W)
    # walls
    front('F_BRICK', 'factory_brick', 1.5, .177, .85, .8, 1.); front('F_SOLDIER', 'factory_brick', 1.5, .177, .6, .8); front('F_STUCCO', 'white_stucco_02', 1.8, .427, .9, .85); front('F_STONE', 'concrete_floor_worn_02', 2.2, .157, .55, .75, .6); front('F_CONCRETE', 'brushed_concrete', 2.5, .127, .8, .8, .7); front('F_CONC4', 'brushed_concrete', 2.5, .127, .8, .8, .7); front('F_GRANITE', 'granular_concrete', 1.1, .137, .9, .35, .25)
    front('F_TILE', 'white_stucco_02', 1.8, .427, .2, .12, .1, body='float2 tl=U0/.102;float2 ti=floor(tl);float2 te=abs(frac(tl)-.5);float go=smoothstep(.465,.485,max(te.x,te.y));c*=.85+.3*f.h2(ti);c=lerp(c,float3(.3,.29,.27),go*.8);')
    front('F_WOOD', 'painted_plaster_wall', 2., .382, .5, .6, .4, body='float y_=frac(U0.y/.115);c*=.95+.07*f.h1(floor(U0.y/.115));c*=1.-.55*(1.-smoothstep(.02,.1,min(y_,1.-y_)));', nbody='float y_=frac(U0.y/.115);n.y-=.45*(1.-smoothstep(0.,.18,y_));')
    front('F_PAINT', 'painted_plaster_wall', 2., .382, .55, .55, .5); front('F_METAL', 'blue_metal_plate', 2.5, .046, .25, .42, .5, '.65'); front('F_ROLL', 'painted_metal_shutter', 2., .231, .9, .45, 1., '.4'); front('F_FABRIC', 'painted_plaster_wall', .6, .382, .3, .95, .3); front('F_GLASSD', 'blue_metal_plate', 2.5, .046, .1, .06, .05); front('F_SOLAR', 'blue_metal_plate', 2.5, .046, .1, .12, .05)
    material('M_F_LEAF', C + 'return c*(.55+.9*f.vn(W.xy*.23+W.z*.19));', None, '.7', sh=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, sss=C + 'return c*.6;')
    # a window: a room with depth behind it, curtains or blinds, then the glass itself
    ROOM = C + FRAME.replace('N_', 'NN').replace('T_', 'TT').replace('B_', 'BB') + 'float3 d=normalize(-float3(dot(V,TT),dot(V,BB),max(dot(V,NN),.08)));d.z=-abs(d.z);float rn=U2.x;float3 sz=float3(max(c.x,.3)+.9,max(c.y,.3)+1.1,SHOP?7.:4.);float3 o=float3(U0.x+.45,U0.y+(SHOP?.1:.7),0);float3 iv=1./float3(d.x,d.y,-d.z);float3 dd=float3(d.xy,-d.z);float3 t=(step(0.,dd)*sz-o)*iv;t.z=sz.z*iv.z;float m=min(t.x,min(t.y,t.z));float3 q=o+dd*m;float r2=f.h1(rn*91.);float3 wall=lerp(float3(.5,.46,.4),lerp(float3(.58,.56,.52),float3(.3,.37,.42),step(.7,r2)),rn);float3 r_=wall;if(m==t.z){float sh=step(.25,frac(q.x*.9+rn))*step(q.y,1.1+rn*.6);r_=lerp(r_,float3(.12,.09,.07)+.15*f.h2(floor(q.xy*float2(2.,3.))+rn*50.),sh*.8);}else if(m==t.y){r_=dd.y>0?float3(.65,.65,.65):float3(.2,.15,.11);}else r_*=.8;float dep=exp(-q.z*(SHOP?.14:.34));'
    for nm, shop in (('G_PANE', 'false'), ('G_SHOP', 'true'), ('G_ROOM', 'true')):
        rm = ROOM.replace('SHOP', shop); cur = '' if shop == 'true' else 'float2 uv=U0/max(float2(c.x,c.y),.05);float bl=step(.42,r2)*(.15+.8*f.h1(rn*33.+2.));float3 bc=lerp(float3(.62,.6,.54),float3(.45,.45,.43),step(.8,r2));float cu=step(1.-bl,uv.y);if(r2<.3)cu=max(cu,(step(uv.x,.2)+step(.8,uv.x))*.95);'
        material('M_' + nm, rm + cur + ('return lerp(r_*dep*.35,bc*.8,cu);' if cur else 'return r_*dep*.3;'), 'float2 w=(float2(f.vn(U0*.9+U2.x*40.),f.vn(U0*.7+U2.x*90.+5.))-.5)*.035;return normalize(N_+T_*w.x+B_*w.y);' if shop == 'false' else None, '.045', emis=rm + ('float lit=step(.55,f.h1(rn*17.));return r_*dep*lerp(float3(1.,.72,.42),float3(1.,.92,.78),step(.6,rn))*(lit*NIGHT*9.+.02);' if shop == 'false' else 'return r_*dep*float3(1.,.88,.72)*(.5+NIGHT*9.);'), extra=lambda m: spec(m, 1.))
    material('M_G_CLEAR', 'return float3(.02,.02,.02);', None, '.03', opacity='float fr=.06+.94*pow(1.-saturate(abs(dot(normalize(N),V))),5.);return saturate(fr+.05);', blend=unreal.BlendMode.BLEND_TRANSLUCENT, extra=lambda m: sp(m, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, screen_space_reflections=True))
    material('M_EMIT', 'return float3(.5,.5,.5);', None, '.5', emis=C + 'return c*(.6+NIGHT*14.);'); material('M_SIGNAL', 'return float3(.02,.02,.02);', None, '.4', emis=C + 'return c*(9.+NIGHT*10.);')
    white = '/Engine/EngineResources/WhiteSquareTexture'; material('M_SIGN', 'return D.Sample(DSampler,U0).rgb*.9*(.9+.14*f.vn(W.xy*.03+W.z*.03));', None, '.5', emis='return D.Sample(DSampler,U0).rgb*(NIGHT*2.);', mask='return D.Sample(DSampler,U0).a;', blend=unreal.BlendMode.BLEND_MASKED, tex={'D': (white, 'c')})
    material('M_PROP', C + 'return c*(.72+.35*f.fbm(W.xy*.05+W.z*.04));', None, 'return .45+.3*f.fbm(W.xy*.05+W.z*.04);', '.1'); material('M_GLOBE', C + 'return c*.9;', None, '.35', emis=C + 'return c*NIGHT*25.;')
    RG = {'A': T('tarred_gravel'), 'AN': T('tarred_gravel', 'nor_dx'), 'B': T('bitumen'), 'D': T('dirty_concrete')}
    material('M_ROOF', C + 'float3 a=S(A,U0,2.2).rgb/float3(.048,.042,.033);float3 d=S(D,U0*.5,3.).rgb/float3(.257,.235,.193);c*=lerp(float3(1,1,1),a,.5)*lerp(float3(1,1,1),d,.45);float pd=smoothstep(.6,.8,f.fbm(U0*.23+9.));return c*(1.-.3*pd)*(.8+.3*f.fbm(U0*.6));', 'float3 n=f.twoN(AN,ANSampler,U0,2.2);n.xy*=.7;return normalize(T_*n.x+B_*n.y+N_*n.z);', C + 'float pd=smoothstep(.6,.8,f.fbm(U0*.23+9.));return .88-.3*pd;', tex=RG)
    material('M_EQUIP', C + 'return c*(.7+.4*f.fbm(W.xy*.011+W.z*.02));', None, 'return .4+.35*f.fbm(W.xy*.02+W.z*.02);', '.3')
    WN = C + 'float bw=max(U3.x,1.),fh=max(U3.y,2.5);float2 q=float2(frac(U0.x/bw)*bw,frac(U0.y/fh)*fh);float2 id=float2(floor(U0.x/bw),floor(U0.y/fh));float2 lo=float2(bw*.28,fh*.28),hi=float2(bw*.72,fh*.8);float g=step(lo.x,q.x)*step(q.x,hi.x)*step(lo.y,q.y)*step(q.y,hi.y)*step(3.5,U0.y);'
    material('M_WALL', WN + DIRT + 'float3 d=S(D,U0,1.8).rgb/float3(.432,.427,.409);c*=lerp(float3(1,1,1),d,.7)*dirt*tint;return lerp(c,float3(.03,.035,.04)+.18*step(.6,f.h2(id)),g);', None, WN + 'return lerp(.85,.06,g);', emis=WN + 'return g*step(.62,f.h2(id+9.))*float3(1.,.75,.45)*NIGHT*5.;', tex={'D': T('white_stucco_02')})
    # cars, trees, people
    CC = unreal.MaterialShadingModel.MSM_CLEAR_COAT; material('C_BODY', C + 'c*=CP;float du=f.fbm(W.xy*.013+W.z*.011);return lerp(c,float3(.24,.22,.19),.10*du);', None, 'return .32+.2*f.fbm(W.xy*.013);', '.25', sh=CC, cc=('1.', '.06')); material('C_GLASS', 'return float3(.006,.007,.008);', None, '.03', extra=lambda m: spec(m, 1.))
    material('C_TRIM', C + 'return c*.8;', None, 'return .45;', '.25', emis=C + 'float h=step(.655,U2.x)*step(U2.x,.665),r=step(.3,U1.x)*step(U1.y,.05);return h*float3(1.,.95,.85)*(.3+NIGHT*40.)+r*float3(1.,.04,.02)*(.25+NIGHT*6.);')
    FO = unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE; material('T_LEAF', 'float4 t=D.Sample(DSampler,U0);return t.rgb*CP*.85;', None, '.62', mask='return D.Sample(DSampler,U0).a;', blend=unreal.BlendMode.BLEND_MASKED, sh=FO, sss='float4 t=D.Sample(DSampler,U0);return t.rgb*CP*float3(.75,.95,.35);', tex={'D': (white, 'c')}); material('T_BARK', 'return D.Sample(DSampler,U0).rgb*float3(.6,.54,.46);', None, '.95', tex={'D': (white, 'c')})
    material('H_PERSON', 'return D.Sample(DSampler,U0).rgb*.92;', None, 'float3 t=D.Sample(DSampler,U0).rgb;return .72;', mask='return D.Sample(DSampler,U0).a;', blend=unreal.BlendMode.BLEND_MASKED, tex={'D': (white, 'c')}, extra=lambda m: sp(m, used_with_skeletal_mesh=True))
def spec(m, v): e = expr(m, unreal.MaterialExpressionConstant, -300, 200, r=v); MEL.connect_material_property(e, '', MP.MP_SPECULAR)

# ---------------------------------------------------------------- meshes
SLOT = {'E_ROAD': 'M_ROAD', 'E_WALK': 'M_WALK', 'E_LOT': 'M_LOT', 'E_KERB': 'M_KERB', 'E_PAINT': 'M_PAINT', 'E_TRACK': 'M_TRACK', 'EMIT': 'M_EMIT', 'L_SIGNAL': 'M_SIGNAL', 'P_GLOBE': 'M_GLOBE', 'P_SOLID': 'M_PROP', 'P_PROP': 'M_PROP', 'P_CABLECAR': 'M_PROP', 'B_WALL': 'M_WALL', 'G_PANE': 'M_G_PANE', 'G_SHOP': 'M_G_SHOP', 'G_ROOM': 'M_G_ROOM', 'G_CLEAR': 'M_G_CLEAR', 'C_BODY': 'C_BODY', 'C_GLASS': 'C_GLASS', 'C_TRIM': 'C_TRIM'}
MADE = {}
def instance(parent, name, tex):
    k = (parent, name)
    if k in MADE: return MADE[k]
    p = f'{R}/Mat/Inst/{name}'; i = load(p) or AT.create_asset(name, R + '/Mat/Inst', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(i, load(f'{R}/Mat/{parent}'))
    if tex: MEL.set_material_instance_texture_parameter_value(i, 'D', tex)
    else: bad('no picture for', name)
    EAL.save_loaded_asset(i); MADE[k] = i; return i
def find(folder, name, cls):
    for a in EAL.list_assets(folder, True, False):
        if a.split('/')[-1].split('.')[-1].lower() == name.lower():
            o = EAL.load_asset(a)
            if isinstance(o, cls): return o
def matfor(slot, folder):
    s = str(slot)
    if s in SLOT: return load(f'{R}/Mat/{SLOT[s]}')
    if s.startswith('F_'): return load(f'{R}/Mat/M_{s}')
    if s.startswith('R_'): return load(f'{R}/Mat/' + ('M_ROOF' if int(s[2:]) < 9 else 'M_EQUIP'))
    if s.startswith(('S_', 'L_')): return instance('M_SIGN', 'MI_' + s, find(folder, s, unreal.Texture2D))
    if s.startswith(('T_LEAF2_', 'T_PALM_')): return instance('T_LEAF', 'MI_' + s, find(folder, s.split('_', 2)[2], unreal.Texture2D))
    if s.startswith('T_BARK_'): return instance('T_BARK', 'MI_' + s, find(folder, s.split('_', 2)[2], unreal.Texture2D))
def meshes(only=None):
    for f in only or ['ground', 'fronts', 'street', 'walls', 'far', 'kinds']:
        fo = f'{R}/Mesh/{f}'; AT.import_asset_tasks([task(f'{DATA}/{f}.glb', fo)]); L = [EAL.load_asset(a) for a in EAL.list_assets(fo, True, False)]; L = [m for m in L if isinstance(m, unreal.StaticMesh)]; log(f, len(L), 'meshes')
        with unreal.ScopedSlowTask(len(L), f) as st:
            for m in L:
                st.enter_progress_frame(1)
                try:
                    slots = [str(q.get_editor_property('material_slot_name')) for q in m.get_editor_property('static_materials')]
                    for i, s in enumerate(slots):
                        q = matfor(s, fo); m.set_material(i, q) if q else bad('no material for', s, 'in', m.get_name())
                    b = SME.get_lod_build_settings(m, 0); sp(b, recompute_normals=False, recompute_tangents=True, generate_lightmap_u_vs=False, use_full_precision_u_vs=True); SME.set_lod_build_settings(m, 0, b)
                    clear = any(s in ('G_CLEAR',) for s in slots); ns = m.get_editor_property('nanite_settings'); sp(ns, enabled=True, fallback_percent_triangles=1., fallback_relative_error=0.); SME.set_nanite_settings(m, ns, True); EAL.save_loaded_asset(m)
                except Exception as e: bad(m.get_name(), e)
def folk():
    for f in sorted(x for x in os.listdir(DATA) if x.startswith('person_')):
        n = f[:-4]; fo = f'{R}/Folk/{n}'; AT.import_asset_tasks([task(f'{DATA}/{f}', fo)]); sk = [EAL.load_asset(a) for a in EAL.list_assets(fo, True, False)]; tx = next((a for a in sk if isinstance(a, unreal.Texture2D)), None)
        for m in sk:
            if isinstance(m, unreal.SkeletalMesh):
                M = m.get_editor_property('materials')
                for q in M: q.set_editor_property('material_interface', instance('H_PERSON', 'MI_' + n, tx))
                sp(m, materials=M); EAL.save_loaded_asset(m)
        log(n, [type(a).__name__ + ':' + a.get_name() for a in sk])

# ---------------------------------------------------------------- the level
def spawn(cls, label, loc=(0, 0, 0), rot=(0, 0, 0), folder='Light'):
    a = ACT.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2])); a.set_actor_label(label); a.set_folder_path(folder); return a
def comp(a, cls): return a.get_component_by_class(cls)
def level():
    p = R + '/Maps/CaliforniaHyde'
    if EAL.does_asset_exist(p): LES.new_level('/Game/SF/Maps/Scratch'); EAL.delete_asset(p)
    LES.new_level(p); D = json.load(open(f'{DATA}/places.json'))
    for f in ('ground', 'fronts', 'street', 'walls', 'far'):
        for a in EAL.list_assets(f'{R}/Mesh/{f}', True, False):
            m = EAL.load_asset(a)
            if isinstance(m, unreal.StaticMesh): q = ACT.spawn_actor_from_object(m, unreal.Vector(0, 0, 0)); q.set_actor_label(m.get_name()); q.set_folder_path(f.capitalize())
    K = {m.get_name().lower(): m for m in (EAL.load_asset(a) for a in EAL.list_assets(R + '/Mesh/kinds', True, False)) if isinstance(m, unreal.StaticMesh)}; miss = set()
    for i, q in enumerate(D['places']):
        m = K.get('k_' + q[0].lower())
        if not m: miss.add(q[0]); continue
        e = q[1:17]; ax = lambda c: unreal.Vector(e[c], e[c + 2], e[c + 1]) # glTF x,y,z (y up, z south) is Unreal x,z,y
        X, Yg, Zg = ax(0), ax(4), ax(8); mtx = unreal.Matrix(unreal.Plane(X.x, X.y, X.z, 0), unreal.Plane(Zg.x, Zg.y, Zg.z, 0), unreal.Plane(Yg.x, Yg.y, Yg.z, 0), unreal.Plane(e[12] * 100, e[14] * 100, e[13] * 100, 1))
        a = ACT.spawn_actor_from_object(m, unreal.Vector(0, 0, 0)); a.set_actor_transform(mtx.transform() if hasattr(mtx, 'transform') else unreal.MathLibrary.conv_matrix_to_transform(mtx), False, False); a.set_actor_label(f'{q[0]}_{i}'); a.set_folder_path('Trees' if q[0].startswith('b0') else 'Cars')
        for j in range(3): a.static_mesh_component.set_default_custom_primitive_data_float(j, float(q[17 + j]))
    if miss: bad('no model for', miss)
    light(); LES.save_current_level()
SUN = dict(day=(-27., -38.), dusk=(-1.5, -18.), night=(-60., 120.)) # pitch, and the way the light travels
def light():
    s = spawn(unreal.DirectionalLight, 'Sun', rot=(0, *SUN['day'])); c = comp(s, unreal.DirectionalLightComponent); sp(c, mobility=unreal.ComponentMobility.MOVABLE, intensity=95000., use_temperature=True, temperature=5400., atmosphere_sun_light=True, light_source_angle=.55, cast_cloud_shadows=True, indirect_lighting_intensity=1., volumetric_scattering_intensity=1.)
    spawn(unreal.SkyAtmosphere, 'Sky'); k = spawn(unreal.SkyLight, 'Skylight'); sp(comp(k, unreal.SkyLightComponent), mobility=unreal.ComponentMobility.MOVABLE, real_time_capture=True, intensity=1.)
    try: spawn(unreal.VolumetricCloud, 'Clouds')
    except Exception as e: bad('clouds', e)
    g = spawn(unreal.ExponentialHeightFog, 'Haze', loc=(0, 0, 3000)); sp(comp(g, unreal.ExponentialHeightFogComponent), fog_density=.012, fog_height_falloff=.08, enable_volumetric_fog=True, volumetric_fog_scattering_distribution=.55, volumetric_fog_extinction_scale=1.)
    v = spawn(unreal.PostProcessVolume, 'Look'); sp(v, unbound=True); S = v.get_editor_property('settings'); M = lambda **k: [sp(S, **{'override_' + n: True, n: x}) for n, x in k.items()]
    M(dynamic_global_illumination_method=unreal.DynamicGlobalIlluminationMethod.LUMEN, reflection_method=unreal.ReflectionMethod.LUMEN, lumen_scene_lighting_quality=2., lumen_scene_detail=2., lumen_final_gather_quality=2., lumen_reflection_quality=2., lumen_max_trace_distance=40000., auto_exposure_method=unreal.AutoExposureMethod.AEM_HISTOGRAM, auto_exposure_min_brightness=10., auto_exposure_max_brightness=15., auto_exposure_bias=.6, local_exposure_highlight_contrast_scale=.8, local_exposure_shadow_contrast_scale=.85, bloom_intensity=.5, vignette_intensity=.35, scene_fringe_intensity=.15, film_grain_intensity=.12, white_temp=6300., color_saturation=unreal.Vector4(.94, .94, .94, 1.), color_contrast=unreal.Vector4(1.06, 1.06, 1.06, 1.), motion_blur_amount=.35)
    sp(v, settings=S)
def cams():
    LES.load_level(R + '/Maps/CaliforniaHyde'); D = json.load(open(f'{DATA}/cams.json'))
    for a in ACT.get_all_level_actors():
        if isinstance(a, unreal.CineCameraActor): ACT.destroy_actor(a)
    for n, x, y, z, yaw, pitch, vf in D: # x east, y north, z up in metres from the origin; yaw 0 north, counter-clockwise, radians
        a = spawn(unreal.CineCameraActor, 'Cam_' + n, (x * 100, -y * 100, z * 100), (0, math.degrees(pitch), math.degrees(math.atan2(-math.cos(yaw), -math.sin(yaw)))), 'Cameras'); c = a.get_cine_camera_component(); fb = c.get_editor_property('filmback'); sp(fb, sensor_width=36., sensor_height=20.25); sp(c, filmback=fb, current_focal_length=20.25 / 2 / math.tan(math.radians(vf) / 2), current_aperture=8.); fs = c.get_editor_property('focus_settings'); sp(fs, focus_method=unreal.CameraFocusMethod.DISABLE); sp(c, focus_settings=fs)
    LES.save_current_level()
ALL = dict(tex=tex, mat=mats, mesh=meshes, folk=folk, level=level, cams=cams)
for s in (ALL if STAGES == ['all'] else STAGES):
    log('stage', s)
    try: ALL[s.split(':')[0]](*([s.split(':')[1].split('+')] if ':' in s else []))
    except Exception: bad('stage', s, traceback.format_exc())
log('finished', ','.join(STAGES))
