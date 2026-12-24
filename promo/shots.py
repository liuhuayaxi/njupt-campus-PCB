# blender -b -P shots.py -- SHOT [--step N] [--scale PCT] [--spp N] [--frames a,b,c]
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
B=15  # frames per beat (120 BPM @30fps)
DARK=dict(c=(.10,.16,.26),strength=.05)
MORSE=[]
_t=0
for ch in ('-.','-.--'):
    for k in ch: d=15 if k=='-' else 5; MORSE.append((_t,_t+d)); _t+=d+5
    _t+=10
ROUTE=[(724,1738),(719,1726),(718,1700),(718,1450),(718,1235),(721,1208),(724,1190),(723,1100),(722,1083),(732,1078),(745,1072),(800,1081),(846,1090),(856,1086),(866,1062),(898,985),(908,945),(914,900),(912,872),(906,858),(893,852),(880,857),(866,862)]
def glint(name,loc,tgt,size,sy,e,col=(1,.93,.84)):
    a=area(name,loc,tgt,size,e,col,sy); a.visible_diffuse=False; return a
def shotA(n=120):
    """dark macro over dorm pads; the signal keys "NY" in Morse, then runs"""
    board(); c=camera(); world(DARK['c'],DARK['strength'])
    g=glint('g',(3,6,3.2),(1.5,2,0),7,1.1,70); g2=glint('g2',(-5,3,2.5),(1,2,0),2,5,24,(.6,.78,1))
    P=Pulse([px(*p) for p in [(787,612),(850,581),(915,549),(980,515),(1043,483)]],tail=.55,light=1.3)
    env=[.32]*(n+8)                      # Morse "NY", 5 frames per unit: at most 3 soft flashes a second
    for a,b in MORSE:
        for k in range(a,b): env[k]=1.
    env=[1. if f>=105 else sum(env[max(0,f-1):f+2])/len(env[max(0,f-1):f+2]) for f in range(n)]
    for f in range(n):
        t=f/(n-1); u=P.len*(.30+.62*ease(t,1.6))
        P.key(f+1,u,env[f]); a=P.at(P.len*(.30+.62*t))
        tgt=a+Vector((.08,-.02,0)); pos=a+Vector((-.62+.35*t,-1.05,.42+.10*t))
        cam_key(c,f+1,pos,tgt,58,1.6,P.at(u)); key(g,'location',(1.2+3.4*t,6,3.2),f+1)
    return n
def shotB(n=180):
    """follow the signal from the south gate to Zhanyou square"""
    board(); c=camera(); world(DARK['c'],DARK['strength'])
    g=glint('g',(0,9,4.5),(.5,0,0),8,1.6,130); glint('g2',(-7,1,3.5),(0,0,0),2,8,40,(.6,.78,1))
    P=Pulse([px(*p) for p in ROUTE],tail=.8,light=1.9)
    U=[P.len*(ease(f/(n-1-12),1.35)) for f in range(n)]
    # smoothed look-at
    look=[]; q=P.at(0)
    for f in range(n): q=q.lerp(P.at(U[f]+.30),.13); look.append(q.copy())
    for f in range(n):
        t=f/(n-1); P.key(f+1,U[f]); k=look[f]; pull=ease((t-.80)/.2)
        off=Vector((-.10-.35*math.sin(t*3.1),-1.75-.25*pull,1.18+.45*pull))
        cam_key(c,f+1,k+off,k+Vector((0,.12,0)),40,3.2,P.at(U[f]))
    return n
def lights_board(ramp=None):
    a=area('key',(-7,5,8),(0,0,0),5,1150,(1,.98,.95)); b=area('strip',(6,9,6),(0,0,0),9,800,(1,.94,.86),1.4); d=area('fill',(4,-9,7),(0,0,0),6,350,(.86,.93,1))
    return a,b,d
