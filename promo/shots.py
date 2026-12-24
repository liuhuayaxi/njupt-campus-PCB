# blender -b -P shots.py -- SHOT [--step N] [--scale PCT] [--spp N] [--frames a,b,c]
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
from plan import *
from mathutils import Quaternion
B=15  # frames per beat (120 BPM @30fps)
DARK=dict(c=(.10,.16,.26),strength=.05)
def glint(name,loc,tgt,size,sy,e,col=(1,.93,.84)):
    a=area(name,loc,tgt,size,e,col,sy); a.visible_diffuse=False; return a
ROUTE=[(724,1738),(719,1726),(718,1700),(718,1450),(718,1226),(722,1213),(735,1212),(786,1212),(836,1212),(850,1206),(853,1190),(852,1150),(854,1096),(866,1062),(898,985),(908,945),(914,900),(912,872),(906,858),(893,852),(880,857),(866,862)]
# drone pose over the south gate, solved from 12 landmarks in the aerial clip: x y z pitch yaw roll focal_px, first and last frame
POSE0=(.1288,-4.6456,.8259,.2102,.0297,.0006,1594.36); POSE1=(.1201,-4.8071,.8587,.2115,.0294,.0005,1594.36)
def ray(p): return Vector((math.sin(p[4])*math.cos(p[3]),math.cos(p[4])*math.cos(p[3]),-math.sin(p[3])))
def pose_cam(k):
    p=[a+(b-a)*k for a,b in zip(POSE0,POSE1)]; return Vector(p[:3]),ray(p),p[6]*36/1920
def stop_poses():
    """camera at the start and end of each stop, solved against the real clips -> name: (pose, pose, focal px, subject distance)"""
    import city as Y
    g=px(*Y.GATE); lb=px(786,1136); t=px(866,862); f=1450.; s=Y.TOTEM; Z=Y.TOP; o={}
    q=lambda D,h:(g.x+.0025*D,g.y-.060-D,Z+.012,math.atan((540-h)/f),0.); o['R_gate']=(q(.487,662),q(.400,655),f,.45)
    q=lambda D,h,cx:(lb.x-(cx-960)/f*D,lb.y-.112-D,Z+.100,math.atan((540-h)/f),0.); o['R_lib']=(q(.5146,492,915),q(.458,507,900),f,.50)
    o['R_teach']=((.1987,-2.0118,.6234,.8512,.0162),(.2001,-2.0913,.5667,.7176,-.0100),1400.,.95)
    A,B_=(.8001,-8.614,5.8119,-.1240,-.1191),(1.956,-8.2501,5.3026,.1462,-.2596); w=lambda k:[a+(b-a)*k for a,b in zip(A,B_)]; v=lambda p:(t.x+s*p[0],t.y+s*p[1],Z+s*p[2],p[3],p[4]); o['R_totem']=(v(w(1.02)),v(w(.18)),3053.,s*7.7)   # played backwards: the crane rises to the dove
    return o
def shotB(n=B_LEN):
    """one take: the aerial has just turned into the board, components rise on their footprints; the signal runs from the south gate to
    Zhanyou square and the camera stops where the real footage was filmed; then daybreak, a flight north, and everything sinks back into the bare board"""
    import city as Y
    board(); parts=Y.city(1.); c=camera(); w=world((.56,.64,.74),.03,(.9,.94,1)); studio(col=(.40,.47,.55),z=-.75,back=60); bgs=[x for x in w.node_tree.nodes if x.type=='BACKGROUND'][0].inputs[1]
    nl=[glint('g',(0,9,4.5),(.5,0,0),20,1.6,215),glint('g2',(-9,1,3.5),(0,0,0),2,10,40,(.6,.78,1)),area('moon',(-6,3,6),(0,0,0),5,240,(.50,.66,1))]
    dl=[area('key',(-6,3,7),(0,0,0),3.5,560),area('strip',(5,9,5),(0,0,0),9,420,(1,.95,.88),1.2),area('fill',(3,-9,5),(0,0,0),6,150,(.9,.95,1)),area('wide',(-7,5,16),(0,0,0),8,1500,(1,.98,.95))]
    t=px(866,862); g=px(*Y.GATE); lb=px(786,1136); keep=[]
    for nm,loc,to,sz,e,cl in (('ts',(t.x-.22,t.y-.30,.10),(t.x,t.y,.30),.10,2.1,(1.,.93,.84)),('tr',(t.x+.25,t.y+.12,.55),(t.x,t.y,.32),.12,.70,(.55,.72,1.)),('gs',(g.x,g.y-.02,.09),(g.x,g.y-.02,.3),.20,.10,(1.,.74,.44)),('ls',(lb.x,lb.y-.42,.13),(lb.x,lb.y,.14),.40,.34,(1.,.80,.58))):
        a=area(nm,loc,to,sz,e,cl); a.visible_glossy=False; nl.append(a)
    P=Pulse([px(*p) for p in ROUTE],tail=.60,w=.0075,light=.34)
    # when the signal is where
    def arc(q): v=px(*q); return min(zip([(p-v).length for p in P.P],P.L))[1]
    K=[(LOCK+6,0.)]
    for nm,cl,b,m,q in STOPS: K+=[(b+4,arc(q)),(b+m-10,arc(q)+(.16 if cl=='R_teach' else .03 if cl!='R_totem' else 0.))]
    K[-1]=(K[-1][0],P.len); K[-2]=(K[-2][0],P.len)
    def U(f):
        for (a,x),(b,y) in zip(K,K[1:]):
            if f<b: return x+(y-x)*ease((f-a)/(b-a),1.5)
        return P.len
    # camera: hermite through (frame, position, target, focal px, f-stop, focus distance)
    SP=stop_poses(); W=[]; p0,d0,L0=pose_cam(1.); W.append((LOCK-1,p0,p0+d0*2.2,1594.,9.,2.2,0))
    def add(f,pos,tg,fp,fs,fd=None): pos,tg=Vector(pos),Vector(tg); W.append((f,pos,tg,fp,fs,fd or (tg-pos).length,0))
    def stop(k):
        nm,cl,b,m,_=STOPS[k]; a,z,fp,D=SP[cl]; fs=dict(R_gate=5.6,R_teach=6.3,R_lib=5.,R_totem=9.)[cl]
        for f,p,e in((b,a,1),(b+m,z,2)): p_=Vector(p[:3]); W.append((f,p_,p_+ray(p)*D,fp,fs,D,e))
    add(150,(.13,-4.02,.40),(.13,-2.3,.14),1500,6.); stop(0); add(296,(g.x,g.y+.02,.125),(g.x,g.y+1.,.16),1430,4.,.6); stop(1); add(440,(.36,-1.62,.33),(.42,-.62,.14),1430,4.5); stop(2)
    add(582,(.62,-.72,.52),(.78,.35,.18),1500,5.); stop(3); add(744,(.10,-.62,.86),(.42,.62,.12),1500,6.); add(812,(-.18,-.42,.98),(.10,.78,.12),1450,7.); add(884,(.42,.42,.94),(.74,1.82,.12),1450,7.); add(960,(-.02,.72,1.10),(.16,2.12,.10),1450,7.); add(1010,(-.05,.55,1.5),(.10,1.7,.05),1450,8.)
    def hermite(f):
        i=max(j for j,q in enumerate(W) if q[0]<=f); i=min(i,len(W)-2); a,b=W[i],W[i+1]; h=b[0]-a[0]; s=(f-a[0])/h
        def tan(j,c_):
            q=W[j]
            if q[6]==1: return (W[j+1][c_]-q[c_])/(W[j+1][0]-q[0])
            if q[6]==2: return (q[c_]-W[j-1][c_])/(q[0]-W[j-1][0])
            if j==0: return (q[c_]-q[c_])
            return (W[j+1][c_]-W[j-1][c_])/(W[j+1][0]-W[j-1][0])*(1. if j<len(W)-1 else 0) if j<len(W)-1 else q[c_]-q[c_]
        o=[]
        for c_ in(1,2,3,4,5): m0,m1=tan(i,c_)*h,tan(i+1,c_)*h; o.append(a[c_]*(2*s**3-3*s*s+1)+m0*(s**3-2*s*s+s)+b[c_]*(3*s*s-2*s**3)+m1*(s**3-s*s))
        return o
    E0=960; e0=hermite(E0); T1=Vector((0,0,.0)); P1=Vector((0,-.02,DP)); v0=e0[0]-e0[1]; v1=P1-T1
    for f in range(n):
        if f<LOCK: pos,d,L=pose_cam((180-LOCK+f)/180); cam_key(c,f+1,pos,pos+d*2.2,L,9.,2.2)
        elif f<=E0: pos,tg,fp,fs,fd=hermite(f); cam_key(c,f+1,pos,tg,fp*36/1920,fs,fd)
        else:
            q=ease((f-E0)/150,1.7); ln=v0.length*(v1.length/v0.length)**q; dr=v0.normalized().lerp(v1.normalized(),q).normalized(); tg=e0[1].lerp(T1,q); cam_key(c,f+1,tg+dr*ln,tg,lerp(1450*36/1920,50,q),lerp(7.,14.,q),ln,up=Vector((0,0,1)).lerp(Vector((0,1,0)),ease(q*1.25,1.5)))
        P.key(f+1,U(f),(.4+.6*ease((f-LOCK)/16))*ease((f-LOCK)/8)*(1-ease((f-712)/40)) if f>=LOCK else 0.)
    # night to day
    D0,D1=704,792
    for f in range(D0-1,D1+2,3):
        q=ease((f-D0)/(D1-D0),1.6); Y.night_key(f+1,1-ease((f-D0)/(D1-D0)*1.25,2.)); bgs.default_value=.03+.40*q; bgs.keyframe_insert('default_value',frame=f+1)
    for a,on in [(a,0) for a in nl]+[(a,1) for a in dl]:
        e=a.data.energy
        for f in range(D0-1,D1+2,3): q=ease((f-D0)/(D1-D0),1.6); key(a.data,'energy',e*(q if on else 1-q),f+1)
    # components rise behind the wave that turns the aerial into the board, and sink again at the end
    sp=lambda x,y:540-1594.36*((Vector((x,y,.08))-p0).dot(d0.cross(Vector((0,0,1))).normalized().cross(d0))/max(.05,(Vector((x,y,.08))-p0).dot(d0)))
    wave=[1080*1.12-1080*1.34*ease((k-92)/82,1.8) for k in range(72,200)]; rg=np.random.default_rng(3)
    for o,x,y in parts:
        yb=sp(x,y); s0=next((k for k,v in enumerate(wave) if v<=yb),100); z=o.location.z; big=o.name.startswith('totem'); dp=.40 if big else .24; s0+=rg.uniform(-3,3); s1=1040+7.*math.hypot(x-.1,y+.2)+rg.uniform(0,10)
        for f in range(0,17): u=f/16; e=0 if u<=0 else 1+2.0*(u-1)**3+1.0*(u-1)**2; key(o,'location',(o.location.x,o.location.y,z-dp*(1-e)),s0+f+1)
        for f in range(0,29,2): key(o,'location',(o.location.x,o.location.y,z-dp*ease(f/28,1.7)),s1+f+1)
    # place names: floating letters, lit from within by night, plain ink by day. No poles
    lit=bpy.data.materials.new('sign_n'); q=N(nodes(lit)); q('ShaderNodeOutputMaterial',{0:q('ShaderNodeEmission',{0:(1.,.90,.76,1),1:1.0}).outputs[0]}); lit.cycles.emission_sampling='NONE'; ink=simple('letters',(.72,.022,.012,1),.30,spec=.5)
    def name(s,size,loc,tilt,mat,f0,f1,yaw=0.):
        o=Y.text3d(s,size,mat,size*.035,'medium'); o.rotation_euler=(math.radians(tilt),0,math.radians(yaw)); loc=Vector(loc)
        for f in range(f0-1,f0+23): e=1-(1-max(0,min(1,(f-f0)/20)))**3; key(o,'location',loc-Vector((0,0,size*.55*(1-e))),f+1); key(o,'scale',(max(.001,min(1,(f-f0)/7+.0)),)*3 if f<f0+7 else (1,1,1),f+1)
        for f in range(f1,f1+12): e=max(.001,1-ease((f-f1)/11,2.)); key(o,'scale',(e,)*3,f+1)
    def at(cl,which,sx,sy,D):   # world point that lands on a given screen position from a solved pose
        a,z,fp,_=SP[cl]; p=(a,z)[which]; d=ray(p); rr=d.cross(Vector((0,0,1))).normalized(); u=rr.cross(d); return Vector(p[:3])+(d+rr*((sx-960)/fp)+u*((540-sy)/fp))*D
    b=[s[2] for s in STOPS]; name('南大门',.050,at('R_gate',0,1470,196,.50),90,lit,b[0]-26,b[0]+92); name('教学楼',.070,at('R_teach',0,470,470,.50),46,lit,b[1]-20,b[1]+100); name('图书馆',.046,at('R_lib',0,1490,440,.50),90,lit,b[2]-22,b[2]+98); name('战邮广场',.0128,at('R_totem',1,1500,650,SP['R_totem'][3]),84,lit,b[3]-8,b[3]+110,4)
    for s,x,y,z,f0 in (('鼎山',705,905,.34,748),('南三食堂',903,640,.24,800),('桂苑',955,452,.24,826),('体育馆',598,600,.30,842),('北操',553,473,.16,858)): v=px(x,y); name(s,.185,(v.x,v.y,.08+z),58,ink,f0,1022)
    return n
