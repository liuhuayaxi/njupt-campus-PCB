"""the campus as a city of electronic components, standing on the real footprints (city.json)"""
import json
from lib import *
GATE=(729,1604); TOTEM=.036
CITY=json.load(open(os.path.join(HERE,'city.json'),encoding='utf-8')); TOP=T/2+.0008; NIGHT=[]
class MB:
    """mesh builder: boxes, prisms and cylinders with a material slot each; bevel comes from chamfered boxes"""
    def __init__(s): s.v=[];s.f=[];s.m=[];s.mats=[]
    def slot(s,mat):
        if mat not in s.mats: s.mats.append(mat)
        return s.mats.index(mat)
    def raw(s,v,f,mat): n=len(s.v); s.v+=v; s.f+=[tuple(i+n for i in q) for q in f]; s.m+=[s.slot(mat)]*len(f)
    def box(s,x0,x1,y0,y1,z0,z1,mat,top=None,c=.006):
        c=min(c,(x1-x0)*.3,(y1-y0)*.3,(z1-z0)*.45); a=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]; b=[(x0+c,y0+c),(x1-c,y0+c),(x1-c,y1-c),(x0+c,y1-c)]; v=[(*p,z0) for p in a]+[(*p,z1-c) for p in a]+[(*p,z1) for p in b]
        f=[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]; g=[(i+4,(i+1)%4+4,(i+1)%4+8,i+8) for i in range(4)]; s.raw(v,f,mat); s.raw(v,g+[(8,9,10,11)],top or mat)
    def prism(s,P,z0,z1,mat,top=None):
        n=len(P); a=sum(P[i][0]*P[(i+1)%n][1]-P[(i+1)%n][0]*P[i][1] for i in range(n)); P=P if a>0 else P[::-1]; v=[(*p,z0) for p in P]+[(*p,z1) for p in P]; s.raw(v,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mat); s.raw(v,[tuple(range(n,2*n))],top or mat)
    def cyl(s,x,y,r,z0,z1,mat,top=None,n=48): s.prism([(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n)) for i in range(n)],z0,z1,mat,top)
    def lead(s,x0,x1,y,w,h,mat):   # gull wing from the body edge x0 at height h down to the pad end x1
        d=1 if x1>x0 else -1; t=.010; xs=[(x0,h),(x0+d*.022,h),(x0+d*.036,t*.5),(x1,t*.5)]; v=[]
        for x,z in xs: v+=[(x,y-w/2,z),(x,y+w/2,z),(x,y+w/2,z+t),(x,y-w/2,z+t)]
        f=[(4*i+a,4*i+(a+1)%4,4*i+4+(a+1)%4,4*i+4+a) for i in range(3) for a in range(4)]+[(12,13,14,15),(3,2,1,0)]; s.raw(v,f,mat)
    def rot(s,k): s.v[k:]=[(-y,x,z) for x,y,z in s.v[k:]]   # quarter turn of everything added since index k
    def mesh(s,name):
        me=bpy.data.meshes.new(name); me.from_pydata(s.v,[],s.f); [me.materials.append(m) for m in s.mats]; me.polygons.foreach_set('material_index',s.m); me.update(); import bmesh; b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free(); return me
