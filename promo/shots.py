# blender -b -P shots.py -- SHOT [--step N] [--scale PCT] [--spp N] [--frames a,b,c]
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
B=15  # frames per beat (120 BPM @30fps)
DARK=dict(c=(.10,.16,.26),strength=.05)
ROUTE=[(724,1738),(719,1726),(718,1700),(718,1450),(718,1235),(721,1208),(724,1190),(723,1100),(722,1083),(732,1078),(745,1072),(800,1081),(846,1090),(856,1086),(866,1062),(898,985),(908,945),(914,900),(912,872),(906,858),(893,852),(880,857),(866,862)]
def glint(name,loc,tgt,size,sy,e,col=(1,.93,.84)):
    a=area(name,loc,tgt,size,e,col,sy); a.visible_diffuse=False; return a
# drone pose over the south gate, solved from 12 landmarks in the aerial clip: x y z pitch yaw roll focal_px, first and last frame
POSE0=(.1288,-4.6456,.8259,.2102,.0297,.0006,1594.36); POSE1=(.1201,-4.8071,.8587,.2115,.0294,.0005,1594.36)
def pose_cam(k):
    p=[a+(b-a)*k for a,b in zip(POSE0,POSE1)]; d=Vector((math.sin(p[4])*math.cos(p[3]),math.cos(p[4])*math.cos(p[3]),-math.sin(p[3]))); return Vector(p[:3]),d,p[6]*36/1920
def shotB(n=408,m=108):
    """frames 0..m: locked to the aerial while it turns into the board; then the drone dives and follows the signal to Zhanyou square"""
    board(); c=camera(); world(DARK['c'],DARK['strength'],bg=((.004,.006,.010),(.013,.021,.034)))
    glint('g',(0,9,4.5),(.5,0,0),20,1.6,215); glint('g2',(-9,1,3.5),(0,0,0),2,10,40,(.6,.78,1))
    P=Pulse([px(*p) for p in ROUTE],tail=.8,light=1.9); N=n-m; U=[P.len*ease((f-14)/(N-26),1.3) for f in range(N)]
    look=[]; q=P.at(0)+Vector((0,.5,0))
    for f in range(N): q=q.lerp(P.at(U[f]+.34),.085); look.append(q.copy())
    for f in range(n):
        if f<m: pos,d,L=pose_cam((180-m+f)/180); cam_key(c,f+1,pos,pos+d*2.2,L,5.6,2.2); P.key(f+1,0,0.); continue
        g=f-m; t=g/(N-1); a=ease(g/82,2.); z=ease((t-.72)/.28,2.); k=look[g]; p0,d0,L0=pose_cam(1.)
        off=Vector((-.10-.42*math.sin(t*3.1),-1.42,.80)).lerp(Vector((-.1145,-2.0,1.63)),z); tg=k+Vector((0,.12+.25*(1-z),0)); p0=p0+d0*(.5*g/82 if g<82 else .5)*1.6
        cam_key(c,f+1,p0.lerp(k+off,a),(p0+d0*1.9).lerp(tg,a),lerp(L0,lerp(34,40,z),a),lerp(5.6,3.2,a),(p0+d0*2.2).lerp(P.at(U[g]),a)); P.key(f+1,U[g],ease((g-8)/14))
    return n
def lights_board(ramp=None):
    a=area('key',(-7,5,8),(0,0,0),5,1150,(1,.98,.95)); b=area('strip',(6,9,6),(0,0,0),9,800,(1,.94,.86),1.4); d=area('fill',(4,-9,7),(0,0,0),6,350,(.86,.93,1))
    return a,b,d
def shotC(n=120):
    """lights on: pull back to the whole map"""
    board(); c=camera(); w=world((.60,.68,.78),.55,(.93,.96,1)); L=lights_board(); E=[l.data.energy for l in L]; studio(z=-.75,back=60)
    P=Pulse([px(*p) for p in ROUTE],tail=.8,light=1.9); bg=[x for x in w.node_tree.nodes if x.type=='BACKGROUND'][0].inputs[1]
    s0=px(866,862); p0=s0+Vector((-.30,-2.0,1.65)); p1=Vector((.05,-6.4,22.8)); t1=Vector((.05,.05,0))
    for f in range(n):
        t=f/(n-1); r=eout(f/14,2); m=eout(f/62,3.2) if f<62 else 1
        for l,e in zip(L,E): key(l.data,'energy',e*(.02+.98*r),f+1)
        bg.default_value=.02+.55*r; bg.keyframe_insert('default_value',frame=f+1)
        P.key(f+1,P.len*(1-1e-4),max(0,1-f/26)); d=.35*max(0,t-.5)
        pos=lerp(p0,p1,m)+Vector((.0,0,-d)); tg=lerp(s0+Vector((0,.12,0)),t1,m)
        cam_key(c,f+1,pos,tg,lerp(40,50,m),lerp(3.2,11,m),lerp(s0,Vector((0,0,.08)),m),up=(0,1,0) if False else (0,.001,1))
    return n
PLACES=[('北操',553,473),('桂苑',955,470),('南三食堂',905,632),('战邮广场',866,862),('鼎山',705,905),('图书馆',787,1135),('教学楼',650,1460),('南大门',724,1738)]
def cr(P,u):   # Catmull-Rom through points
    n=len(P)-1; u=max(0.,min(n-1e-6,u)); i=int(u); s=u-i; a,b,c,d=(Vector(P[max(0,min(n,j))]) for j in(i-1,i,i+1,i+2)); return .5*((2*b)+(c-a)*s+(2*a-5*b+4*c-d)*s*s+(3*b-a-3*c+d)*s**3)