def lights_board(ramp=None):
    a=area('key',(-7,5,8),(0,0,0),5,1150,(1,.98,.95)); b=area('strip',(6,9,6),(0,0,0),9,800,(1,.94,.86),1.4); d=area('fill',(4,-9,7),(0,0,0),6,350,(.86,.93,1))
    return a,b,d
def cr(P,u):   # Catmull-Rom through points
    n=len(P)-1; u=max(0.,min(n-1e-6,u)); i=int(u); s=u-i; a,b,c,d=(Vector(P[max(0,min(n,j))]) for j in(i-1,i,i+1,i+2)); return .5*((2*b)+(c-a)*s+(2*a-5*b+4*c-d)*s*s+(3*b-a-3*c+d)*s**3)
def dwell(x,k=.10): i=math.floor(x); s=x-i; return i+s-k*math.sin(2*math.pi*s)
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
        i=min(3,f//60); g=f-60*i; g=max(0,g-9) if i==0 else g; k=ease(g/sp,2.4); wob=2.6*(1-eout((g-sp)/40,2)) if g>sp else 2.6*k
        land=0. if i<3 else 1.
        if i==0: spin,roll=180*k,90*k
        elif i<3: spin,roll=180+360*k,90.
        else: spin,roll=180+360*k,90*(1-k)
        settle=eout((g-sp)/36,2) if g>sp else 0
        q=orient(spin+(3.2*(1-settle) if g>=sp else 3.2*k),roll); key(r,'rotation_quaternion',q,f+1)
        for j,o in enumerate(inks): key(o,'hide_render',j!=(i if k>.5 or i==0 else i-1),f+1)
        d=lerp(DP,DL,k) if i==0 else DL if i<3 else lerp(DL,DP,k)
        cam_key(c,f+1,(0,-d,0),(0,0,0),50); key(st,'location',(9-14*(.5-.5*math.cos(math.pi*f/60)),-9,9),f+1)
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
def decal(objs,img,p0,R,up,look,lens):
    """dress these objects in a picture projected from p0, unlit, so that from p0 they vanish into it -> socket: the height up to which they show their real material instead"""
    lv=[]
    for m in {s.material for o in objs for s in o.material_slots if s.material}:
        nt=m.node_tree; out=[x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'][0]; src=out.inputs[0].links[0].from_socket; n=N(nt); P=n('ShaderNodeNewGeometry').outputs['Position']; q=n('ShaderNodeVectorMath',{0:P,1:tuple(-p0)},operation='ADD').outputs[0]
        dot=lambda v:n('ShaderNodeVectorMath',{0:q,1:tuple(v)},operation='DOT_PRODUCT').outputs['Value']; d=dot(look); u=n.math('MULTIPLY_ADD',n.math('DIVIDE',dot(R),d),lens/36,.5); v=n.math('MULTIPLY_ADD',n.math('DIVIDE',dot(up),d),lens/36*16/9,.5)
        t=n('ShaderNodeTexImage',{0:n('ShaderNodeCombineXYZ',{0:u,1:v}).outputs[0]}); t.image=img; t.extension='EXTEND'; z=n('ShaderNodeValue'); z.outputs[0].default_value=-9.
        k=n.math('MINIMUM',n.math('MAXIMUM',n.math('DIVIDE',n.math('SUBTRACT',z.outputs[0],n('ShaderNodeSeparateXYZ',{0:P}).outputs[2]),2.2),0.),1.); nt.links.new(n('ShaderNodeMixShader',{0:k,1:n('ShaderNodeEmission',{0:t.outputs[0],1:1.}).outputs[0],2:src}).outputs[0],out.inputs[0]); lv.append(z.outputs[0])
    return lv
def outline(ink,q,K_,v0,keep):
    """filled silhouette of the printed artwork as a flat mesh standing in the x-z plane (totem units, foot of the column at the origin); keep(u,v) picks the part"""
    import cv2; from mapbox_earcut import triangulate_float64
    P=np.empty(len(ink.vertices)*3,np.float32); ink.vertices.foreach_get('co',P); M=np.array(q.to_matrix()); P=P.reshape(-1,3)@M.T; u,v=P[:,0]*K_,P[:,2]*K_-v0; s=60.; W,H=1000,1000; X=np.c_[u*s+W/2,H-60-v*s]; im=np.zeros((H,W),np.uint8)
    for f in ink.polygons:
        i=list(f.vertices)
        if keep(u[i].mean(),v[i].mean()): cv2.fillPoly(im,[np.round(X[i]*8).astype(np.int32)],255,cv2.LINE_8,3)
    im=cv2.morphologyEx(im,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); V=[];F=[]
    for c in cv2.findContours(im,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]:
        c=cv2.approxPolyDP(c,.8,True)[:,0].astype(float)
        if len(c)<4: continue
        t=triangulate_float64(c,np.array([len(c)],np.uint32)).reshape(-1,3); b=len(V); V+=[((x-W/2)/s,0.,(H-60-y)/s) for x,y in c]; F+=[tuple(int(k)+b for k in q_) for q_ in t]
    me=bpy.data.meshes.new('cut'); me.from_pydata(V,[],F); me.update(); me.materials.append(simple('cutout',(.1,.1,.1,1),1.)); return me
def vkey(socks,v,f):
    for s in socks: s.default_value=v; s.keyframe_insert('default_value',frame=f)
def hermite(K,f):
    """K: (frame, values, tangent or None) -> values at f; tangents default to Catmull-Rom"""
    i=max(j for j,q in enumerate(K[:-1]) if q[0]<=f); a,b=K[i],K[i+1]; h=b[0]-a[0]; s=(f-a[0])/h
    def tan(j):
        if K[j][2] is not None: return K[j][2]
        return [(y-x)/(K[j+1][0]-K[j-1][0]) for x,y in zip(K[j-1][1],K[j+1][1])]
    return [A*(2*s**3-3*s*s+1)+m*h*(s**3-2*s*s+s)+B_*(3*s*s-2*s**3)+q*h*(s**3-s*s) for A,B_,m,q in zip(a[1],b[1],tan(i),tan(i+1))]
def shotG(n=RENDER['G']):
    """what looks like the printed board is the totem itself, standing in front of the board with the picture projected on it from where the camera starts. Nothing but the
    camera moves: parallax pulls the column off the print, colour climbs it, and what stays behind on the board is its shadow, because the lamp hangs where the camera was.
    Then one full turn round the column, climbing and closing in; for REALN frames the camera flies the path of a real clip"""
    sc=bpy.context.scene; root,obs=totem(); c=camera(); c.data.clip_end=2000; w=world((.62,.70,.80),2.4,(.93,.96,1)); bg=[x for x in w.node_tree.nodes if x.type=='BACKGROUND'][0].inputs[1]; fl=bowl(R=170); lg=math.log
    R=Vector((math.sin(PHI),math.cos(PHI),0)); A_=Vector((-math.cos(PHI),math.sin(PHI),0)); up=Vector((0,0,1)); psi=90-math.degrees(PHI); p0,t0,L0=matchcam(); GAP=6.2; art=8.8981/890
    kp_,_=pxmatch(); K_=kp_*(60+GAP)*36/(1920*L0); Cb=p0+A_*(60+GAP+T*K_/2); zf=Cb.z-8.8981/2*K_-.02   # the board further back and larger: the same picture from p0
    b=board(back='zhanyou-totem',front=False); b.rotation_quaternion=Matrix((R,A_,up)).transposed().to_quaternion()@orient(540,0); b.scale=(K_,)*3; b.location=Cb; parts=[o for o in b.children]; fl.location=(0,0,zf)
    ped=rbox('ped',1.75,1.75,-zf,.05,simple('ped',(.20,.22,.25,1),.6)); ped.location=(0,0,zf/2)
    sl=bpy.data.lights.new('sun','SPOT'); sl.spot_size=math.radians(84); sl.spot_blend=.6; sl.shadow_soft_size=.30; sl.color=(1.,.965,.92); so=bpy.data.objects.new('sun',sl); bpy.context.collection.objects.link(so); so.location=p0; so.rotation_euler=(-A_).to_track_quat('Z','Y').to_euler(); E0,E1=58000,150000
    k1=area('key',(0,0,1),(0,0,0),5.,0); k2=area('key2',(0,0,1),(0,0,0),5.5,0,(1,.97,.92)); rim=area('rim',(14,4,13),(0,0,6),6,0,(.80,.90,1))
    # plate: the board alone, seen from p0
    sl.energy=E0; cam_key(c,1,p0,t0,L0,16.,60.); sc.frame_set(1); rs=sc.render; im_=rs.image_settings; keep=(rs.filepath,im_.file_format,rs.use_motion_blur,sc.cycles.samples); pf=BUILD+f'plate_{os.getpid()}.exr'
    for o in obs+[ped]: o.hide_render=True
    rs.filepath=pf; im_.file_format='OPEN_EXR'; rs.use_motion_blur=False; sc.cycles.samples=max(32,sc.cycles.samples); c.data.dof.use_dof=False; bpy.ops.render.render(write_still=True); img=bpy.data.images.load(pf); img.pack(); os.remove(pf); rs.filepath,im_.file_format,rs.use_motion_blur,sc.cycles.samples=keep; im_.color_depth='8'
    for o in obs+[ped]: o.hide_render=False
    lv=decal(obs+[ped],img,p0,R,up,A_,L0)
    # the printed dove was drawn from another side than the column, so a cut-out of the print, which only the lamp can see, throws that part of the shadow
    dove=[o for o in obs if '信鸽' in o.name]; cut=bpy.data.objects.new('cut',outline(b['ink'].data,orient(540,0),K_,0.,lambda u,v:v>(445-312)*art*K_)); bpy.context.collection.objects.link(cut); cut.rotation_euler=(0,0,math.radians(psi))
    for a_ in('camera','diffuse','glossy','transmission','volume_scatter'): setattr(cut,'visible_'+a_,False)
    for o in dove: o.visible_shadow=False
    cm=bpy.data.materials.new('cutm'); nc=N(nodes(cm)); cv=nc('ShaderNodeValue'); nc('ShaderNodeOutputMaterial',{0:nc('ShaderNodeMixShader',{0:cv.outputs[0],1:nc('ShaderNodeBsdfTransparent').outputs[0],2:nc('ShaderNodeBsdfDiffuse',{0:(0,0,0,1)}).outputs[0]}).outputs[0]}); cut.data.materials.clear(); cut.data.materials.append(cm)
    def rel(f): P,T_,L=crystal_cam(f); s=1/.8; z=lambda v:(v[2]-1.005)*s; a=Vector((P[0]*s,P[1]*s,z(P)-z(T_))); return [math.degrees(math.atan2(a.y,a.x))-360,math.degrees(math.asin(a.z/a.length)),lg(a.length),0.,-LIFT*s,z(T_),lg(L),0.]
    def air(k): q=real_pose(k); P=Vector(q[:3]); d=ray(q); D=8.55; tg=P+d*D; return [math.degrees(math.atan2(-d.y,-d.x))-360,math.degrees(math.asin(-d.z)),lg(D),*tg,lg(REALF*36/1920),0.]
    dif=lambda F,x:[(q-p_)/.5 for p_,q in zip(F(x),F(x+.5))]; at=lambda az,el,d,t,L:[az,el,lg(d),*t,lg(L),0.]
    C0=[-math.degrees(PHI),0.,lg(60.),*t0,lg(L0),0.]
    K=[(0,C0,[0.]*8),(MOVE0,C0,[0.]*8),(82,at(-84,9,41,A_*2.9+up*3.9,50),None),(110,at(-95,7,37,A_*2.1+up*4.2,50),None),(148,at(-130,5,26,up*4.6,50),None),(186,at(-220,8,20,up*4.6,52),None),(224,at(-346,10,13.5,up*4.7,55),None),(REAL0,air(0),dif(air,0)),(REAL0+REALN,air(REALN),dif(air,REALN-.5)),(GEND,rel(0),dif(rel,0))]
    global HOOK
    solid=lambda f:[setattr(o,'visible_diffuse',f>=INK0) for o in obs+[ped]]; HOOK=solid
    for f in range(n):
        v=rel(f-GEND) if f>=GEND else air(f-REAL0) if REAL0<=f<=REAL0+REALN else hermite(K,f); az,el=math.radians(v[0]),math.radians(v[1]); D=math.exp(v[2]); tg=Vector(v[3:6]); e=Vector((math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el))); uv=Vector((-math.sin(el)*math.cos(az),-math.sin(el)*math.sin(az),math.cos(el)))
        cam_key(c,f+1,tg+e*D,tg,math.exp(v[6]),lerp(16.,7.1,ease((f-20)/60)) if f<REAL0+REALN else lerp(6.3,16.,ease((f-REAL0-REALN)/50)),(tg+e*D-Vector((0,0,min(tg.z,7.)))).length-.6 if f>MOVE0 else D,up=uv,roll=v[7])
        dim=ease((f-INK0+6)/52,1.5); o_=ease((f-128)/52,1.6); key(sl,'energy',lerp(E0,E1,dim)*(1-o_),f+1); key(sl,'spot_size',math.radians(lerp(84,42,dim)),f+1); vkey(lv,lerp(zf-.1,12.6,ease((f-INK0)/(INK1-INK0),1.35)),f+1); vkey([cv.outputs[0]],ease((f-MOVE0)/26),f+1)
        bg.default_value=lerp(lerp(2.4,.10,dim),.62,o_); bg.keyframe_insert('default_value',frame=f+1); gone=A_*(60*ease((f-116)/66,1.7)); key(b,'location',Cb+gone,f+1); key(cut,'location',Cb-A_*(T*K_/2+.03)+gone,f+1)   # later the board glides back into the dark to let the camera pass
        q=ease((f-REAL0-REALN+14)/64,1.6)
        for lt,da,pw in((k1,54,3800*o_*(1-q)),(k2,-44,3600*q)): a=az+math.radians(da); kp=Vector((14*math.cos(a),14*math.sin(a),13.5)); key(lt,'location',kp,f+1); key(lt,'rotation_euler',(Vector((0,0,5.6))-kp).to_track_quat('-Z','Y').to_euler(),f+1); key(lt.data,'energy',pw,f+1)
        a=az+math.radians(152); key(rim,'location',(14*math.cos(a),14*math.sin(a),13),f+1); key(rim,'rotation_euler',(Vector((0,0,6))-Vector((14*math.cos(a),14*math.sin(a),13))).to_track_quat('-Z','Y').to_euler(),f+1); key(rim.data,'energy',lerp(1500*ease((f-36)/40),3600,o_),f+1)
        off=f>=REAL0+53; key(fl,'location',(0,0,0 if off else zf),f+1); key(ped,'hide_render',off,f+1)
        for o in parts+[cut]: key(o,'hide_render',f>=182,f+1)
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
def curl_peel(L,o,d,front,R,am):
    """L: flat vertices. Everything behind the peel front has left the liner: it rolls up a cylinder of radius R, then runs straight at angle am"""
    u=(L[:,:2]-o)@d; s=np.maximum(0.,front-u); a=np.minimum(s/R,am); ex=np.maximum(0.,s-am*R); X=L.copy(); un=front-R*np.sin(a)-ex*math.cos(am); X[:,:2]+=np.where(s>0,un-u,0.)[:,None]*d; X[:,2]+=R*(1-np.cos(a))+ex*math.sin(am); return X
def shotS(n=RENDER['S']):
    """a thin printed sheet. The crest is peeled from one corner, lets go and turns to face us; the others start to tremble, harder and harder, burst off the sheet all at once, hang, and fly back to their places; the camera follows them in, onto the crest"""
    global HOOK
    c=camera(); world((.62,.70,.80),.62,(.95,.97,1)); studio(z=-30,back=34); area('key',(-24,-34,30),(0,0,0),14,17000,(1,.98,.95)); st=area('strip',(24,-30,18),(0,0,0),4,5200,(1,.96,.9),26); area('fill',(20,-40,-20),(0,0,0),16,5000,(.88,.94,1))
    nl_=area('near',(-10,-84,16),(0,-58,0),12,1.,(1,.99,.98)); nl_.visible_glossy=False
    root=bpy.data.objects.new('root',None); bpy.context.collection.objects.link(root); root.rotation_mode='QUATERNION'
    blank,P=sheetmesh('blank',0,0,176,250,print_mat('blank','blank.jpg'),50); blank.parent=root; blank.shape_key_add(name='flat'); kb=blank.shape_key_add(name='bend'); Z=P.copy(); Z[:,2]=.011*P[:,0]**2-.0025*P[:,1]**2; kb.data.foreach_set('co',Z.ravel())
    d=np.load(ST+'stickers.npz'); m=print_mat('vinyl','sheet.jpg'); rim=simple('rim',(.90,.90,.885,1),.34); items=[]; rg=np.random.default_rng(5)
    for k in range(int(d['n'])):
        v=d[f'v{k}']; f=d[f'f{k}']; lo,hi=v.min(0),v.max(0); ce=(lo+hi)/2; C=Vector((ce[0]/10-8.8,12.5-ce[1]/10,0)); L=np.c_[(v[:,0]-ce[0])/10,(ce[1]-v[:,1])/10,np.zeros(len(v))].astype(np.float32)
        me=bpy.data.meshes.new(f's{k}'); me.from_pydata(L.tolist(),[],f.tolist()); uv=me.uv_layers.new(name='UVMap'); vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi); uv.data.foreach_set('uv',np.c_[v[vi,0]/176,1-v[vi,1]/250].ravel().astype(np.float32)); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(m); me.materials.append(rim)
        o=bpy.data.objects.new(f's{k}',me); bpy.context.collection.objects.link(o); o.parent=root; o.rotation_mode='QUATERNION'; so=o.modifiers.new('t','SOLIDIFY'); so.thickness=.010; so.offset=-1; so.use_rim=False; so.material_offset=1
        items.append(dict(obj=o,C=C,L=L,ce=ce,sz=float(max(hi-lo))/10))
    hero=min(range(len(items)),key=lambda k:np.hypot(items[k]['ce'][0]-26,items[k]['ce'][1]-148)); order=sorted([k for k in range(len(items)) if k!=hero],key=lambda k:items[k]['C'].length); rk={k:i for i,k in enumerate(order)}
    for k,q in enumerate(items):
        th=math.radians(232) if k==hero else rg.choice([math.radians(a) for a in(215,325,232,308)]); q['d']=dd=np.array([math.cos(th),math.sin(th)]); u=q['L'][:,:2]@dd; q['o']=dd*u.min(); q['U']=float(np.ptp(u)); q['uc']=float(-u.min()); q['R']=.42 if k==hero else .30; q['am']=math.radians(84 if k==hero else 66); q['r']=[rg.uniform(-1,1) for _ in range(3)]+[rg.uniform(.85,1.2)]
        q['t0'],q['t1']=(PEEL0,PEEL1) if k==hero else (BURST-3,BURST+.12*rk[k]); q['tr']=RHERO if k==hero else RETURN+RSTEP*rk[k]; q['w']=[rg.uniform(1.15,1.75),rg.uniform(1.3,1.9),rg.uniform(0,6.3),rg.uniform(0,6.3)]
    def state(k,f):
        """-> peel progress 0..1 while on the liner, then seconds since it let go"""
        q=items[k]
        if f>=q['tr']: return .24*max(0.,1-(f-q['tr'])/8)**1.5,0.   # back on the liner: the last corner is pressed flat
        if k==hero: return peel(f,q['t0'],q['t1']),max(0.,f-q['t1'])
        s=shake(f,k); return s*(.05+.27*(.5+.5*math.sin(q['w'][0]*f+q['w'][2]))**1.4),max(0.,f-q['t1'])
    def shake(f,k):   # 0..1, starts near the empty crest and spreads outwards while it builds
        d=(items[k]['C']-items[hero]['C']).length; return ease((f-SHAKE0-1.1*d)/(BURST-SHAKE0-1.1*d-2),1.5)**1.2 if f<BURST+4 else 1.
    bend_at=lambda f:1-.75*ease(f/84,1.4)
    def home(q,f): x=max(0.,min(1.,1-(q['tr']-f)/RFLY)); return ease(x,1.9),ease(x,1.7),x**3.2   # sideways, turning, and last the slap onto the paper
    def H_(f):
        bd=bend_at(f)
        for k,q in enumerate(items):
            y,t=state(k,f); L=q['L']; am=(math.radians(38)+math.radians(100)*ease(y/.34,1.4)-math.radians(54)*ease((y-.42)/.55,1.4)) if k==hero else math.radians(38)+(q['am']-math.radians(38))*min(1.,y*2.4)
            if t<=0:
                X=curl_peel(L,q['o'],q['d'],y*(q['U']+q['R']*am*1.02),q['R'],am) if y>0 else L.copy(); wx=X[:,0]+q['C'].x; wy=X[:,1]+q['C'].y; X[:,2]+=(.011*wx**2-.0025*wy**2)*bd
            else:   # free: the roll it was bent into springs back and rings down
                u=L[:,:2]@q['d']; kp=(.55 if k==hero else .30)/q['sz']*math.exp(-t/16)*math.cos(t*.55)+.10/q['sz']*(1-math.exp(-t/20))*math.sin(f/19+k)+(.5*math.exp(-t/20) if k!=hero else 0)/q['sz']; X=L.copy(); hb=home(q,f)[1]; wx=X[:,0]+q['C'].x; wy=X[:,1]+q['C'].y; X[:,2]+=kp*u*u*.5*(1-hb)+(.011*wx**2-.0025*wy**2)*bd*hb
            setco(q['obj'],X)
    HOOK=H_
    def off(q):   # rigid pose at the instant the last bit of glue lets go
        am,R=q['am'],q['R']; F=q['U']+R*am*1.02; s=F-q['uc']; un=F-R*math.sin(am)-(s-am*R)*math.cos(am); z=R*(1-math.cos(am))+(s-am*R)*math.sin(am); return Vector((q['d'][0]*(un-q['uc']),q['d'][1]*(un-q['uc']),z)),Vector((-q['d'][1],q['d'][0],0))
    for f in range(n):
        a=eout(f/84,2.4); sway=0.; xs,ys,Ds,yw=sheet_in(f); bz=ease((f-SHAKE0-10)/(BURST-SHAKE0-10),1.6)*(1. if f<=BURST else math.exp(-(f-BURST)/5)); jx,jy,jr=(bz*v for v in(.11*math.sin(f*1.63),.09*math.sin(f*1.87+1),.55*math.sin(f*1.41+2))); key(root,'location',(xs+jx,-(70+4*(1-a))+Ds,ys+jy),f+1); key(root,'rotation_quaternion',R0@Q((0,1,0),yw)@Q((0,0,1),jr),f+1)
        kb.value=bend_at(f); kb.keyframe_insert('value',frame=f+1); tb=max(0,f-BURST); bk_=1-ease((f-RETURN+30)/28,1.8); key(blank,'location',(0,-.0009*tb*tb*bk_,(-11*(1-math.exp(-tb/9))-.05*tb)*bk_),f+1)
        for k,q in enumerate(items):
            y,t=state(k,f); C=q['C']+Vector((0,0,.012)); r1,r2,r3,sp=q['r']; o=q['obj']
            if t<=0:
                p=C; qt=Q((0,0,1),0)
                if k!=hero and SHAKE0<f<BURST+4: s_=shake(f,k); wa,wb,pa,pb=q['w']; p=C+Vector((.10*math.sin(wb*f+pa),.10*math.sin(wa*f+pb),.07+.07*math.sin(wa*f*1.1+pa)))*s_; qt=Q((0,0,1),3.6*s_*math.sin(wa*f+pa))@Q((1,0,0),2.4*s_*math.sin(wb*f+pb))
            else:
                dp,ax=off(q); am=math.degrees(q['am'])
                if k==hero:
                    h=ease(t/44,1.7); p=(C+dp).lerp(Vector((0,0,9.)),h)+Vector((0,0,1.1*math.sin(math.pi*min(1,t/30)))); th=am*(1-ease(t/36,1.8))-9*math.exp(-t/14)*math.sin(t*.42); qt=Q(ax,th)
                else:
                    # thrown off by the burst: fast, then almost weightless, then gone
                    h=1-math.exp(-t/7.5); dr=Vector((q['C'].x,q['C'].y,0)); n0=dr.normalized() if dr.length>.1 else Vector((1,0,0)); hov=Vector((q['C'].x*1.95+n0.x*6.,q['C'].y*.72+n0.y*2.7,1.5+4.5*abs(r3))); p=(C+dp*math.exp(-t/4)).lerp(hov,h)+Vector((n0.x*.022,n0.y*.012,.03*sp))*t
                    sp_=[0,360,0,-360,360][k%5]; tk=4.5+4*abs(r2); qt=Q((n0.y,-n0.x,0),-8.4*h)@Q((0,0,1),9*r1*h+.10*r1*t)@Q((r2,1.,0),6*r3*h+.12*r3*t-sp_*math.exp(-t/tk))@Q(ax,am*math.exp(-t/5))
                xy,tw,zz=home(q,f)
                if xy>0: p=Vector((lerp(p.x,C.x,xy),lerp(p.y,C.y,xy),lerp(p.z,C.z,zz)+1.4*math.sin(math.pi*xy)*(1-zz))); qt=qt.slerp(Quaternion() if qt.w>=0 else -Quaternion(),tw)
            key(o,'location',p,f+1); key(o,'rotation_quaternion',qt,f+1)
        C=items[hero]['C']; hw=Vector((C.x,0,C.y)); z1=ease((f-46)/62,1.9); z2=ease((f-(PEEL1+6))/62,1.9); kick=(.9*math.exp(-(f-BURST)/7)*math.sin((f-BURST)*1.5) if f>=BURST else 0.); wd=lerp(74,70,a) if f<PEEL1 else lerp(46-3.5*ease((f-SHAKE0)/(BURST-SHAKE0),1.4),70,1-math.exp(-max(0,f-BURST)/6.5)); wide=Vector((.35*kick,-wd-1.1*abs(kick),.3*kick)); u=ease((f-PEEL0)/(PEEL1-PEEL0),1.2); u2=ease((f-172)/44,1.6); cl=hw+Vector((4.6-1.1*u-1.2*u2,-10.2+.7*u-5.6*u2,-4.4+.8*u+.6*u2)); pos=wide.lerp(cl,z1).lerp(wide,z2); tg=Vector((.35*kick,0,.3*kick)).lerp(hw+Vector((-.1-.9*u2,-.5-1.1*u2,.15-.55*u2)),z1).lerp(Vector((0,0,0)),z2)
        if f>352:   # the push in: starts while they are still flying home, ends on the framing the medal opens with
            E=8.09; d0=-wide.y; e=ease((f-352)/128,1.75); D=d0*(E/d0)**e; w_=(d0-D)/(d0-E); tg=Vector((0,0,0)).lerp(hw+Vector((0,0,.22)),w_); pos=tg+Vector((0,-D+.012*max(0,f-480),0))
        cam_key(c,f+1,pos,tg,50,lerp(lerp(8,2.6,z1),8,z2),(tg-pos).length-.4*z1*(1-z2)); key(nl_.data,'energy',7000*(1-ease((f-18)/40)),f+1); key(st,'location',(26-44*(.5-.5*math.cos(math.pi*f/180)),-30,18),f+1)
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
MEDAL=[(0,(.25,-4.9,.27),(0,0,.02),52,8.),(26,(.30,-4.75,.24),(0,0,.03),52,7.),(108,(1.05,-3.35,.75),(-.50,0,1.38),52,3.2),(176,(.5,-14.2,1.5),(0,0,.05),62,6.),(300,(0,-11.36,.0),(0,0,.0),62,7.),(316,(0,-11.30,.0),(0,0,.0),62,7.)]
def medal_path(f):
    """camera round the medal standing at the origin -> position, target, lens, f-stop"""
    W=MEDAL; i=max(j for j,q in enumerate(W[:-1]) if q[0]<=f); a,b=W[i],W[i+1]; h=b[0]-a[0]; u=(f-a[0])/h; T_=[]
    for v in(1,2,3,4):
        g=lambda q:Vector(q[v]) if v<3 else Vector((q[v],0,0)); A,B_=g(a),g(b); m0=(g(W[i+1])-g(W[i-1]))/(W[i+1][0]-W[i-1][0])*h if i>0 else A*0; m1=(g(W[i+2])-g(W[i]))/(W[i+2][0]-W[i][0])*h if i+2<len(W) else A*0; T_.append(A*(2*u**3-3*u*u+1)+m0*(u**3-2*u*u+u)+B_*(3*u*u-2*u**3)+m1*(u**3-u*u))
    return T_[0],T_[1],T_[2].x,T_[3].x