def shotC(n=120):
    """lights on: pull back to the whole map"""
    board(); c=camera(); w=world((.60,.68,.78),.55,(.93,.96,1)); L=lights_board(); E=[l.data.energy for l in L]; studio(z=-.75,back=60)
    P=Pulse([px(*p) for p in ROUTE],tail=.8,light=1.9); bg=[x for x in w.node_tree.nodes if x.type=='BACKGROUND'][0].inputs[1]
    s0=px(866,862); p0=s0+Vector((-.30,-2.0,1.65)); p1=Vector((-2.95,-5.2,24.6)); t1=Vector((-2.95,.05,0))
    for f in range(n):
        t=f/(n-1); r=eout(f/14,2); m=eout(f/62,3.2) if f<62 else 1
        for l,e in zip(L,E): key(l.data,'energy',e*(.02+.98*r),f+1)
        bg.default_value=.02+.55*r; bg.keyframe_insert('default_value',frame=f+1)
        P.key(f+1,P.len*(1-1e-4),max(0,1-f/26)); d=.35*max(0,t-.5)
        pos=lerp(p0,p1,m)+Vector((.0,0,-d)); tg=lerp(s0+Vector((0,.12,0)),t1,m)
        cam_key(c,f+1,pos,tg,lerp(40,50,m),lerp(3.2,11,m),lerp(s0,Vector((0,0,.08)),m),up=(0,1,0) if False else (0,.001,1))
    return n
def macro(tgt,off,lens,n,drift,fst=2.8):
    board(front=True); c=camera(); c.data.shift_x=-.19; world((.55,.60,.66),.5,(.9,.93,1))
    k=area('key',(-6,4,7),(0,0,0),5,900); s=area('strip',(5,9,5),(0,0,0),9,760,(1,.95,.88),1.2); t0=px(*tgt)
    for f in range(n):
        t=f/(n-1); e=eout(t,2.2)
        cam_key(c,f+1,t0+Vector(off)+Vector(drift)*(1-e),t0+Vector(drift)*.35*(1-e),lens,fst,t0); key(s,'location',(5-9*t,9,5),f+1)
    return n
def shotD1(n=60): return macro((965,1047),(-.22,-1.02,.80),46,n,(-.32,-.06,.06))
def shotD2(n=60): return macro((890,1152),(.18,-.86,.70),46,n,(.30,0,.08))
def shotD3(n=60): return macro((787,1147),(-.18,-1.02,.80),46,n,(0,-.32,.22))
R0=Q((1,0,0),90)
def orient(spin,roll): return Q((0,0,1),spin) @ Q((0,-1,0),-roll) @ R0
def face_rig():
    c=camera(); world((.62,.70,.80),.60,(.95,.97,1)); o=studio(z=-14,back=7)
    area('key',(-10,-13,11),(0,0,0),6,3000,(1,.98,.95)); area('fill',(12,-12,-3),(0,0,0),7,900,(.85,.92,1)); st=area('strip',(9,-9,9),(0,0,0),1.6,900,(1,.95,.88),9)
    return c,st
CX=-3.1   # camera x offset puts the board at ~2/3 of the frame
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
        d=21.5 if i<3 else lerp(21.5,28.76,k); d0=lerp(28.76,21.5,k) if i==0 else d
        cx=CX if i<3 else lerp(CX,CX*28.76/21.5,k); cx=lerp(CX*28.76/21.5,CX,k) if i==0 else cx
        cam_key(c,f+1,(cx,-d0,0),(cx,0,0),50); key(st,'location',(9-14*(g/60),-9,9),f+1)
    return n
def pxmatch():
    # screen: board portrait, camera d=28.76, lens 50 -> px per unit
    k=50/36*1920/28.68; cxs=960-CX*28.76/21.5*k; return k,cxs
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
def close(n,p0,p1,t0,t1,lens,fst,keyfrom,keyto,ke=2600,shift=-.17,amb=.22):
    c,k,r=totem_rig(); c.data.shift_x=shift; r.data.energy=300
    [x for x in bpy.context.scene.world.node_tree.nodes if x.type=='BACKGROUND'][0].inputs[1].default_value=amb
    k.data.energy=ke; k.data.size=k.data.size_y=2.4
    for f in range(n):
        t=f/(n-1); e=t*.6+.4*eout(t,2); tg=lerp(t0,t1,e); cam_key(c,f+1,lerp(p0,p1,e),tg,lens,fst,tg)
        kp=lerp(keyfrom,keyto,t); key(k,'location',kp,f+1); key(k,'rotation_euler',(tg-kp).to_track_quat('-Z','Y').to_euler(),f+1)
    return n