def dwell(x,k=.10): i=math.floor(x); s=x-i; return i+s-k*math.sin(2*math.pi*s)
def shotD(n=420):
    """one flight over the lit board; place names stand on it as solid letters"""
    board(); c=camera(); world((.55,.60,.66),.42,(.9,.93,1)); k=area('key',(-6,3,7),(0,0,0),3.5,640); s=area('strip',(5,9,5),(0,0,0),9,560,(1,.95,.88),1.2); area('fill',(3,-9,5),(0,0,0),6,130,(.9,.95,1)); studio(z=-.75,back=60)
    f0=next(p for p in (BUILD+'heavy.otf',os.path.expanduser('~/Library/Fonts/SourceHanSansCN-Heavy.otf'),'/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc') if os.path.exists(p)); ft=bpy.data.fonts.load(f0)
    ink=simple('letters',(.012,.020,.034,1),.30,spec=.6); pin=simple('pin',(.80,.045,.02,1),.35); T0=[]; step=60.
    for i,(s_,x,y) in enumerate(PLACES):
        cu=bpy.data.curves.new(s_,'FONT'); cu.font=ft; cu.body=s_; cu.size=.42; cu.extrude=.009; cu.bevel_depth=.0025; cu.bevel_resolution=2; cu.align_x='CENTER'; cu.align_y='BOTTOM'; cu.resolution_u=6
        o=bpy.data.objects.new(s_,cu); bpy.context.collection.objects.link(o); cu.materials.append(ink); g=px(x,y); o.rotation_euler=(math.radians(54),0,0)
        bpy.ops.mesh.primitive_cylinder_add(radius=.012,depth=1,vertices=20); q=bpy.context.object; q.data.materials.append(pin); bpy.ops.mesh.primitive_uv_sphere_add(radius=.040,segments=24,ring_count=14); b=bpy.context.object; b.data.materials.append(pin); T0.append((o,q,b,g))
    W0=[px(x,y) for _,x,y in PLACES]; W0[0]+=Vector((.15,0,0))
    for f in range(n):
        u=dwell(f/step); g=cr(W0,u); v=ease((f-(n-46))/45,2.); h=lerp(1.42,3.6,v)
        pos=g+Vector((.45*math.sin(f/46),-1.95-1.6*v,h)); cam_key(c,f+1,pos,g+Vector((0,.12+.5*v,.20)),33,lerp(4.,8.,v),g+Vector((0,0,.2))); key(s,'location',(5-6*math.sin(f/70),9,5),f+1)
        for i,(o,q,b,gp) in enumerate(T0):
            x=(f-(step*i-34))/26 if i else (f+20)/26; e=0 if x<=0 else 1 if x>=1 else 1+2.2*(x-1)**3+1.2*(x-1)**2; e=max(e,0.); hh=.34*e
            key(o,'location',(gp.x,gp.y-.02,T/2+hh),f+1); key(o,'scale',(max(e,.001),)*3,f+1); key(q,'location',(gp.x,gp.y,T/2+hh/2),f+1); key(q,'scale',(1 if e>.02 else .001,1 if e>.02 else .001,max(hh,.001)),f+1); key(b,'location',(gp.x,gp.y,T/2+.012),f+1); key(b,'scale',(max(min(e,1),.001),)*2+(max(min(e,1),.001)*.55,),f+1)
    return n
R0=Q((1,0,0),90)
def orient(spin,roll): return Q((0,0,1),spin) @ Q((0,-1,0),-roll) @ R0
def face_rig():
    c=camera(); world((.62,.70,.80),.60,(.95,.97,1)); o=studio(z=-14,back=7)
    area('key',(-10,-13,11),(0,0,0),6,3000,(1,.98,.95)); area('fill',(12,-12,-3),(0,0,0),7,900,(.85,.92,1)); st=area('strip',(9,-9,9),(0,0,0),1.6,900,(1,.95,.88),9)
    return c,st
