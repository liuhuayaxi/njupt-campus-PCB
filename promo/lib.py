import bpy,math,os,sys
from mathutils import Vector,Matrix,Euler
HERE=os.path.dirname(os.path.abspath(__file__)); REPO=os.path.join(HERE,'..',''); BUILD=os.environ.get('PROMO_BUILD',os.path.join(HERE,'build'))+os.sep
W,H,T=6.1092,8.8981,.16      # board, 1 unit = 10 mm
FPS=30
def px(x,y,z=T/2): return Vector((x/1373*W-W/2,(1-y/2000)*H-H/2,z))   # preview-pixel -> board coords
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; r=s.render
    r.engine='CYCLES'; r.fps=FPS; r.resolution_x,r.resolution_y=1920,1080
    c=s.cycles; c.device='CPU'; c.samples=32; c.use_adaptive_sampling=False
    try:
        p=bpy.context.preferences.addons['cycles'].preferences
        for kind in ('METAL','OPTIX','CUDA'):
            try: p.compute_device_type=kind
            except TypeError: continue
            p.refresh_devices(); gpu=[d for d in p.devices if d.type==kind]
            if gpu:
                for d in p.devices: d.use=d.type==kind
                c.device='GPU'; c.denoising_use_gpu=True; print('GPU',kind,[d.name for d in gpu],flush=True); break
        else: print('CPU render',flush=True)
    except Exception as e: print('CPU render:',e,flush=True)
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'
    c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=2; c.transparent_max_bounces=6
    c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=4; c.blur_glossy=.5
    r.use_persistent_data=True; r.use_motion_blur=True; r.motion_blur_shutter=.45
    s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.look='None'
    r.image_settings.file_format='PNG'; r.image_settings.compression=15
    return s
def nodes(mat):
    mat.use_nodes=True; nt=mat.node_tree; nt.nodes.clear(); return nt
class N:
    """tiny shader-graph helper"""
    def __init__(s,nt): s.nt=nt
    def __call__(s,t,inp={},**kw):
        n=s.nt.nodes.new(t)
        for k,v in kw.items(): setattr(n,k,v)
        for k,v in inp.items():
            i=n.inputs[k]
            if hasattr(v,'links') : s.nt.links.new(v,i)
            else: i.default_value=v
        return n
    def math(s,op,a,b=0.,c=None):
        d={0:a,1:b}
        if c is not None: d[2]=c
        return s('ShaderNodeMath',d,operation=op).outputs[0]
    def ramp(s,v,a,b): return s('ShaderNodeMapRange',{'Value':v,'From Min':a,'From Max':b},interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s,f,a,b): 
        n=s.nt.nodes.new('ShaderNodeMix'); n.data_type='RGBA'
        for i,v in ((0,f),(6,a),(7,b)):
            if hasattr(v,'links'): s.nt.links.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[2]
    def fmix(s,f,a,b):
        n=s.nt.nodes.new('ShaderNodeMix'); n.data_type='FLOAT'
        for i,v in ((0,f),(2,a),(3,b)):
            if hasattr(v,'links'): s.nt.links.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
INK=(.0075,.0115,.019,1); GOLD=(.86,.56,.20,1); WHITE=(.80,.79,.765,1); RED=(1.,.035,.012,1)
import numpy as np
_npz=np.load(BUILD+'mesh.npz')
def simple(name,col,rough,metal=0,spec=.45,rev=False,noise=None):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=bpy.data.materials.new(name); nt=nodes(m); n=N(nt); inp={'Base Color':col,'Roughness':rough,'Metallic':metal,'Specular IOR Level':spec}
    if noise: inp['Roughness']=n.fmix(n('ShaderNodeTexNoise',{'Vector':n('ShaderNodeTexCoord').outputs['Object'],'Scale':noise[0],'Detail':1.}).outputs[0],noise[1],noise[2])
    p=n('ShaderNodeBsdfPrincipled',inp).outputs[0]
    if rev:   # print-on reveal along object x or y
        sp=n('ShaderNodeSeparateXYZ',{0:n('ShaderNodeTexCoord').outputs['Object']})
        r=n('ShaderNodeValue'); r.name='reveal'; r.outputs[0].default_value=99; a=n('ShaderNodeValue'); a.name='axis'; a.outputs[0].default_value=1
        vis=n.math('GREATER_THAN',r.outputs[0],n.fmix(a.outputs[0],n.math('MULTIPLY',sp.outputs[0],-1),sp.outputs[1]))
        p=n('ShaderNodeMixShader',{0:vis,1:n('ShaderNodeBsdfTransparent').outputs[0],2:p}).outputs[0]
    n('ShaderNodeOutputMaterial',{0:p}); return m