def shotG2(n=60): return close(n,(4.6,-5.2,2.6),(5.0,-4.7,3.9),(.75,-.75,4.1),(.75,-.75,5.2),48,2.2,(2.0,-4.6,12.5),(3.6,-3.4,12.5),1900,-.17,1.0)
def shotG3(n=60): return close(n,(6.6,-1.9,1.5),(6.4,-1.1,2.9),(.80,.10,1.35),(.80,-.10,2.7),50,2.8,(2.6,-6.5,6.0),(2.3,-3.0,9.5),1500,-.17,1.0)
def shotG4(n=60): return close(n,(-5.6,-9.5,6.0),(-2.2,-10.8,6.6),(-.1,0,8.35),(-.1,0,8.45),50,5.6,(-9,-8,14),(-7,-10,14),3000,-.17,1.0)
def shotH(n=120):
    """pull the board apart into its Gerber layers, side by side"""
    c=camera(); world((.62,.70,.80),.60,(.95,.97,1)); studio(z=-7.2,back=45)
    area('key',(-14,-16,13),(4,0,0),7,5200,(1,.98,.95)); area('strip',(-9,-12,2),(6,0,0),2,2600,(1,.94,.86),12); area('rim',(18,6,10),(5,0,0),6,1500,(.86,.93,1)); glint('goldlight',(-22,6,1),(5,0,0),24,12,5200,(1,.96,.9))
    r=bpy.data.objects.new('r',None); bpy.context.collection.objects.link(r); r.rotation_mode='QUATERNION'; r.location=(5.2,0,0)
    fr4=simple('fr4dark',(.40,.33,.19,1),.7)
    ink=simple('inkmatte',INK,.9,spec=.05)
    L=[('silk',ink,8.2),('mask',M_white(),4.1),('gold',M_gold(),0.),('body',fr4,-4.1),('backmask',M_white(),-8.2),('b_xianlin-south-gate',ink,-8.2)]
    ob=[(npmesh(k,m,r),z) for k,m,z in L]
    for f in range(n):
        t=f/(n-1)
        for i,(o,z) in enumerate(ob): key(o,'location',(0,0,z*eout((f-6)/40,3.6)),f+1)
        key(r,'rotation_quaternion',Q((0,0,1),lerp(-30,-57,eout((f-4)/44,3))-5*t)@R0,f+1)
        cam_key(c,f+1,(0,-36,3.2),(0,0,.1),44)
    return n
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
def shotP1(n=60):
    c=desk(); root,(frame,base),b,ctr,up,lean=stand(*LINE_L,'xianlin-library',False,False,yaw=-10); p0=frame.location.copy()
    for f in range(n): key(frame,'location',p0+up*fall(f,4,27,7.2),f+1); deskcam(c,f,n,4.4)
    return n
def shotP2(n=60):
    c=desk(); root,parts,b,ctr,up,lean=stand(*FLOAT_L,'xianlin-sanhao-pavilion',False,False,yaw=-10)
    for f in range(n): key(b,'location',ctr+up*fall(f,2,24,7.5),f+1); deskcam(c,f,n,4.7)
    return n
def shotP3(n=60):
    """same pair of feet: portrait map, flip, landscape gate"""
    c=desk(); root,(l,r),b,ctr,up,lean=stand(*PAIR_P,'xianlin-south-gate',True,True,yaw=-10); l0,r0=l.location.copy(),r.location.copy(); L=Q((1,0,0),-lean)
    s=.85*(1 if sum(v[0] for v in l.bound_box)<sum(v[0] for v in r.bound_box) else -1)
    for f in range(n):
        k=ease((f-14)/22,2.2); lift=math.sin(math.pi*max(0,min(1,(f-11)/29)))*3.4
        key(b,'location',ctr+up*(lift-(H-W)/2*k),f+1); key(b,'rotation_quaternion',L@orient(180*k,90*k),f+1)
        key(l,'location',l0+Vector((-s*k,0,0)),f+1); key(r,'location',r0+Vector((s*k,0,0)),f+1); deskcam(c,f,n,4.4)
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
def shotS1(n=60):
    c,s=table(); o,P=sheetmesh('sheet',0,0,176,250,print_mat('sheet','sheet.jpg')); w=P.copy(); w[:,2]+=.10*np.sin(P[:,0]*.35+.6)*np.cos(P[:,1]*.22)+.10
    a=curl(w,(8.8,-12.5),(1,-.75),-3.6,3.4); setco(o,a); o.rotation_euler=(0,0,math.radians(14))
    for f in range(n):
        t=f/(n-1); e=eout(t,1.7); cam_key(c,f+1,(-5.2-1.6*e,-22+1.5*e,17.5),(-5.0-.2*e,-1.4+2.4*e,0),36,8,(1,1,0)); key(s,'location',(15-24*t,17,12),f+1)
    return n