DL,DP=18.4,27.4   # camera distance for the landscape and portrait boards
def shotE(n=240):
    """front -> four landmark backs, one per bar"""
    order=['xianlin-library','xianlin-south-gate','xianlin-sanhao-pavilion','zhanyou-totem']; c,st=face_rig()
    r=board(back=None); inks=[npmesh('b_'+d,M_ink(),r) for d in order]; sp=20
    for f in range(n):
        i=min(3,f//60); g=f-60*i; k=ease(g/sp,2.4); wob=2.6*(1-eout((g-sp)/40,2)) if g>sp else 2.6*k
        land=0. if i<3 else 1.
        if i==0: spin,roll=180*k,90*k
        elif i<3: spin,roll=180+360*k,90.
        else: spin,roll=180+360*k,90*(1-k)
        settle=eout((g-sp)/36,2) if g>sp else 0
        q=orient(spin+(3.2*(1-settle) if g>=sp else 3.2*k),roll); key(r,'rotation_quaternion',q,f+1)
        for j,o in enumerate(inks): key(o,'hide_render',j!=(i if k>.5 or i==0 else i-1),f+1)
        d=lerp(DP,DL,k) if i==0 else DL if i<3 else lerp(DL,DP,k)
        cam_key(c,f+1,(0,-d,0),(0,0,0),50); key(st,'location',(9-14*(g/60),-9,9),f+1)
    return n
def pxmatch():
    # screen: board portrait, camera d=28.76, lens 50 -> px per unit
    return 50/36*1920/(DP-.08),960.
def totem_rig(fl=True):
    root,obs=totem(); c=camera(); c.data.clip_end=2000; world((.62,.70,.80),.75,(.93,.96,1))
    if fl: bowl()
    k=area('key',(-13,-15,17),(0,0,5),6,5200,(1,.96,.90)); r=area('rim',(14,4,13),(0,0,6),6,4200,(.80,.90,1)); return c,k,r
PHI=math.radians(35.5)
def matchcam():
    k,cxs=pxmatch(); a=8.8981/890*k               # screen px per art px
    zc,zb=6.75,.17; ppu=447*a/(zc-zb); D=60.; lens=ppu*D*36/1920
    h=zb+((755-445)*a)/ppu; v=Vector((math.cos(PHI),-math.sin(PHI),0)); right=Vector((math.sin(PHI),math.cos(PHI),0))
    corner=Vector((.723,-.723,0)); xs=cxs+(299-305)*a; dx=corner.dot(right)-(xs-960)/ppu
    return v*D+right*dx+Vector((0,0,h)),right*dx+Vector((0,0,h)),lens
def shotF(n=1):
    c,k,r=totem_rig(); p,t,l=matchcam(); cam_key(c,1,p,t,l); return 1
def shotG1(n=75):
    c,k,r=totem_rig(); p,t,l=matchcam()
    for f in range(n):
        e=ease(f/(n-1)*.5+.0,1.7)*2 if False else (f/(n-1))**1.8*.9; q=Matrix.Rotation(math.radians(-62*e),3,'Z'); z=1-.16*e
        pos=q@Vector((p.x,p.y,0)); tt=q@Vector((t.x,t.y,0)); d=(pos-tt)*z
        cam_key(c,f+1,tt+d+Vector((0,0,p.z+5*e)),tt+Vector((0,0,t.z+.25*e)),l)
    return n
def close(n,p0,p1,t0,t1,lens,fst,keyfrom,keyto,ke=2600,shift=0.,amb=.22):
    c,k,r=totem_rig(); c.data.shift_x=shift; r.data.energy=300
    [x for x in bpy.context.scene.world.node_tree.nodes if x.type=='BACKGROUND'][0].inputs[1].default_value=amb
    k.data.energy=ke; k.data.size=k.data.size_y=2.4
    for f in range(n):
        t=f/(n-1); e=t*.6+.4*eout(t,2); tg=lerp(t0,t1,e); cam_key(c,f+1,lerp(p0,p1,e),tg,lens,fst,tg)
        kp=lerp(keyfrom,keyto,t); key(k,'location',kp,f+1); key(k,'rotation_euler',(tg-kp).to_track_quat('-Z','Y').to_euler(),f+1)
    return n
def shotG2(n=60): return close(n,(4.6,-5.2,2.6),(5.0,-4.7,3.9),(.75,-.75,4.1),(.75,-.75,5.2),48,2.2,(2.0,-4.6,12.5),(3.6,-3.4,12.5),1900,0.,1.0)
def shotG3(n=60): return close(n,(6.6,-1.9,1.5),(6.4,-1.1,2.9),(.80,.10,1.35),(.80,-.10,2.7),50,2.8,(2.6,-6.5,6.0),(2.3,-3.0,9.5),1500,0.,1.0)
def shotG4(n=60): return close(n,(-5.6,-9.5,6.0),(-2.2,-10.8,6.6),(-.1,0,8.35),(-.1,0,8.45),50,5.6,(-9,-8,14),(-7,-10,14),3000,0.,1.0)
# ---- 3D-printed stands (objects come straight from stands/minimal-stands.blend, mm -> 0.1 unit)
def stand(names,ref,back,front,portrait,loc=(0,0,0),yaw=0.,x0=0.):
    with bpy.data.libraries.load(REPO+'stands/minimal-stands.blend') as (a,b): b.objects=list(names)+[ref]
    got=list(b.objects); sc=bpy.context.collection
    for o in got: sc.objects.link(o)
    bpy.context.view_layer.update(); M=Matrix.Scale(.1,4) @ Matrix.Translation((-x0,0,0)); r=got[-1]; mw=M@r.matrix_world
    co=[mw@Vector(v) for v in r.bound_box]; ctr=sum(co,Vector())/8; up=(mw.to_3x3()@Vector((0,1,0))).normalized(); lean=math.degrees(math.atan2(up.y,up.z))
    root=bpy.data.objects.new('stand',None); sc.objects.link(root); root.location=loc; root.rotation_euler=(0,0,math.radians(yaw)); parts=[]
    for o in got[:-1]: w=M@o.matrix_world; o.parent=root; o.matrix_parent_inverse=Matrix(); o.matrix_basis=w; parts.append(o)
    bpy.data.objects.remove(r); b=board(back=back,name='sb_'+ref); b.parent=root; b.location=ctr; b.rotation_quaternion=Q((1,0,0),-lean)@orient(0 if front else 180,0 if portrait else 90)
    return root,parts,b,ctr,up,lean
LINE_L=(['倒 U 形外框.002','薄底座.002'],'PCB · 展示参考.002'); FLOAT_L=(['半框托架.002','圆盘.002'],'PCB · 展示参考.005'); PAIR_P=(['左脚.001','右脚.001'],'PCB · 展示参考.007')
def desk():
    c=camera(); world((.62,.70,.80),.60,(.95,.97,1)); studio(z=0,back=45)
    area('key',(-13,-15,17),(0,0,4),7,3600,(1,.98,.95)); area('strip',(10,-12,9),(0,0,5),1.6,1300,(1,.95,.88),10); area('rim',(9,12,13),(0,0,5),6,1500,(.86,.93,1)); return c
def deskcam(c,f,n,z=4.6,d=33.5,dx=-3.7):
    t=eout(f/(n-1),1.8); cam_key(c,f+1,(dx-2.4+2.4*t,-d-1.6+1.6*t,z+4.6),(dx,0,z),60)
def fall(f,a,b,h): x=max(0.,min(1.,(f-a)/(b-a))); return h*(1-x**1.7) if f>=a else h
def shotP(n=240):
    """the three stands side by side, one full turn together"""
    c=desk(); S=[stand(['倒 U 形外框.001','薄底座.001'],'PCB · 展示参考.001','zhanyou-totem',False,True,(-12.2,0,0)),stand(*FLOAT_L,'xianlin-sanhao-pavilion',False,False,(0,0,0)),stand(['左脚.002','右脚.002'],'PCB · 展示参考.008','xianlin-library',False,False,(12.4,0,0))]
    for f in range(n):
        for i,(r,*_) in enumerate(S): a=ease((f-14-4*i)/205,1.35); key(r,'rotation_euler',(0,0,math.radians(-24+16*eout(f/40)+360*a)),f+1)
        t=eout(f/(n-1),1.5); cam_key(c,f+1,lerp((-2.5,-56,11.),(.2,-53.5,10.2),t),(.2,0,4.7),55)
    return n
# ---- sticker sheet
HOOK=None
ST=BUILD+'stickers/'
def print_mat(name,file,back=(.80,.79,.76,1),alpha=False):
    m=bpy.data.materials.new(name); n=N(nodes(m)); im=bpy.data.images.load(ST+file); t=n('ShaderNodeTexImage',image=im,interpolation='Cubic',extension='EXTEND')
    g=n('ShaderNodeNewGeometry').outputs['Backfacing']; col=n.mix(g,n.mix(.0,t.outputs[0],(1,1,1,1)),back); nz=n('ShaderNodeTexNoise',{'Vector':n('ShaderNodeTexCoord').outputs['UV'],'Scale':7.,'Detail':2.}).outputs[0]
    bp=n('ShaderNodeBump',{'Strength':.10,'Distance':.05,'Height':nz}).outputs[0]
    p=n('ShaderNodeBsdfPrincipled',{'Base Color':col,'Roughness':.42,'Specular IOR Level':.4,'Coat Weight':n.fmix(g,.9,.0),'Coat Roughness':.10,'Coat Normal':bp}).outputs[0]
    if alpha: p=n('ShaderNodeMixShader',{0:t.outputs[1],1:n('ShaderNodeBsdfTransparent').outputs[0],2:p}).outputs[0]
    n('ShaderNodeOutputMaterial',{0:p}); return m
def sheetmesh(name,x0,y0,x1,y1,mat,k=150):
    """flat grid in mm sheet coordinates (y down) -> units, uv covers the image"""
    U,V=np.meshgrid(np.linspace(0,1,k+1),np.linspace(0,1,k+1)); P=np.c_[(x0+(x1-x0)*U.ravel())/10-8.8,12.5-(y0+(y1-y0)*V.ravel())/10,np.zeros(U.size)].astype(np.float32)
    i=np.arange(k*(k+1)).reshape(k,k+1)[:,:-1].ravel(); f=np.c_[i,i+k+1,i+k+2,i+1]
    me=bpy.data.meshes.new(name); me.from_pydata(P.tolist(),[],f.tolist()); uv=me.uv_layers.new(name='UVMap'); vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi)
    uv.data.foreach_set('uv',np.c_[U.ravel(),1-V.ravel()][vi].ravel().astype(np.float32)); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(mat)
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); return o,P
def curl(P,o,d,u0,R,z0=0.,amax=math.pi*.8):
    """roll everything beyond the line dot(p-o,d)=u0 around a cylinder of radius R"""
    d=np.array(d,float); d/=np.linalg.norm(d); u=(P[:,:2]-np.array(o))@d; s=np.maximum(0,u-u0); a=np.minimum(s/R,amax); ex=np.maximum(0,s-amax*R)
    un=R*np.sin(a)+ex*np.cos(amax); z=R*(1-np.cos(a))+ex*np.sin(amax); Q2=P.copy(); Q2[:,:2]+=((un-s)[:,None]*d); Q2[:,2]=P[:,2]+z+z0; return Q2.astype(np.float32)