def npmesh(k,mat,parent=None,name=None):
    v,f=_npz[k+'_v'],_npz[k+'_f']; me=bpy.data.meshes.new(name or k); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel())
    me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(len(f))*3)
    me.update(calc_edges=True); me.materials.append(mat); o=bpy.data.objects.new(name or k,me); bpy.context.collection.objects.link(o)
    me.polygons.foreach_set('use_smooth',np.zeros(len(f),bool)); o.parent=parent; return o
def M_white(): return simple('white',WHITE,.27)
def M_gold(): return simple('gold',GOLD,.25,1,noise=(30.,.17,.32))
def M_ink(): return simple('ink',INK,.5)
def M_fr4(): return simple('fr4',(.52,.42,.22,1),.7)
def board(back='zhanyou-totem',name='board',front=True,rev=False):
    r=bpy.data.objects.new(name,None); bpy.context.collection.objects.link(r); r.rotation_mode='QUATERNION'
    npmesh('body',M_fr4(),r)
    if front: npmesh('mask',M_white(),r); npmesh('gold',M_gold(),r); npmesh('silk',M_ink(),r)
    npmesh('backmask',M_white(),r); npmesh('backring',M_gold(),r)
    if back: r['ink']=npmesh('b_'+back,simple('ink_'+name,INK,.5,rev=True) if rev else M_ink(),r)
    return r
def area(name,loc,target,size,power,color=(1,1,1),sizey=None,spread=180,cam=False):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=size; l.size_y=sizey or size; l.energy=power; l.color=color; l.spread=math.radians(spread)
    o=bpy.data.objects.new(name,l); bpy.context.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=cam; return o
def world(c,strength=1.,top=None,bg=None):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; nt=nodes(w); n=N(nt)
    if top:
        z=n('ShaderNodeSeparateXYZ',{0:n('ShaderNodeTexCoord').outputs['Generated']}).outputs[2]
        col=n.mix(n.ramp(z,-.3,.8),(*c,1),(*top,1))
    else: col=(*c,1)
    b=n('ShaderNodeBackground',{0:col,1:strength})
    if bg:
        # screen-space gradient seen by the camera only
        w2=n('ShaderNodeTexCoord').outputs['Window']; s2=n('ShaderNodeSeparateXYZ',{0:w2})
        c2=n.mix(n.ramp(s2.outputs[1],0.,1.),(*bg[0],1),(*bg[1],1))
        b2=n('ShaderNodeBackground',{0:c2,1:1.})
        lp=n('ShaderNodeLightPath').outputs['Is Camera Ray']
        b=n('ShaderNodeMixShader',{0:lp,1:b.outputs[0],2:b2.outputs[0]})
    n('ShaderNodeOutputWorld',{0:b.outputs[0]}); return w
def camera():
    c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); bpy.context.collection.objects.link(o); bpy.context.scene.camera=o
    o.rotation_mode='QUATERNION'; c.sensor_width=36; c.clip_start=.01; c.clip_end=500; return o
_lastq={}
CAMQ={}   # frame -> attitude of the camera, for letters that keep facing it
def cam_key(o,f,pos,tgt,lens=50,fstop=None,focus=None,up=(0,0,1),roll=0):
    pos,tgt=Vector(pos),Vector(tgt); d=(tgt-pos).normalized(); u=Vector(up); r=d.cross(u).normalized(); u=r.cross(d)
    m=Matrix((r,u,-d)).transposed(); q=m.to_quaternion() @ Matrix.Rotation(math.radians(roll),3,'Z').to_quaternion()
    if o.name in _lastq and _lastq[o.name].dot(q)<0: q=-q
    CAMQ[f]=q.copy()
    _lastq[o.name]=q.copy()
    o.location=pos; o.rotation_quaternion=q; o.data.lens=lens
    o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f); o.data.keyframe_insert('lens',frame=f)
    if fstop:
        o.data.dof.use_dof=True; o.data.dof.aperture_fstop=fstop; o.data.dof.focus_distance=focus if isinstance(focus,(int,float)) else abs((Vector(focus)-pos).dot(d)) if focus is not None else (tgt-pos).length
        o.data.dof.keyframe_insert('aperture_fstop',frame=f); o.data.dof.keyframe_insert('focus_distance',frame=f)