def medal_rot(f): return Q((0,0,1),180+(540+16.3)*ease((f-104)/190,1.75))@Q((1,0,0),4*math.sin((f-104)/23)*ease((f-104)/30)*(1-ease((f-250)/45)))@UP
def shotK(n=RENDER['K']):
    """the printed crest has just turned to gold: raking light, a slow slide over the relief, out to the whole medal starting to spin. Shot J takes over at frame KJ, with the coin edge-on"""
    c,s=medal_rig(.9); o=coin()
    for f in range(n):
        P,T_,L,fs=medal_path(f); key(o,'rotation_quaternion',medal_rot(f),f+1); key(s,'location',(9-15*(f/118) if f<118 else -6+15*(.5-.5*math.cos(math.pi*min(1.,(f-118)/182))),lerp(-7.5,-9,ease((f-110)/40)),4),f+1); cam_key(c,f+1,P,T_,L,fs,(T_-P).length)
    return n
def shotKP(n=1):
    """still for the README: both sides"""
    c=camera(); world((.42,.50,.60),.55,(.95,.97,1)); studio(col=(.30,.36,.43),z=-6,back=26); area('key',(-8,-10,9),(0,0,0),5,1700,(1,.97,.93)); area('strip',(1.5,-13,5.5),(0,0,0),1.2,900,(1,.96,.9),12); area('soft',(-3,-6,11),(0,0,0),6,1100,(1,.97,.92))
    for x,a,k in((-2.5,-9,0),(2.5,171,1)): o=coin('c%d'%k); o.location=(x,0,0); o.rotation_quaternion=Q((0,0,1),a)@UP
    cam_key(c,1,(0,-17,.9),(0,0,0),60); return 1