def setco(o,P): o.data.vertices.foreach_set('co',P.ravel()); o.data.update()
def table():
    c=camera(); world((.62,.70,.80),.50,(.95,.97,1)); studio(z=-.02,back=60); area('key',(-14,12,17),(0,0,0),6,3300,(1,.98,.95)); s=area('strip',(9,17,12),(0,0,0),3,2000,(1,.96,.9),16); return c,s
def shotS(n=360):
    """a thin printed sheet; the crest leaves first, the rest follow, hang in an exploded view, then burst away"""
    c=camera(); world((.62,.70,.80),.62,(.95,.97,1)); studio(z=-30,back=34); area('key',(-24,-34,30),(0,0,0),14,17000,(1,.98,.95)); st=area('strip',(24,-30,18),(0,0,0),4,5200,(1,.96,.9),26); area('fill',(20,-40,-20),(0,0,0),16,5000,(.88,.94,1))
    root=bpy.data.objects.new('root',None); bpy.context.collection.objects.link(root); root.rotation_mode='QUATERNION'
    blank,P=sheetmesh('blank',0,0,176,250,print_mat('blank','blank.jpg'),50); blank.parent=root
    bend=blank.shape_key_add(name='flat'); kb=blank.shape_key_add(name='bend'); Z=np.zeros((len(P),3),np.float32); Z[:]=P; Z[:,2]=.011*P[:,0]**2-.0025*P[:,1]**2; kb.data.foreach_set('co',Z.ravel())
    d=np.load(ST+'stickers.npz'); m=print_mat('vinyl','sheet.jpg'); rim=simple('rim',(.86,.86,.85,1),.5); items=[]; rg=np.random.default_rng(5)
    for k in range(int(d['n'])):
        v=d[f'v{k}']; f=d[f'f{k}']; lo,hi=v.min(0),v.max(0); ce=(lo+hi)/2; C=Vector((ce[0]/10-8.8,12.5-ce[1]/10,0)); L=np.c_[(v[:,0]-ce[0])/10,(ce[1]-v[:,1])/10,np.zeros(len(v))].astype(np.float32)
        me=bpy.data.meshes.new(f's{k}'); me.from_pydata(L.tolist(),[],f.tolist()); uv=me.uv_layers.new(name='UVMap'); vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi); uv.data.foreach_set('uv',np.c_[v[vi,0]/176,1-v[vi,1]/250].ravel().astype(np.float32)); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(m); me.materials.append(rim)
        o=bpy.data.objects.new(f's{k}',me); bpy.context.collection.objects.link(o); o.parent=root; o.rotation_mode='QUATERNION'; so=o.modifiers.new('t','SOLIDIFY'); so.thickness=.022; so.offset=-1; so.material_offset_rim=1; so.material_offset=1
        # two bends: the one it shares with the sheet, and its own while it flies
        o.shape_key_add(name='flat'); a=o.shape_key_add(name='sheet'); X=L.copy(); wx=L[:,0]+C.x; wy=L[:,1]+C.y; X[:,2]=.011*wx**2-.0025*wy**2; a.data.foreach_set('co',X.ravel())
        b=o.shape_key_add(name='fly'); sz=max(hi-lo)/10; th=rg.uniform(0,math.pi); X=L.copy(); X[:,2]=(.16/ sz)*(L[:,0]*math.cos(th)+L[:,1]*math.sin(th))**2; b.data.foreach_set('co',X.ravel()); items.append((o,C,a,b,sz,ce))
    hero=min(range(len(items)),key=lambda k:np.hypot(items[k][5][0]-26,items[k][5][1]-148)); order=sorted([k for k in range(len(items)) if k!=hero],key=lambda k:(items[k][1].length))
    rk={k:i for i,k in enumerate(order)}; rnd={k:(rg.uniform(-1,1),rg.uniform(-1,1),rg.uniform(-1,1),rg.uniform(.85,1.2)) for k in range(len(items))}
    for f in range(n):
        a=eout(f/84,2.4); sway=math.sin((f-150)/46)*ease((f-140)/50)*(1-ease((f-262)/40)); key(root,'rotation_quaternion',Q((0,0,1),-46*(1-a)+13*sway)@Q((1,0,0),-13*(1-a)+3*sway)@R0,f+1)
        bd=1-.75*a; kb.value=bd; kb.keyframe_insert('value',frame=f+1); back=ease((f-150)/40); key(blank,'location',(0,-26*ease((f-262)/70,2.6),-9*back-6*ease((f-262)/60)),f+1)
        for k,(o,C,sa,sb,sz,ce) in enumerate(items):
            r1,r2,r3,sp=rnd[k]
            if k==hero:
                h=ease((f-84)/54,2.); z=ease((f-292)/72,2.6); p=lerp(C+Vector((0,0,.02)),Vector((0,0,9.)),h); p=p+Vector((0,0,52.6*z)); q=Q((0,1,0),-16*math.sin(math.pi*h)+(-13*sway*(1-z)))@Q((1,0,0),10*math.sin(math.pi*h)); fl=h
            else:
                t0=150+rk[k]*.9; h=eout((f-t0)/44,3.); dr=Vector((C.x,C.y,0)); n0=dr.normalized() if dr.length>.1 else Vector((1,0,0)); hov=Vector((C.x*1.95+n0.x*6.,C.y*.80+n0.y*3.2,1.5+4.5*abs(r3)))
                if f<t0: h=0.
                b0=262+rk[k]*.6; x=max(0.,(f-b0)/64.); go=x**2.3; p=lerp(C+Vector((0,0,.02)),hov,h)+Vector((0,0,.35*math.sin(f/17+k)))*h; p=p+Vector((n0.x*44+r1*7,n0.y*30+r2*6,34*sp))*go
                q=Q((n0.y,-n0.x,0),-(14*h*(1-.4*h))-70*sp*go)@Q((0,0,1),(7*r1)*h+95*r2*go)@Q((0,1,0),6*r3*h+80*r1*go); fl=h
            key(o,'location',p,f+1); key(o,'rotation_quaternion',q,f+1); sa.value=bd*(1-min(1,fl*3)); sa.keyframe_insert('value',frame=f+1); sb.value=min(1.4,(.55*fl+(1.1*min(1,max(0,(f-266)/40)) if k!=hero else 0))); sb.keyframe_insert('value',frame=f+1)
        cam_key(c,f+1,(0,-lerp(74,70,a)-0*ease((f-150)/60),0),(0,0,0),50); key(st,'location',(26-44*((f%180)/180),-30,18),f+1)
    return n