_kq={}; _ke={}
def key(ob,path,val,f,idx=-1):
    if path=='rotation_quaternion':   # q and -q are the same pose; keep neighbours on the same side or motion blur takes the long way round
        if ob.name in _kq and _kq[ob.name].dot(val)<0: val=-val
        _kq[ob.name]=val.copy()
    elif isinstance(val,Euler):   # an angle may pass 180 degrees between two keys: keep counting, or the picture halfway between them (60 a second) looks the opposite way
        val=val.copy()
        if ob.name in _ke: val.make_compatible(_ke[ob.name])
        _ke[ob.name]=val.copy()
    setattr(ob,path,val); ob.keyframe_insert(path,frame=f)
def ease(x,p=3):
    x=max(0,min(1,x)); return x**p/(x**p+(1-x)**p)
def eout(x,p=3): x=max(0,min(1,x)); return 1-(1-x)**p
def lerp(a,b,t):
    if isinstance(a,(int,float)): return a+(b-a)*t
    return Vector(a).lerp(Vector(b),t)
def totem(parent_scale=1.):
    with bpy.data.libraries.load(REPO+'models/zhanyou-totem.blend') as (a,b):
        b.objects=[n for n in a.objects]
    root=bpy.data.objects.new('totem',None); bpy.context.collection.objects.link(root); out=[]
    for o in b.objects:
        if o is None: continue
        if o.type!='MESH' : continue
        bpy.context.collection.objects.link(o); out.append(o)
        if o.parent is None: o.parent=root
    root.scale=(parent_scale,)*3
    return root,out
def linear():
    for a in bpy.data.actions:
        for lay in a.layers:
            for st in lay.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points: k.interpolation='LINEAR'