# ---- totem engraved inside a 100 mm glass cube
def glass_ok(): s=bpy.context.scene.cycles; s.max_bounces=18; s.transmission_bounces=16; s.glossy_bounces=8; s.transparent_max_bounces=10
def rbox(name,sx,sy,sz,bev,mat,seg=2):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.name=name; o.scale=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); m=o.modifiers.new('b','BEVEL'); m.width=bev; m.segments=seg; m.limit_method='NONE'; o.data.materials.append(mat); return o
def crystal(loc=(0,0,0),yaw=0.,rad=.0042,em=.10,alb=.97):
    """K9 glass block with flat polished chamfers and a cloud of tiny white fractures. returns (cube, cloud, points): points are in cube-local units, base of the cube at z=0"""
    g=bpy.data.materials.get('k9')
    if not g:
        g=bpy.data.materials.new('k9'); n=N(nodes(g)); n('ShaderNodeOutputMaterial',{0:n('ShaderNodeBsdfGlass',{'Color':(1,1,1,1),'Roughness':0.,'IOR':1.517}).outputs[0]})
        d=bpy.data.materials.new('dots'); n=N(nodes(d)); b=n('ShaderNodeAttribute',attribute_name='bright').outputs['Fac']; lv=n('ShaderNodeValue'); lv.name='lv'; lv.outputs[0].default_value=em
        n('ShaderNodeOutputMaterial',{0:n('ShaderNodeAddShader',{0:n('ShaderNodeBsdfDiffuse',{0:(alb,alb,alb,1)}).outputs[0],1:n('ShaderNodeEmission',{0:(1,1,1,1),1:n.math('MULTIPLY',b,lv.outputs[0])}).outputs[0]}).outputs[0]}); d.cycles.emission_sampling='NONE'
    c=rbox('cube',10,10,10,.13,g,1); c.location=(loc[0],loc[1],loc[2]+5.005); c.rotation_euler=(0,0,math.radians(yaw)); c.visible_shadow=False   # no caustics: a shadow-casting block would keep every lamp off the engraving
    P=np.load(BUILD+'crystal/points.npy')/10.-np.array([5,5,0],np.float32); rg=np.random.default_rng(8); pc=bpy.data.pointclouds.new('cloud'); pc.resize(len(P)); pc.attributes['position'].data.foreach_set('vector',P.astype(np.float32).ravel())
    s=np.exp(rg.normal(0,.34,len(P))); at=pc.attributes.get('radius') or pc.attributes.new('radius','FLOAT','POINT'); at.data.foreach_set('value',(rad*s).astype(np.float32)); bt=pc.attributes.new('bright','FLOAT','POINT'); bt.data.foreach_set('value',(.5+rg.random(len(P))**4*5).astype(np.float32)); pc.materials.append(bpy.data.materials['dots'])
    o=bpy.data.objects.new('cloud',pc); bpy.context.collection.objects.link(o); o.location=(loc[0],loc[1],loc[2]+.005); o.rotation_euler=c.rotation_euler; o.visible_shadow=False; return c,o,P