# ---- gold medal: mirror field, frosted relief
CR=2.25
def coin(name='coin'):
    zf,zr=.115,.150; pr=[(0,zf),(.962*CR,zf),(.968*CR,zr-.012),(.975*CR,zr),(.990*CR,zr),(.997*CR,zr-.008),(CR,zr-.025)]; pr=pr+[(r,-z) for r,z in reversed(pr)]; K=256
    v=[(0,0,zf)]+[(r*math.cos(k*math.tau/K),r*math.sin(k*math.tau/K),z) for r,z in pr[1:-1] for k in range(K)]+[(0,0,-zf)]; f=[(0,1+k,1+(k+1)%K) for k in range(K)]; m=len(pr)-2
    for i in range(m-1): f+=[(1+i*K+k,1+(i+1)*K+k,1+(i+1)*K+(k+1)%K,1+i*K+(k+1)%K) for k in range(K)]
    e=len(v)-1; f+=[(e,1+(m-1)*K+(k+1)%K,1+(m-1)*K+k) for k in range(K)]
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); o.rotation_mode='QUATERNION'
    if 'medal' in bpy.data.materials: me.materials.append(bpy.data.materials['medal']); return o
    mt=bpy.data.materials.new('medal'); n=N(nodes(mt)); tc=n('ShaderNodeTexCoord'); sp=n('ShaderNodeSeparateXYZ',{0:tc.outputs['Object']}); nz=n('ShaderNodeSeparateXYZ',{0:tc.outputs['Normal']}).outputs[2]
    u=n.math('MULTIPLY_ADD',sp.outputs[0],.5/CR,.5); w=n.math('MULTIPLY_ADD',sp.outputs[1],.5/CR,.5); bk=n.math('LESS_THAN',nz,0.); face=n.math('GREATER_THAN',n.math('ABSOLUTE',nz),.9); fu=n.fmix(bk,u,n.math('SUBTRACT',1.,u))
    uv=n('ShaderNodeCombineXYZ',{0:fu,1:w}).outputs[0]
    def tx(k):
        t=[]
        for s in('front','back'):
            im=bpy.data.images.load(BUILD+f'coin/{s}_{k}.png'); im.colorspace_settings.name='Non-Color'; t.append(n('ShaderNodeTexImage',{0:uv},image=im,interpolation='Cubic',extension='CLIP').outputs[0])
        return n.math('MULTIPLY',n.fmix(bk,t[0],t[1]),face)
    h,a=tx('h'),tx('m'); ang=n.math('ARCTAN2',sp.outputs[1],sp.outputs[0]); reed=n.math('MULTIPLY',n.math('SINE',n.math('MULTIPLY',ang,200.)),n.math('LESS_THAN',n.math('ABSOLUTE',nz),.3))
    grain=n('ShaderNodeTexNoise',{'Vector':tc.outputs['Object'],'Scale':150.,'Detail':2.}).outputs[0]
    b=n('ShaderNodeBump',{'Strength':1.,'Distance':.029,'Height':n.math('ADD',n.math('ADD',h,n.math('MULTIPLY',reed,.45)),n.math('MULTIPLY',n.math('MULTIPLY',grain,a),.022))}).outputs[0]
    p=n('ShaderNodeBsdfPrincipled',{'Base Color':n.mix(a,(1.,.66,.24,1),(1.,.80,.47,1)),'Metallic':1.,'Roughness':n.fmix(a,.075,.40),'Normal':b}).outputs[0]
    n('ShaderNodeOutputMaterial',{0:p}); me.materials.append(mt); return o