def shotS2(n=60):
    global HOOK
    x0,y0,x1,y1=map(float,open(ST+'peel.txt').read().split()); c,s=table(); o,P=sheetmesh('sheet',0,0,176,250,print_mat('sheet','hole.jpg'),60); k,K=sheetmesh('peel',x0,y0,x1,y1,print_mat('peel','peel.png',alpha=True),140); K[:,2]+=.012
    cx,cy=(x0+x1)/20-8.8,12.5-(y0+y1)/20; r=(x1-x0)/20; o.rotation_euler=(0,0,math.radians(9)); bpy.context.view_layer.update(); C=o.matrix_world@Vector((cx,cy,.0)); K[:,0]-=cx; K[:,1]-=cy
    def H_(f):   # near edge peels, the sticker lets go, then tips up to show its face
        a=ease(f/26,1.6); b=ease((f-19)/36,2.0); setco(k,curl(K,(0,0),(-.45,-.89),r*(1.04-.95*a+.62*b),1.05+2.2*b,amax=math.radians(66-30*b)))
        k.location=C+Vector((-.35*b,-.1*b,2.1*b)); k.rotation_euler=(math.radians(50*b),0,math.radians(9-13*b))
    HOOK=H_
    for f in range(n):
        t=f/(n-1); e=eout(t,1.6); cam_key(c,f+1,(C.x-4.0+.9*e,C.y-10.2,7.4-.6*e),(C.x-1.95,C.y,.8+.85*e),50,5.6,(C.x,C.y-.4,.4+1.6*ease((f-19)/36,2.))); key(s,'location',(C.x+9-9*t,C.y+13,9),f+1)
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
def shotK(n=120):
    c=camera(); world((.42,.50,.60),.55,(.95,.97,1)); studio(col=(.30,.36,.43),z=-6,back=26)
    area('key',(-8,-10,9),(0,0,0),5,1500,(1,.97,.93)); s=area('strip',(8,-9,4),(0,0,0),1.2,1100,(1,.96,.9),12); area('rim',(6,8,8),(0,0,0),4,900,(.85,.92,1)); area('soft',(-3,-6,11),(0,0,0),6,900,(1,.97,.92))
    o=coin()
    for f in range(n):
        g=f%60; k=ease(g/17,2.3); hold=max(0,(g-14)/46)
        a=(-360+360*k if f<60 else 180*k)+(-13+24*hold if g>14 or f>=60 else -13*k); a=a if f<60 or g>14 else 180*k+11-24*k
        key(o,'rotation_quaternion',Q((0,0,1),a)@Q((1,0,0),4*math.sin(f/19))@UP,f+1); key(s,'location',(9-10*(g/60),-9,4),f+1)
        t=f/(n-1); cam_key(c,f+1,(-1.75,-15.2+.7*t,1.1),(-1.75,0,.02),62,7,(0,0,0))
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
def shotL(n=120):
    """a green laser builds the totem from the deepest layer up, then the cube turns"""
    global HOOK
    glass_ok(); c=camera(); world((.42,.50,.60),.35,(.9,.95,1)); bowl(col=(.10,.13,.17)); area('key',(-14,-10,16),(0,0,5),6,900,(.9,.95,1)); area('rim',(12,12,10),(0,0,5),5,1500,(.75,.87,1)); area('edge',(11,-12,6),(0,0,5),1.4,320,(1,.97,.93),12); area('back',(-6,14,9),(0,0,5),2.,700,(.8,.9,1),10)
    for q in bpy.data.objects:
        if q.type=='LIGHT': q.visible_transmission=False
    cube,cl,P=crystal(); M=len(P); beam=emis('beam',(.05,1.,.22,1),7.); beam.cycles.emission_sampling='NONE'; me=bpy.data.meshes.new('beams'); bo=bpy.data.objects.new('beams',me); bpy.context.collection.objects.link(bo); me.materials.append(beam)
    gl=bpy.data.lights.new('gl','POINT'); gl.color=(.1,1,.3); gl.shadow_soft_size=.3; go=bpy.data.objects.new('gl',gl); bpy.context.collection.objects.link(go); go.visible_glossy=False; go.visible_transmission=False
    def H_(f):
        k=int(M*max(0,min(1,(f-3)/64))**1.05); X=P.copy(); X[k:]=(0,0,-40); cl.data.attributes['position'].data.foreach_set('vector',X.ravel()); cl.data.update_tag()
        me.clear_geometry(); on=3<=f<67; gl.energy=9. if on else 0.
        if on:
            rg=np.random.default_rng(f); ii=np.clip(k-rng_i(rg,k),0,M-1); V=[];Fc=[]
            for q in P[ii]:
                a=np.array([q[0]*.25,q[1]*.25,24.]); s=.011; b=len(V); V+=[tuple(a+(d*.05,0,0)) for d in(-1,1)]+[tuple(q+(d*s,0,0)) for d in(1,-1)]; Fc.append((b,b+1,b+2,b+3))
            me.from_pydata(V,[],Fc); go.location=(P[ii[0]][0],P[ii[0]][1],P[ii[0]][2]+.2)
        me.update()
    HOOK=H_
    for f in range(n):
        t=f/(n-1); a=math.radians(-30+16*t+26*ease((f-62)/58,1.8)); key(c.data,'shift_x',-.205,f+1); d=36.5-2.5*eout(t); cam_key(c,f+1,(d*math.sin(a),-d*math.cos(a),10.2-1.6*t),(0,0,5.0),58)
    return n