def softcard(name,loc,to,sx,sy,col,e,cam=False):
    """a glowing patch that fades out at its edges: seen through and in the glass, never lights the room. returns (strength socket, full strength)"""
    me=bpy.data.meshes.new(name); me.from_pydata([(-sx/2,-sy/2,0),(sx/2,-sy/2,0),(sx/2,sy/2,0),(-sx/2,sy/2,0)],[],[(0,1,2,3)]); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('Z','Y').to_euler(); o.visible_diffuse=False; o.visible_shadow=False; o.visible_camera=cam
    m=bpy.data.materials.new(name); n=N(nodes(m)); q=n('ShaderNodeSeparateXYZ',{0:n('ShaderNodeTexCoord').outputs['Object']}).outputs; fx=n.ramp(n.math('ABSOLUTE',n.math('DIVIDE',q[0],sx/2)),1.,.25); fy=n.ramp(n.math('ABSOLUTE',n.math('DIVIDE',q[1],sy/2)),1.,.20); v=n('ShaderNodeValue'); v.outputs[0].default_value=e
    n('ShaderNodeOutputMaterial',{0:n('ShaderNodeAddShader',{0:n('ShaderNodeBsdfTransparent').outputs[0],1:n('ShaderNodeEmission',{0:(*col,1),1:n.math('MULTIPLY',v.outputs[0],n.math('MULTIPLY',fx,fy))}).outputs[0]}).outputs[0]}); m.cycles.emission_sampling='NONE'; me.materials.append(m); return v.outputs[0],e