UP=Q((1,0,0),90)
def medal_rig(e=1.):
    c=camera(); world((.42,.50,.60),.55,(.95,.97,1)); studio(col=(.30,.36,.43),z=-6,back=26); area('key',(-8,-10,9),(0,0,0),5,1500*e,(1,.97,.93)); s=area('strip',(8,-9,4),(0,0,0),1.2,1100*e,(1,.96,.9),12); area('rim',(6,8,8),(0,0,0),4,900,(.85,.92,1)); area('soft',(-3,-6,11),(0,0,0),6,900*e,(1,.97,.92)); return c,s
def shotK1(n=120):
    """raking light across the crest: picks up from the crest sticker flying into the lens"""
    c,s=medal_rig(.8); o=coin(); o.rotation_quaternion=Q((0,0,1),180)@UP
    for f in range(n):
        t=f/(n-1); e=ease(t,1.5); tg=lerp((0,0,.02),(-.55,0,1.45),e); cam_key(c,f+1,Vector(tg)+lerp((.25,-4.9,.25),(1.75,-3.1,-.75),e),tg,52,lerp(8,2.8,e),tg); key(s,'location',(9-15*t,-7.5,3.5),f+1)
    return n
def shotK2(n=180):
    c,s=medal_rig(); o=coin()
    for f in range(n):
        t=f/(n-1); a=180+24-14*eout(f/34)+360*1.5*ease((f-18)/132,2.1)+10*max(0,(f-140)/40); key(o,'rotation_quaternion',Q((0,0,1),a)@Q((1,0,0),4*math.sin(f/23))@UP,f+1); key(s,'location',(9-13*((f%90)/90),-9,4),f+1); cam_key(c,f+1,(0,-17.2+2.6*eout(t,1.6),1.2),(0,0,.02),62,8,(0,0,0))
    return n