def rng_i(rg,k): return rg.integers(0,2600,7)
def shotJ(n=130):
    """everything together at true relative scale: totem, crystal, all four boards and the shared front, stands, stickers, medals"""
    glass_ok(); root,obs=totem(2.); c=camera(); c.data.clip_end=2000; world((.62,.70,.80),.75,(.95,.97,1)); bowl()
    area('key',(-26,-32,38),(2,0,7),13,36000,(1,.97,.92)); area('rim',(36,8,30),(2,4,8),12,15000,(.82,.91,1)); area('front',(8,-46,18),(2,0,4),13,8000,(1,.98,.96))
    root.location=(.6,11.,0); rz=9.4; r=rbox('riser',23.,9.,rz,.25,simple('riser',(.50,.56,.62,1),.7,spec=.2)); r.location=(15.2,7.6,rz/2)
    stand(['倒 U 形外框.001','薄底座.001'],'PCB · 展示参考.001','zhanyou-totem',False,True,(-15.8,1.6,0),13); stand(*FLOAT_L,'xianlin-library',False,False,(-5.6,.2,0),7)
    stand(*LINE_L,'xianlin-sanhao-pavilion',False,False,(9.4,7.2,rz),-6); stand(['半框托架.001','圆盘.001'],'PCB · 展示参考.004','zhanyou-totem',True,True,(21.2,7.4,rz),-12); stand(['左脚.002','右脚.002'],'PCB · 展示参考.008','xianlin-south-gate',False,False,(8.0,-1.0,0),-5)
    crystal((20.4,-1.6,0),-24,.0062)
    o,P=sheetmesh('sheet',0,0,176,250,print_mat('sheet','sheet.jpg'),80); P2=P.copy(); P2[:,2]=-.028*P[:,0]**2; setco(o,P2); o.rotation_euler=(math.radians(83),0,math.radians(9)); o.location=(-11.4,13.5,12.45)
    for x,y,yaw,bk in((-10.6,-6.2,10,0),(.9,-7.2,-3,180)): m=coin('coin%d'%bk); m.location=(x,y,CR+.02); m.rotation_quaternion=Q((0,0,1),yaw)@Q((1,0,0),-7)@Q((0,0,1),bk)@UP
    for f in range(n):
        t=f/(n-1); a=eout(t,1.8); d=lerp(94,87,a); e=math.radians(lerp(15.5,13.5,a)); az=math.radians(lerp(-11,-1,a)); tg=(2.9,0,11.1)
        cam_key(c,f+1,(tg[0]+d*math.sin(az)*math.cos(e),tg[1]-d*math.cos(az)*math.cos(e),tg[2]+d*math.sin(e)),tg,56)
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