def fall(f,land,H=17.,T=17):   # height above the slot: free fall, two small bounces
    t=f-land
    if t<0: return H*(1-max(0.,1+t/T)**2)
    return .55*abs(math.sin(math.pi*t/7))*math.exp(-t/4.2) if t<21 else 0.
def shotL(n=RENDER['L']):
    """a green laser builds the totem from the deepest layer up; soft lamps fade up around the block on its dark table, the camera walks round it, and the room lights come on as it moves and on to the three stands on the same table: the boards drop in, the left one is assembled, then they turn once together"""
    global HOOK
    glass_ok(); c=camera(); w=world((.66,.74,.83),.05,(.96,.98,1)); cy=studio(col=(.47,.54,.61),z=0,back=45); bg=[x for x in w.node_tree.nodes if x.type=='BACKGROUND'][0].inputs[1]; X=CUBE_X; hide=lambda a:(setattr(a,'visible_transmission',False),setattr(a,'visible_glossy',False),a)[2]
    fm=bpy.data.materials.new('table'); nn=N(nodes(fm)); dk=nn('ShaderNodeValue'); dk=dk.outputs[0]; nn('ShaderNodeOutputMaterial',{0:nn('ShaderNodeBsdfPrincipled',{'Base Color':nn.mix(dk,(.47,.54,.61,1),(.17,.165,.16,1)),'Roughness':nn.fmix(dk,.9,.55),'Specular IOR Level':nn.fmix(dk,.1,.0)}).outputs[0]}); cy.data.materials.clear(); cy.data.materials.append(fm)
    dark=[hide(area('key',(X-14,-10,16),(X,0,5),6,420,(.9,.95,1))),hide(area('rim',(X+12,12,10),(X,0,5),5,900,(.75,.87,1)))]
    lamp=[hide(area('ck',(X-13,-15,19),(X,0,4),6,3600,(1,.985,.96))),hide(area('cr',(X+15,9,13),(X,0,5),5,1700,(.93,.97,1)))]
    card=[softcard('cl',(X-24,1,8),(X,0,5),44,26,(1.,.93,.86),1.5),softcard('cr2',(X+24,4,8),(X,0,5),40,26,(1.,.955,.93),1.35),softcard('cbl',(X-26,30,9),(X,0,5),30,24,(.90,.94,1.),.75),softcard('cbr',(X+27,28,9),(X,0,5),30,24,(1.,.95,.90),.85),softcard('ct',(X-3,2,27),(X,0,5),20,16,(1.,.98,.95),1.25),softcard('cf',(X+13,-30,12),(X,0,5),10,16,(1.,.97,.93),1.0),
          softcard('b0',(X,43.8,20),(X,0,20),150,33,(.86,.88,.92),.17,True),softcard('b1',(X-21,41,9.5),(X-14,0,8),46,7,(1.,.93,.84),.50,True),softcard('b2',(X+20,42,12.5),(X+14,0,9),38,5,(.84,.92,1.),.42,True),softcard('b3',(X+3,43,20),(X,0,14),50,9,(.62,.72,.86),.16,True)]
    day=[area('key',(-13,-15,17),(0,0,4),7,3600,(1,.98,.95)),area('strip',(10,-12,9),(0,0,5),1.6,1300,(1,.95,.88),10),area('drim',(9,12,13),(0,0,5),6,1500,(.86,.93,1)),hide(area('wall',(X+14,16,26),(X+14,46,8),26,6200,(.96,.98,1)))]; cl_=hide(area('sheetlight',(-9,-60,24),(.2,-38,6),12,1.,(1,1,1)))
    cube,cl,P=crystal((X,0,0)); M=len(P); beam=bpy.data.materials.new('beam'); nb=N(nodes(beam)); nb('ShaderNodeOutputMaterial',{0:nb('ShaderNodeMixShader',{0:nb.math('LESS_THAN',nb('ShaderNodeLightPath').outputs['Glossy Depth'],.5),1:nb('ShaderNodeBsdfTransparent').outputs[0],2:nb('ShaderNodeEmission',{0:(.05,1.,.22,1),1:7.}).outputs[0]}).outputs[0]}); beam.cycles.emission_sampling='NONE'; me=bpy.data.meshes.new('beams'); bo=bpy.data.objects.new('beams',me); bpy.context.collection.objects.link(bo); bo.location=(X,0,0); bo.visible_glossy=False; bo.visible_diffuse=False; me.materials.append(beam); em=bpy.data.materials['dots'].node_tree.nodes['lv'].outputs[0]
    gl=bpy.data.lights.new('gl','POINT'); gl.color=(.1,1,.3); gl.shadow_soft_size=.3; go=bpy.data.objects.new('gl',gl); bpy.context.collection.objects.link(go); go.visible_glossy=False; go.visible_transmission=False; only=bpy.data.collections.new('cloud'); only.objects.link(cl); go.light_linking.receiver_collection=only   # and the green lamp lights the engraving alone
    def H_(f):
        k=int(np.searchsorted(P[:,2],laser_z(f))) if f<LASER1 else M; Y=P.copy(); Y[k:]=(0,0,-60); cl.data.attributes['position'].data.foreach_set('vector',Y.ravel()); cl.data.update_tag(); me.clear_geometry(); on=LASER0<=f<LASER1; gl.energy=9. if on else 0.
        if on:
            rg=np.random.default_rng(f); ii=np.clip(k-rg.integers(0,2600,7),0,M-1); V=[];Fc=[]
            for q in P[ii]: a=np.array([q[0]*.25,q[1]*.25,26.]); b=len(V); V+=[tuple(a+(d*.05,0,0)) for d in(-1,1)]+[tuple(q+(d*.011,0,0)) for d in(1,-1)]; Fc.append((b,b+1,b+2,b+3))
            me.from_pydata(V,[],Fc); go.location=(X+P[ii[0]][0],P[ii[0]][1],P[ii[0]][2]+.2)
        me.update()
    HOOK=H_
    S=[stand(['倒 U 形外框.001','薄底座.001'],'PCB · 展示参考.001','zhanyou-totem',False,True,(-12.2,0,0)),stand(*FLOAT_L,'xianlin-sanhao-pavilion',False,False,(0,0,0)),stand(['左脚.002','右脚.002'],'PCB · 展示参考.008','xianlin-library',False,False,(12.4,0,0))]; bq=[q[2].rotation_quaternion.copy() for q in S]; f0_=S[0][1][0].location.copy()
    sh,Pn=sheetmesh('sheet',0,0,176,250,print_mat('sheet','lines.jpg'),60); Pn[:,2]=.011*Pn[:,0]**2-.0025*Pn[:,1]**2; setco(sh,Pn); sh.rotation_mode='QUATERNION'; E0=[[(a,a.data.energy) for a in s_] for s_ in(dark,lamp,day)]
    for f in range(n):
        q=ease((f-84)/38,1.6); u=ease((f-146)/110,1.65); w_=ease((f-150)/62,1.6); bg.default_value=lerp(lerp(.04,.20,q),.42,w_); bg.keyframe_insert('default_value',frame=f+1); em.default_value=lerp(.30,.14,q); em.keyframe_insert('default_value',frame=f+1); dk.default_value=1-w_; dk.keyframe_insert('default_value',frame=f+1)
        for (a,e),g in [(t_,1-.8*q) for t_ in E0[0]]+[(t_,q*(1-.35*w_)) for t_ in E0[1]]+[(t_,w_) for t_ in E0[2]]: key(a.data,'energy',e*g,f+1)
        for v_,e in card: v_.default_value=e*q*(1-.75*w_); v_.keyframe_insert('default_value',frame=f+1)
        Pc,Tc,L=crystal_cam(f); a0,b0=Vector(Pc)+Vector((X,0,0)),Vector(Tc)+Vector((X,0,0)); t=min(1.,(f-180)/240); e=eout(max(0,t),1.5); a1,b1=lerp((-3.2,-57,11.2),(.2,-53.5,10.2),e),Vector((.2,0,4.7)); pos=a0.lerp(a1,u); tg=b0.lerp(b1,u); cam_key(c,f+1,pos,tg,lerp(L,55,u),lerp(16.,9.,u),(tg-pos).length)
        key(cl_.data,'energy',9000*ease((f-386)/16),f+1)
        for i,(r_,pt,b_,ct,up_,ln) in enumerate(S):
            [key(o,'hide_render',f<118,f+1) for o in r_.children_recursive if o.type=='MESH' and (f<2 or 116<=f<=119)]
            aa=ease((f-264-4*i)/140,1.4); t_=f-LAND[i]; jolt=.9*math.exp(-t_/5)*math.sin(t_*1.25) if t_>=0 else 0.
            if i==0 and f>=CLICK: jolt+=.7*math.exp(-(f-CLICK)/4)*math.sin((f-CLICK)*1.4)
            key(r_,'rotation_euler',(math.radians(jolt),0,math.radians(-9+360*aa)),f+1)
            h=fall(f,LAND[i]); en=max(0.,(h-2.2)/14.8)**.8; sg=(1,-1,1)[i]; key(b_,'location',ct+up_*h+Vector((sg*1.6*en,-1.1*en,0)),f+1); key(b_,'rotation_quaternion',Q((0,0,1),sg*38*en)@Q((0,1,0),sg*21*en)@Q((1,0,0),-16*en)@bq[i],f+1)
            if i==0:   # the left one is put together: foot, board, then the frame comes down over it
                g_=17. if f<228 else 17-6.6*eout((f-228)/12,2.4) if f<243 else 10.4*(1-((f-243)/(CLICK-243))**1.9) if f<CLICK else .10*math.exp(-(f-CLICK)/2.5)*abs(math.sin((f-CLICK)*1.1)); key(pt[0],'location',f0_+up_*g_,f+1)
        x,y,D,yaw=sheet_in(f-420); D*=1.1; m=c.rotation_quaternion.to_matrix() if False else Matrix(((tg-pos).normalized().cross(Vector((0,0,1))).normalized(),(tg-pos).normalized().cross(Vector((0,0,1))).normalized().cross((tg-pos).normalized()),-(tg-pos).normalized())).transposed(); key(sh,'location',pos+m@Vector((x*1.0 if f>=394 else 80,y,-D)),f+1); key(sh,'rotation_quaternion',m.to_quaternion()@Q((0,1,0),yaw),f+1)
    return n