def shotKP(n=1):
    """still for the README: both sides"""
    c=camera(); world((.42,.50,.60),.55,(.95,.97,1)); studio(col=(.30,.36,.43),z=-6,back=26); area('key',(-8,-10,9),(0,0,0),5,1700,(1,.97,.93)); area('strip',(1.5,-13,5.5),(0,0,0),1.2,900,(1,.96,.9),12); area('soft',(-3,-6,11),(0,0,0),6,1100,(1,.97,.92))
    for x,a,k in((-2.5,-9,0),(2.5,171,1)): o=coin('c%d'%k); o.location=(x,0,0); o.rotation_quaternion=Q((0,0,1),a)@UP
    cam_key(c,1,(0,-17,.9),(0,0,0),60); return 1
# ---- totem engraved inside a 100 mm glass cube
def glass_ok(): s=bpy.context.scene.cycles; s.max_bounces=12; s.transmission_bounces=10; s.glossy_bounces=6; s.transparent_max_bounces=10
def rbox(name,sx,sy,sz,bev,mat):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.name=name; o.scale=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); m=o.modifiers.new('b','BEVEL'); m.width=bev; m.segments=2; m.limit_method='NONE'; o.data.materials.append(mat); return o
def crystal(loc=(0,0,0),yaw=0.,rad=.0052):
    """returns (cube, cloud, points): points are in cube-local units, base of the cube at z=0"""
    g=bpy.data.materials.get('k9')
    if not g:
        g=bpy.data.materials.new('k9'); n=N(nodes(g)); n('ShaderNodeOutputMaterial',{0:n('ShaderNodeBsdfGlass',{'Color':(.975,.99,1,1),'Roughness':0.,'IOR':1.517}).outputs[0]})
        d=bpy.data.materials.new('dots'); n=N(nodes(d)); n('ShaderNodeOutputMaterial',{0:n('ShaderNodeAddShader',{0:n('ShaderNodeBsdfDiffuse',{0:(.9,.95,1,1)}).outputs[0],1:n('ShaderNodeEmission',{0:(.80,.91,1,1),1:.55}).outputs[0]}).outputs[0]}); d.cycles.emission_sampling='NONE'
    c=rbox('cube',10,10,10,.09,g); c.location=(loc[0],loc[1],loc[2]+5.005); c.rotation_euler=(0,0,math.radians(yaw))
    P=np.load(BUILD+'crystal/points.npy')/10.-np.array([5,5,0],np.float32); pc=bpy.data.pointclouds.new('cloud'); pc.resize(len(P)); pc.attributes['position'].data.foreach_set('vector',P.astype(np.float32).ravel())
    at=pc.attributes.get('radius') or pc.attributes.new('radius','FLOAT','POINT'); at.data.foreach_set('value',np.full(len(P),rad,np.float32)); pc.materials.append(bpy.data.materials['dots'])
    o=bpy.data.objects.new('cloud',pc); bpy.context.collection.objects.link(o); o.location=(loc[0],loc[1],loc[2]+.005); o.rotation_euler=c.rotation_euler; return c,o,P
def shotL(n=180):
    """a green laser builds the totem from the deepest layer up, then the cube turns"""
    global HOOK
    glass_ok(); c=camera(); world((.42,.50,.60),.35,(.9,.95,1)); bowl(col=(.10,.13,.17)); area('key',(-14,-10,16),(0,0,5),6,900,(.9,.95,1)); area('rim',(12,12,10),(0,0,5),5,1500,(.75,.87,1)); area('edge',(11,-12,6),(0,0,5),1.4,320,(1,.97,.93),12).visible_glossy=False; area('back',(-6,14,9),(0,0,5),2.,700,(.8,.9,1),10).visible_glossy=False
    for q in bpy.data.objects:
        if q.type=='LIGHT': q.visible_transmission=False; q.visible_glossy=False   # no lamp shapes mirrored inside the cube
    cube,cl,P=crystal(); M=len(P); beam=emis('beam',(.05,1.,.22,1),7.); beam.cycles.emission_sampling='NONE'; me=bpy.data.meshes.new('beams'); bo=bpy.data.objects.new('beams',me); bpy.context.collection.objects.link(bo); me.materials.append(beam)
    gl=bpy.data.lights.new('gl','POINT'); gl.color=(.1,1,.3); gl.shadow_soft_size=.3; go=bpy.data.objects.new('gl',gl); bpy.context.collection.objects.link(go); go.visible_glossy=False; go.visible_transmission=False
    def H_(f):
        k=int(M*max(0,min(1,(f-3)/84))**1.05); X=P.copy(); X[k:]=(0,0,-40); cl.data.attributes['position'].data.foreach_set('vector',X.ravel()); cl.data.update_tag()
        me.clear_geometry(); on=3<=f<87; gl.energy=9. if on else 0.
        if on:
            rg=np.random.default_rng(f); ii=np.clip(k-rng_i(rg,k),0,M-1); V=[];Fc=[]
            for q in P[ii]:
                a=np.array([q[0]*.25,q[1]*.25,24.]); s=.011; b=len(V); V+=[tuple(a+(d*.05,0,0)) for d in(-1,1)]+[tuple(q+(d*s,0,0)) for d in(1,-1)]; Fc.append((b,b+1,b+2,b+3))
            me.from_pydata(V,[],Fc); go.location=(P[ii[0]][0],P[ii[0]][1],P[ii[0]][2]+.2)
        me.update()
    HOOK=H_
    for f in range(n):
        t=f/(n-1); a=math.radians(-32+14*t+62*ease((f-80)/110,1.7)); d=34.5-3.5*eout(t); cam_key(c,f+1,(d*math.sin(a),-d*math.cos(a),10.2-1.6*t),(0,0,5.0),58)
    return n