def facade(name,col,rough,cw=.0165,ch=.0190,lit=.5,warm=(1.,.66,.30,1),slot=(.24,.76,.26,.74),metal=0.,gain=1.):
    """component body whose sides carry rows of windows: dark glass by day, lit at random by night"""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=bpy.data.materials.new(name); n=N(nodes(m)); tc=n('ShaderNodeTexCoord'); p=n('ShaderNodeSeparateXYZ',{0:tc.outputs['Object']}).outputs; q=n('ShaderNodeSeparateXYZ',{0:tc.outputs['Normal']}).outputs; ab=lambda v:n.math('ABSOLUTE',v)
    side=n.math('LESS_THAN',ab(q[2]),.35); alongx=n.math('GREATER_THAN',ab(q[1]),ab(q[0])); t=n.fmix(alongx,p[1],p[0]); u=n.math('ADD',n.math('DIVIDE',t,cw),100.5); v=n.math('ADD',n.math('DIVIDE',p[2],ch),-.25)
    fu,fv=n.math('FRACT',u),n.math('FRACT',v); W_=side
    for a,b in ((fu,slot[0]),(fv,slot[2])): W_=n.math('MULTIPLY',W_,n.math('GREATER_THAN',a,b))
    for a,b in ((fu,slot[1]),(fv,slot[3])): W_=n.math('MULTIPLY',W_,n.math('LESS_THAN',a,b))
    W_=n.math('MULTIPLY',W_,n.math('GREATER_THAN',v,0.)); rid=n('ShaderNodeObjectInfo').outputs['Random']
    rnd=n('ShaderNodeTexWhiteNoise',{'Vector':n('ShaderNodeCombineXYZ',{0:n.math('FLOOR',u),1:n.math('FLOOR',v),2:n.math('ADD',n.math('MULTIPLY',rid,97.),n.math('MULTIPLY',n.math('SIGN',n.fmix(alongx,q[0],q[1])),7.))}).outputs[0]},noise_dimensions='3D').outputs[0]
    on=n.math('MULTIPLY',W_,n.math('GREATER_THAN',rnd,1-lit)); ng=n('ShaderNodeValue'); ng.name='night'; NIGHT.append(ng.outputs[0])
    e=n.math('MULTIPLY',n.math('MULTIPLY',on,n.math('MULTIPLY',ng.outputs[0],gain)),n.math('MULTIPLY_ADD',rnd,2.2,.6))
    s=n('ShaderNodeBsdfPrincipled',{'Base Color':n.mix(W_,(*col,1),(.02,.03,.045,1)),'Roughness':n.fmix(W_,rough,.12),'Metallic':n.math('MULTIPLY',n.math('SUBTRACT',1.,W_),metal),'Emission Color':warm,'Emission Strength':e}).outputs[0]
    n('ShaderNodeOutputMaterial',{0:s}); m.cycles.emission_sampling='NONE'; return m
def glow(name,col,gain):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=bpy.data.materials.new(name); n=N(nodes(m)); ng=n('ShaderNodeValue'); ng.name='night'; NIGHT.append(ng.outputs[0]); n('ShaderNodeOutputMaterial',{0:n('ShaderNodeBsdfPrincipled',{'Base Color':(.85,.83,.78,1),'Roughness':.35,'Emission Color':(*col,1),'Emission Strength':n.math('MULTIPLY',ng.outputs[0],gain)}).outputs[0]}); m.cycles.emission_sampling='NONE'; return m
def text3d(s,size,mat,ext=.004,font='heavy',round_=False):
    p=next(q for q in (BUILD+font+'.otf',os.path.expanduser('~/Library/Fonts/SourceHanSansCN-Heavy.otf'),'/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'%('Medium' if font=='medium' else 'Black')) if os.path.exists(q)); ft=bpy.data.fonts.get(os.path.basename(p)) or bpy.data.fonts.load(p,check_existing=True)
    cu=bpy.data.curves.new(s,'FONT'); cu.font=ft; cu.body=s; cu.size=size; cu.extrude=ext; cu.bevel_depth=ext*.3 if size>.12 or round_ else 0.; cu.offset=-size*(.004 if size>.12 or round_ else .005 if font=='medium' else .013); cu.align_x='CENTER'; cu.align_y='BOTTOM'; cu.space_character=1.18; o=bpy.data.objects.new('t_'+s,cu); bpy.context.collection.objects.link(o); cu.materials.append(mat); return o
def offset(P,d):   # inward offset of a polygon by moving every vertex along its bisector, good enough for soft hill outlines
    P=np.array(P,float); n=len(P); a=np.roll(P,1,0); b=np.roll(P,-1,0); t=b-a; t/=np.linalg.norm(t,axis=1)[:,None]+1e-9; ar=(P[:,0]*b[:,1]-b[:,0]*P[:,1]).sum(); nrm=np.c_[-t[:,1],t[:,0]]*(1 if ar>0 else -1); return P+nrm*d