# group views after the formation: camera from, to; target from, to; lens; f-stop; how much nearer than the target the focus sits
VIEWS=[((-33,-50,4.6),(-9,-55,5.2),(-7,0,14.6),(1.5,0,15),29,9.,4.),((76,-54,25),(58,-70,22),(1.5,2,16.3),(.5,2,16.6),41,14.,4.),((-46,-80,76),(-22,-92,66),(-.5,2,16.),(0,2,16.4),49,14.,2.),((-5,-139,32.5),(1.5,-126,30.5),(0,2,18.3),(0,2,18.1),60,22.,0.)]
def shotJ(n=RENDER['J']):
    """the spinning medal slows down and stops alone on the table; the camera draws back in one move while everything else glides in around it, a pair on every beat,
    and holds on the whole family: pyramid on dark plinths, the totem at the top, nothing in front of anything else. Then the group from other sides, never a single piece. True relative scale"""
    glass_ok(); c=camera(); c.data.clip_end=2000; w=world((.42,.50,.60),.55,(.95,.97,1)); bg=[x for x in w.node_tree.nodes if x.type=='BACKGROUND'][0].inputs[1]; bowl(col=(.150,.185,.23),R=150)
    ng=lambda a:(setattr(a,'visible_glossy',False),a)[1]
    ng(area('key',(-34,-44,46),(0,2,10),17,58000,(1,.97,.92))); area('rimL',(-46,34,34),(0,6,12),16,24000,(.80,.90,1)); area('rimR',(46,34,34),(0,6,12),16,24000,(.84,.92,1)); ng(area('front',(10,-60,16),(0,0,9),16,9000,(1,.98,.96)))
    softcard('mc1',(8,-42,9.5),(0,-9,3),96,31,(1.,.97,.92),1.2); softcard('mc2',(-34,-26,9),(0,-9,3),30,24,(.95,.97,1.),.85); softcard('mc3',(-30,-58,8),(0,-9,3),52,34,(1.,.96,.90),1.1)   # the medals mirror these: soft edges, so nothing jumps while they turn
    pl=simple('riser',(.060,.072,.088,1),.55,spec=.3)
    def group(name,objs,start,land,dur=30):   # everything in the group glides from start to its place, touching down at frame land
        g=bpy.data.objects.new(name,None); bpy.context.collection.objects.link(g)
        for o in objs: o.parent=g
        return g,Vector(start),land,dur
    def box(x,y,sx,sy,h): o=rbox('riser',sx,sy,h,.3,pl); o.location=(x,y,h/2); return o
    sh,P=sheetmesh('sheet',0,0,176,250,print_mat('sheet','sheet.jpg'),80); P2=P.copy(); P2[:,2]=-.022*P[:,0]**2; setco(sh,P2); sh.rotation_euler=(math.radians(83),0,math.radians(7)); sh.location=(-15.8,10.6,8+12.45)
    root,_=totem(2.); root.location=(0,10.5,17.); cx=crystal((15.8,9.5,12.),-24,.0050,.07,.74)[:2]
    front=stand(['半框托架.001','圆盘.001'],'PCB · 展示参考.004','zhanyou-totem',True,True,(10.6,-1.,0),-7)[0]; tot=stand(['倒 U 形外框.001','薄底座.001'],'PCB · 展示参考.001','zhanyou-totem',False,True,(-10.6,-1.,0),7)[0]
    pav=stand(*FLOAT_L,'xianlin-sanhao-pavilion',False,False,(0,0.,0),0)[0]; lib=stand(['左脚.002','右脚.002'],'PCB · 展示参考.008','xianlin-library',False,False,(-21.6,-3.2,0),12)[0]; gate_=stand(*LINE_L,'xianlin-south-gate',False,False,(21.6,-3.2,0),-12)[0]
    md=[]
    for x,yaw,bk in((-5.5,8,0),(5.5,-8,180)): m=coin('coin%d'%bk); m.location=(x,-9.,CR+.02); m.rotation_quaternion=Q((0,0,1),yaw)@Q((1,0,0),-7)@Q((0,0,1),bk)@UP; md.append(m)
    m0,m1=md; fr_=Q((0,0,1),8)@Q((1,0,0),-7)@Q((0,0,1),-16.3); lc=m0.location.copy()   # the frame shot K was filmed in, laid onto the medal's place in the line-up
    G=[group('g1',[pav],(0,34,0),138),group('g2',[tot],(-34,8,0),153),group('g3',[front],(34,8,0),153),group('g4',[lib],(-46,-2,0),168),group('g5',[gate_],(46,-2,0),168),group('g6',[root,box(0,10.5,8.4,8.4,17.)],(0,60,0),183,38),group('g7',[sh,box(-15.8,10.2,20.5,7.,8.)],(-26,60,0),198,38),group('g8',[*cx,box(15.8,9.5,13.4,13.4,12.)],(26,60,0),198,38)]
    softcard('cl',(-4,-8,24),(15.6,9.5,16),16,18,(1.,.95,.90),1.1); softcard('cr2',(36,2,20),(15.6,9.5,16),20,22,(.93,.96,1.),1.2); softcard('ct',(15.6,8,40),(15.6,9.5,16),18,14,(1.,.98,.95),1.1); q_=m1.rotation_quaternion.copy(); l1=m1.location.copy()
    P0,T0,L0,F0=medal_path(KJ+PRE); t0=lc+fr_@T0; p0=t0+(fr_@(P0-T0))*(50/L0); d0=(p0-t0).length; e0=(p0-t0).normalized(); az0=math.atan2(e0.y,e0.x); el0=math.asin(e0.z)
    for f in range(n):
        if f<=PRE: key(m0,'rotation_quaternion',fr_@medal_rot(KJ+f),f+1)
        s=max(0.,min(1.,(f-92)/31)); r_=(1-s)**2.2*7.6; key(m1,'rotation_quaternion',Q((0,0,1),0)@q_@Q((0,1,0),0) if s>=1 else Q((0,0,1),-8)@Q((1,0,0),-7*s)@Q((0,1,0),math.degrees(-r_*2./CR))@Q((0,0,1),180)@UP,f+1); key(m1,'location',l1+Vector((r_*4.6,0,0)),f+1)   # the second medal rolls in on its edge
        for g,st,ld,du in G: x=max(0.,min(1.,(f-ld+du)/du)); e=1-(1-x)**2.6; key(g,'location',st*(1-e) if f<ld else (0,0,0),f+1); [key(o,'hide_render',x<=0,f+1) for o in g.children_recursive]
        bg.default_value=lerp(.55,.24,ease((f-100)/100,1.6)); bg.keyframe_insert('default_value',frame=f+1)
        if f<96:
            P,T_,Lz,fs=medal_path(KJ+f); q=ease(f/PRE,1.6); Ln=lerp(Lz,50,q); tg=lc+fr_@T_; pos=tg+(fr_@(P-T_))*(Ln/Lz); cam_key(c,f+1,pos,tg,Ln,lerp(fs,6.,q),(tg-pos).length,up=(fr_@Vector((0,0,1))).lerp(Vector((0,0,1)),q)); continue
        i,g=(sum(f>=c_ for c_ in CUTS),f) if f<JLEN else ((f-JLEN)//DIS,CUTS[(f-JLEN)//DIS]+(f-JLEN)%DIS)   # view, and its own running time
        if i:
            x=(g-CUTS[i-1])/(CUTS[i]-CUTS[i-1]) if i<4 else (g-CUTS[3])/(JLEN-CUTS[3]); V=VIEWS[i-1]; x=x if i<4 else 1-(1-x)**1.7; pos,tg=Vector(V[0]).lerp(Vector(V[1]),x),Vector(V[2]).lerp(Vector(V[3]),x); cam_key(c,f+1,pos,tg,V[4],V[5],(tg-pos).length-V[6]); continue
        P,T_,Lz,fs=medal_path(KJ+min(f,PRE)); tg0=lc+fr_@T_; dv=(fr_@(P-T_))*(50/Lz); q0=ease(f/PRE,1.6); u=ease((f-96)/138,1.75); a1=math.radians(-90-3.5+7.*ease((f-150)/250,1.25)); d1=133-4.*ease((f-200)/120,1.3); D=dv.length*(d1/dv.length)**u; ez=dv.normalized(); az=lerp(math.atan2(ez.y,ez.x),a1,u); el=lerp(math.asin(ez.z),math.radians(6.),u); w1=min(1.,(D-dv.length)/(d1-dv.length)); tg=tg0.lerp(Vector((0,2.,18.3)),w1**.8); e=Vector((math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)))
        cam_key(c,f+1,tg+e*D,tg,lerp(50,60,u),lerp(6.,22.,u),D,up=(fr_@Vector((0,0,1))).lerp(Vector((0,0,1)),max(q0,u)))
    global HOOK
    edge={c_+q for c_ in CUTS for q in(-1,0)}|{JLEN-1}|{JLEN+DIS*i+q for i in range(4) for q in(0,DIS-1)}; HOOK=lambda f:setattr(bpy.context.scene.render,'use_motion_blur',f not in edge)   # no smear from one view into the next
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