Q=lambda ax,deg:Matrix.Rotation(math.radians(deg),3,Vector(ax)).to_quaternion()
def emis(name,col,strength):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m=bpy.data.materials.new(name); n=N(nodes(m)); n('ShaderNodeOutputMaterial',{0:n('ShaderNodeEmission',{0:col,1:strength}).outputs[0]}); return m
class Pulse:
    """red signal travelling along a gold trace: glowing ribbon + head light"""
    def __init__(s,pts,tail=.7,w=.02,light=1.6,close=.06):
        P=[Vector(p) for p in pts]
        for _ in range(3):   # Chaikin smoothing
            R=[P[0]]
            for a,b in zip(P,P[1:]): R+=[a.lerp(b,.25),a.lerp(b,.75)]
            P=R+[P[-1]]
        s.P=P; s.L=[0]
        for a,b in zip(P,P[1:]): s.L.append(s.L[-1]+(b-a).length)
        s.len=s.L[-1]; v=[];f=[];uv=[]
        for i,p in enumerate(P):
            d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); q=Vector((-d.y,d.x,0))*w
            v+=[p+q*2.6,p-q*2.6]; uv+=[s.L[i]]*2
            if i: k=2*i; f.append((k-2,k-1,k+1,k))
        me=bpy.data.meshes.new('ribbon'); me.from_pydata([(a.x,a.y,T/2+.0024) for a in v],[],f)
        at=me.attributes.new('u','FLOAT','POINT'); at.data.foreach_set('value',uv); a2=me.attributes.new('side','FLOAT','POINT'); a2.data.foreach_set('value',[1.,-1.]*len(P))
        s.mat=m=bpy.data.materials.new('pulse'); n=N(nodes(m))
        u=n('ShaderNodeAttribute',attribute_name='u').outputs['Fac']; h=n('ShaderNodeValue'); h.name='head'; g=n('ShaderNodeValue'); g.name='gain'; g.outputs[0].default_value=1
        s.h,s.g=h.outputs[0],g.outputs[0]
        x=n.math('DIVIDE',n.math('SUBTRACT',s.h,u),tail); on=n.math('GREATER_THAN',x,0.)
        I=n.math('MULTIPLY',n.math('MULTIPLY',n.math('POWER',2.718,n.math('MULTIPLY',x,-1.)),on),s.g); sd=n.math('ABSOLUTE',n('ShaderNodeAttribute',attribute_name='side').outputs['Fac']); core=n.math('POWER',2.718,n.math('MULTIPLY',n.math('MULTIPLY',sd,sd),-9.)); halo=n.math('MULTIPLY',n.math('POWER',n.math('SUBTRACT',1.,sd),2.),.22); I=n.math('MULTIPLY',I,n.math('ADD',core,halo))
        e=n('ShaderNodeEmission',{0:n.mix(n.math('MULTIPLY',core,.16),(1.,.018,.006,1),(1.,.42,.26,1)),1:n.math('MULTIPLY',I,2.1)}).outputs[0]
        n('ShaderNodeOutputMaterial',{0:n('ShaderNodeMixShader',{0:n.math('MINIMUM',n.math('MULTIPLY',I,1.6),1.),1:n('ShaderNodeBsdfTransparent').outputs[0],2:e}).outputs[0]})
        me.materials.append(m); o=bpy.data.objects.new('ribbon',me); bpy.context.collection.objects.link(o); m.cycles.emission_sampling='NONE'
        bpy.ops.mesh.primitive_uv_sphere_add(radius=w*1.15,segments=20,ring_count=12); s.ball=bpy.context.object; s.ball.data.materials.append(emis('hot',(1,.30,.14,1),9)); s.ball.scale=(1,1,.5)
        s.ball.data.materials[0].cycles.emission_sampling='NONE'
        l=bpy.data.lights.new('pl','POINT'); l.shadow_soft_size=.05; l.color=(1,.12,.05); s.lo=bpy.data.objects.new('pl',l); bpy.context.collection.objects.link(s.lo); s.lo.visible_glossy=False; s.light=light
    def at(s,u):
        u=max(0,min(s.len,u))
        for i in range(1,len(s.L)):
            if s.L[i]>=u: return s.P[i-1].lerp(s.P[i],(u-s.L[i-1])/max(1e-9,s.L[i]-s.L[i-1]))
        return s.P[-1]
    def key(s,f,u,gain=1.):
        s.h.default_value=u; s.h.keyframe_insert('default_value',frame=f); s.g.default_value=gain; s.g.keyframe_insert('default_value',frame=f)
        p=s.at(u); key(s.ball,'location',(p.x,p.y,T/2+.004),f); key(s.ball,'scale',(max(.001,gain),max(.001,gain),.5*max(.001,gain)),f)
        key(s.lo,'location',(p.x,p.y,T/2+.22),f); key(s.lo.data,'energy',s.light*gain,f)
def bowl(col=(.34,.40,.47),R=110,z=0):
    """round seamless backdrop, safe for any camera azimuth"""
    pr=[(0,z),(R-30,z)]+[(R-30+30*math.sin(a),z+30-30*math.cos(a)) for a in [i*math.pi/2/20 for i in range(1,21)]]+[(R,z+200)]; K=96
    v=[(q*math.cos(j*math.tau/K),q*math.sin(j*math.tau/K),h) for q,h in pr for j in range(K)]; f=[(i*K+j,i*K+(j+1)%K,(i+1)*K+(j+1)%K,(i+1)*K+j) for i in range(len(pr)-1) for j in range(K)]
    me=bpy.data.meshes.new('bowl'); me.from_pydata(v,[],f); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(simple('cyc',(*col,1),.9,spec=.1))
    o=bpy.data.objects.new('bowl',me); bpy.context.collection.objects.link(o); return o
def studio(col=(.36,.43,.50),z=-.6,back=30,vert=False):
    """seamless sweep; floor at z, wall at y=back"""
    pr=[(-60,z)]+[(back-8+8*math.sin(a),z+8-8*math.cos(a)) for a in [i*math.pi/2/20 for i in range(21)]]+[(back,z+80)]
    me=bpy.data.meshes.new('cyc'); v=[(x,y,h) for y,h in pr for x in(-120,120)]
    me.from_pydata(v,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(pr)-1)]); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.materials.append(simple('cyc',(*col,1),.9,spec=.1)); o=bpy.data.objects.new('cyc',me); bpy.context.collection.objects.link(o); return o