def resample(P,n,smooth=6):
    P=np.array(P,float); Q=np.r_[P,P[:1]]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; t=np.linspace(0,s[-1],n,endpoint=False); R=np.c_[np.interp(t,s,Q[:,0]),np.interp(t,s,Q[:,1])]
    for _ in range(smooth): R=(np.roll(R,1,0)+2*R+np.roll(R,-1,0))/4
    return R
def city(night=1.):
    """returns [(object, x, y)] for everything that rises from the board"""
    NIGHT.clear(); black=simple('epoxy',(.014,.015,.018,1),.38); tin=simple('tin',(.80,.81,.83,1),.27,1); steel=simple('steel',(.62,.64,.67,1),.33,1); white=simple('mark',(.80,.81,.82,1),.5); cer=simple('ceramic',(.78,.76,.71,1),.42); pcbw=M_white(); fr=simple('fr4c',(.52,.42,.22,1),.6)
    Fb=facade('f_black',(.018,.020,.024),.38,lit=.46); Fw=facade('f_white',(.74,.72,.67),.45,cw=.0150,ch=.0170,lit=.55); Ft=facade('f_tan',(.42,.26,.13),.42,lit=.6,cw=.0160); Fs=facade('f_sil',(.66,.68,.71),.30,lit=.75,cw=.0150,ch=.0160,metal=1.); Fg=facade('f_glass',(.03,.05,.08),.10,cw=.0105,ch=.0135,lit=.86,warm=(.62,.82,1.,1),slot=(.10,.90,.10,.90),gain=.8)
    out=[]; me={}
    b=MB(); L,D,Z=.128,.070,.088; b.box(-L/2+.018,L/2-.018,-D/2,D/2,0,Z,Fw,black); [b.box(s*L/2-(.020 if s>0 else 0),s*L/2+(.020 if s<0 else 0),-D/2-.0015,D/2+.0015,0,Z+.0025,tin) for s in(-1,1)]; me['dorm']=b.mesh('dorm')
    b=MB(); S=.215; b.box(-S/2,S/2,-S/2,S/2,.006,.108,Fb,black); b.cyl(-S/2+.030,S/2-.030,.008,.108,.1092,white,n=20)
    for k in range(4):
        for t in(-.0525,-.0175,.0175,.0525): i=len(b.v); b.box(S/2-.012,S/2+.012,t-.009,t+.009,0,.022,tin,c=.002); [b.rot(i) for _ in range(k)]
    me['lab']=b.mesh('lab')
    b=MB(); b.box(-.098,.098,-.062,.062,.004,.118,Ft); [b.box(s*.122-(.034 if s>0 else 0),s*.122+(.034 if s<0 else 0),-.064,.064,0,.121,tin) for s in(-1,1)]; me['teach']=b.mesh('teach')
    b=MB(); b.box(-.072,.072,-.128,.128,.012,.118,Fb,black); b.cyl(-.048,.104,.008,.118,.1192,white,n=20); [b.lead(-.072,-.150,y,.042,.052,tin) for y in(-.095,.095)]; [b.lead(.072,.150,y,.042,.052,tin) for y in(-.095,0,.095)]; me['sot5']=b.mesh('sot5')
    b=MB(); b.box(-.066,.066,-.112,.112,.012,.112,Fb,black); [b.lead(.066,.140,y,.050,.050,tin) for y in(-.095,.095)]; b.lead(-.066,-.140,0,.050,.050,tin); me['sot3']=b.mesh('sot3')
    b=MB(); S=.33; b.box(-S/2,S/2,-S/2,S/2,.010,.105,Fb,black)   # gymnasium: big chip under a finned heat sink
    for i in range(9): x=-.135+i*.03375; b.box(x-.006,x+.006,-.140,.140,.112,.172,steel,c=.002)
    b.box(-.145,.145,-.145,.145,.105,.114,steel,c=.002)
    for k in range(4):
        for t in(-.09,-.045,0,.045,.09): i=len(b.v); b.lead(S/2,S/2+.055,t,.022,.045,tin); [b.rot(i) for _ in range(k)]
    me['gym']=b.mesh('gym')
    # library: stepped heat-sink chip after the real facade, wings / shoulders / glass tower under wide roofs
    b=MB(); Fl=facade('f_lib',(.70,.66,.58),.42,cw=.0098,ch=.0150,lit=.74,slot=(.30,.70,.12,.88)); cream=simple('cream',(.74,.71,.64,1),.42); b.box(-.215,.215,-.108,.150,0,.004,simple('plinth',(.70,.69,.66,1),.5),c=.001)
    for s in(-1,1):
        x=sorted((s*.2135,s*.115)); b.box(x[0],x[1],-.100,.130,.004,.0510,Fl); b.box(x[0]-.016,x[1]+.016,-.116,.140,.0510,.0545,steel,c=.001); x=sorted((s*.200,s*.052)); b.box(x[0],x[1],-.074,.130,.004,.0860,Fl); b.box(x[0]-.010,x[1]+.010,-.086,.140,.0860,.0900,steel,c=.001)
        b.box(s*.0535-.0115,s*.0535+.0115,-.110,-.050,.004,.1130,cream,c=.001)
        for q in range(3): x=sorted((s*.185,s*.075)); b.box(x[0]+.012+q*.034,x[0]+.030+q*.034,-.02,.06,.0900,.0975,tin,c=.001)   # rooftop plant: chip capacitors
    b.box(-.0440,.0440,-.100,.130,.004,.1130,Fg); b.box(-.0750,.0750,-.128,.140,.1130,.1185,steel,c=.0015)
    for k,c in enumerate(((.45,.10,.05),(.75,.06,.04),(.90,.30,.03),(.92,.70,.05),(.10,.50,.13),(.05,.22,.65),(.30,.10,.50))):   # rainbow stairs -> rainbow ribbon cable, as wide as the stairs; seen from where the real clip was filmed its middle is a plumb line
        x=-.0234+k*.0078; q=[(-.098,.026),(-.114,.021),(-.132,.010),(-.150,.0050),(-.190,.0042),(-.262,.0040)]; mt=simple('wire%d'%k,(*c,1),.35); v=[];f=[]
        for i,(y,z) in enumerate(q): xx=x*(1+.18*i/5)+.0030*max(0.,(i-3)/2); v+=[(xx+.0041*math.cos(a*math.tau/8),y,z+.0041*math.sin(a*math.tau/8)) for a in range(8)]
        for i in range(len(q)-1): f+=[(8*i+a,8*i+(a+1)%8,8*i+8+(a+1)%8,8*i+8+a) for a in range(8)]
        b.raw(v,f,mt)
    me['library']=b.mesh('library')
    b=MB(); sl=simple('sleeve',(.020,.024,.032,1),.30); b.box(-.125,.125,-.125,.125,0,.022,black); b.cyl(0,0,.118,.022,.170,Fs,steel,64); b.cyl(0,0,.1195,.142,.171,sl,steel,64); b.cyl(0,0,.110,.171,.176,steel,None,64); me['round']=b.mesh('round')
    # south gate: four round posts under a long flat link, tied into the buildings on both sides
    b=MB(); [b.cyl(s*.088+q*.010,y,.0052,0,.125,steel,None,24) for s in(-1,1) for y in(-.060,.060) for q in(-.5,.5)]; b.box(-.205,.150,-.106,.110,.125,.1330,steel,c=.0015); [b.box(-.200+i*.014,-.196+i*.014,-.100,.104,.1235,.1252,black,c=.0004) for i in range(25)]; me['gate']=b.mesh('gate')
    def put(kind,x,y,a=0.,s=1.): o=bpy.data.objects.new(kind,me[kind]); bpy.context.collection.objects.link(o); o.location=(x,y,TOP); o.rotation_euler=(0,0,math.radians(a)); o.scale=(s,)*3; out.append((o,x,y)); return o
    for p in CITY['parts']:
        k=p['kind']; q=tuple(p['px'])
        if abs(q[0]-724)<6 and q[1]>1700: continue   # the footprint at the south gate gets the gate itself
        if k=='big': k='library' if abs(q[0]-786)<6 else 'gym'
        if k=='sot5' and abs(q[0]-787)<6: k='round'
        put(k,p['x'],p['y']-(.012 if k=='library' else 0),p['ang'],1.)
    G=px(*GATE); put('gate',G.x,G.y); mk=glow('gatesign',(1.,.74,.40),1.6); t=text3d('南京邮电大学',.0285,mk,.0012); t.rotation_euler=(math.radians(90),0,0); t.location=(G.x,G.y-.104,TOP+.1335); out.append((t,G.x,G.y))
    for i,(x,y) in enumerate(((658,1612),(675,1539),(675,1459),(675,1378),(658,1302))): t=text3d('教%d'%(i+1),.060,white,.0006); g=px(x,y); t.location=(g.x,g.y-.026,TOP+.1185); out.append((t,g.x,g.y))
    # hills as stacked laminate, lakes as pools of solder
    def stack(P,step,dz,cnt,n=120):
        b=MB(); R=resample(P,n); cx,cy=R.mean(0)
        for i in range(cnt): Q=R.mean(0)+(resample(R,n,3*i)-R.mean(0))*(1-step*i); b.prism([(float(x-cx),float(y-cy)) for x,y in Q],dz*i,dz*(i+1)-.002,fr,pcbw)
        o=bpy.data.objects.new('hill',b.mesh('hill')); bpy.context.collection.objects.link(o); o.location=(cx,cy,TOP); out.append((o,cx,cy))
    stack(CITY['shapes']['hill2'],.150,.034,6); stack([px(x,y)[:2] for x,y in((757,1236),(828,1236),(843,1330),(874,1478),(757,1502))],.050,.011,2)
    pool=simple('resin',(.012,.045,.080,1),.34,spec=.30); L2=[px(x,y)[:2] for x,y in((838,1522),(866,1522),(890,1544),(884,1572),(850,1602),(836,1610),(834,1560))]
    for P in(CITY['shapes']['lake1'],L2): b=MB(); R=resample(P,90); cx,cy=R.mean(0); b.prism([(float(x-cx),float(y-cy)) for x,y in R],0,.010,pool); o=bpy.data.objects.new('lake',b.mesh('lake')); bpy.context.collection.objects.link(o); o.location=(cx,cy,TOP); out.append((o,cx,cy))
    # street lamps: surface-mount LEDs
    b=MB(); b.box(-.0046,.0046,-.0036,.0036,0,.0052,simple('ledbody',(.70,.70,.68,1),.5),glow('led',(1.,.66,.32),7.),c=.0015); led=b.mesh('led'); pts=[]
    for x in(711,746): pts+=[(x,y) for y in range(1238,1720,24)]
    for (xa,ya),(xb,yb),c in(((745,1064),(846,1083),7),((868,1040),(892,975),4),((922,955),(925,890),4),((520,1640),(690,1640),8),((770,1658),(900,1600),7),((452,1240),(510,1235),3)): pts+=[(xa+(xb-xa)*i/(c-1),ya+(yb-ya)*i/(c-1)) for i in range(c)]
    for x,y in pts: g=px(x,y); o=bpy.data.objects.new('led',led); bpy.context.collection.objects.link(o); o.location=(g.x,g.y,TOP); out.append((o,g.x,g.y))
    root,obs=totem(TOTEM); g=px(866,862); root.location=(g.x,g.y,TOP); out.append((root,g.x,g.y))
    for s in NIGHT: s.default_value=night
    return out
def night_key(f,v):
    for s in NIGHT: s.default_value=v; s.keyframe_insert('default_value',frame=f)