def rng_i(rg,k): return rg.integers(0,2600,7)
def shotJ(n=660):
    """a slow tour past every piece, then the whole line-up. True relative scale: totem, crystal, all four boards and the shared front, stands, stickers, medals"""
    glass_ok(); root,obs=totem(2.); c=camera(); c.data.clip_end=2000; world((.62,.70,.80),.75,(.95,.97,1)); bowl()
    area('key',(-26,-32,38),(2,0,7),13,36000,(1,.97,.92)); area('rim',(36,8,30),(2,4,8),12,15000,(.82,.91,1)); area('front',(8,-46,18),(2,0,4),13,8000,(1,.98,.96))
    root.location=(.6,11.,0); rz=9.4; r=rbox('riser',23.,9.,rz,.25,simple('riser',(.50,.56,.62,1),.7,spec=.2)); r.location=(15.2,7.6,rz/2)
    stand(['倒 U 形外框.001','薄底座.001'],'PCB · 展示参考.001','zhanyou-totem',False,True,(-15.8,1.6,0),13); stand(*FLOAT_L,'xianlin-library',False,False,(-5.6,.2,0),7)
    stand(*LINE_L,'xianlin-sanhao-pavilion',False,False,(9.4,7.2,rz),-6); stand(['半框托架.001','圆盘.001'],'PCB · 展示参考.004','zhanyou-totem',True,True,(21.2,7.4,rz),-12); stand(['左脚.002','右脚.002'],'PCB · 展示参考.008','xianlin-south-gate',False,False,(8.0,-1.0,0),-5)
    crystal((20.4,-1.6,0),-24,.0062)
    o,P=sheetmesh('sheet',0,0,176,250,print_mat('sheet','sheet.jpg'),80); P2=P.copy(); P2[:,2]=-.028*P[:,0]**2; setco(o,P2); o.rotation_euler=(math.radians(83),0,math.radians(9)); o.location=(-11.4,13.5,12.45)
    for x,y,yaw,bk in((-10.6,-6.2,10,0),(.9,-7.2,-3,180)): m=coin('coin%d'%bk); m.location=(x,y,CR+.02); m.rotation_quaternion=Q((0,0,1),yaw)@Q((1,0,0),-7)@Q((0,0,1),bk)@UP
    G=[((-11.4,13.3,15.6),(-13.5,-13,17.),34),((-15.8,1.6,5.3),(-18.5,-15.5,7.2),50),((-10.6,-6.2,2.3),(-11.6,-15.2,3.4),50),((-5.6,.2,6.2),(-4.6,-18.5,7.6),50),((.6,10.6,14.2),(-3.5,-14.5,10.5),50),((.9,-7.2,2.3),(1.9,-16.2,3.4),50),((8.,-1.,3.9),(7.2,-18.5,5.8),50),((20.4,-1.6,5.),(17.5,-19.5,7.8),50),((21.2,7.4,15.4),(19.6,-11.,17.2),50),((9.4,7.2,13.3),(8.6,-12.5,14.8),50)]
    m=540; seg=m/(len(G)-.45)
    for f in range(n):
        u=dwell(min(f/seg,len(G)-1.),.135); tg=cr([g[0] for g in G],u); ps=cr([g[1] for g in G],u); L=cr([(g[2],0,0) for g in G],u).x; v=ease((f-(m-28))/100,2.1); e,az=math.radians(13.5),math.radians(-1-3*(1-v)); w=(2.9,0,11.1); wp=Vector((w[0]+82.5*math.sin(az)*math.cos(e),w[1]-82.5*math.cos(az)*math.cos(e),w[2]+82.5*math.sin(e)))
        cam_key(c,f+1,ps.lerp(wp,v),tg.lerp(Vector(w),v),lerp(L,56,v),lerp(5.6,16,v),tg.lerp(Vector((2,2,8)),v))
    return n
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]; name=a[0]; opt=dict(zip(a[1::2],a[2::2])); s=reset()
    if '--scale' in opt: s.render.resolution_percentage=int(opt['--scale'])
    if '--spp' in opt: s.cycles.samples=int(opt['--spp'])
    n=globals()['shot'+name](); linear(); out=BUILD+opt.get('--out','frames')+'/'+name+'/'; os.makedirs(out,exist_ok=True)
    fr=[int(x) for x in opt['--frames'].split(',')] if '--frames' in opt else list(range(0,n,int(opt.get('--step',1)))); t0=time.time()
    for f in fr:
        p=f'{out}{f:04d}.png'
        if '--force' not in a and os.path.exists(p): continue
        s.frame_set(f+1); HOOK and HOOK(f); s.render.filepath=p; bpy.ops.render.render(write_still=True)
    print(f'DONE {name} {len(fr)} frames {time.time()-t0:.1f}s',flush=True)
