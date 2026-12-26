"""the real campus as a model, between the real clips and the board. python campus.py air|gate|library|sand --frames i,i,... [--out uhd] [--width 3840] [--spp 48] [--device OPTIX|CPU] [--elsewhere LIST]
Frame numbers count sixtieths of a second from the beginning of the passage: air from the cut to M6, gate from its stop, library in frames of shot B, sand in frames of shot B.
The campus is "Xianlin at dusk" by ErenYeager-LJS, CC BY 4.0 (scene) and MIT (code): https://github.com/ErenYeager-LJS/NJUPT_Blender-by-GPT6.3_Astra . Build it there first; $CAMPUS is that folder.
Changed here: other cameras, daylight, summer leaves, painted surfaces for the model that rises out of the board.
Every picture is written twice: what is seen (16 bit PNG, or linear EXR for the model) and, half as wide, where in the campus each point lies (metres)."""
import sys,os,math,json,time,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); D=json.load(open(os.path.join(H,'campus.json'))); TOP=.0808; FIT=(D['fit']['s'],np.array(D['fit']['R']),np.array(D['fit']['t']))
E=lambda x,p=2.:(lambda x:x**p/(x**p+(1-x)**p))(max(0.,min(1.,x)))
# ---- cameras: right, up, back, position in metres of the campus (X east, Y north), lens on 36 mm
def level(x,y,z,yaw,pit,px): c,s=math.cos,math.sin; d=np.array([s(yaw)*c(pit),c(yaw)*c(pit),-s(pit)]); r=np.array([c(yaw),-s(yaw),0.]); return r,np.cross(r,d),-d,np.array([x,y,z]),px*36/1920
def cam_air(k): a,b=np.array(D['air'][0]),np.array(D['air'][1]); return level(*(a+(b-a)*(k*159/179)/158),1594.36)   # solved on the clip itself
def cam_gate(i): t=i/83; return level(1.73,49.4-107.8*(.487+(.400-.487)*t),1.39,0.,math.atan((540-(662-7*t))/1450),1450.*.87)
S_LIB=.2135/35.9   # the library is laid on ours by its own front, the rest of the campus by the whole map
def cam_library(f):
    v=D['library'][str(int(round(f*2)))]; m=np.array(v[:12]).reshape(3,4); q=lambda w:np.array([w[1],-w[0],w[2]]); p=m[:,3]; u=((p[0]-.443)/S_LIB,(p[1]+.7159)/S_LIB-2.65,(p[2]-TOP)/S_LIB); return q(m[:,0]),q(m[:,1]),q(m[:,2]),np.array([23+u[1],397-u[0],u[2]]),v[12]
# the climb after the dormitories, at a slant, so that the model is seen standing; ends in the plan view the cards start from
_c=None
def climb(f):
    global _c
    if _c is None:
        from scipy.interpolate import CubicSpline; a0,a1=np.array(D['climb'][0]),np.array(D['climb'][1])
        K=[(1080,a1),(1106,(2.15,-1.9,2.3,.75,.9,.05,29.)),(1128,(2.55,-5.6,4.7,.22,.15,.1,32.)),(1158,(1.35,-6.9,6.4,.05,-.05,.1,36.)),(1190,(.25,-3.6,16.5,0.,-.02,0.,44.)),(1234,(0.,-.02,27.4,0.,0.,0.,50.))]; _c=CubicSpline([k for k,_ in K],np.array([v for _,v in K]),bc_type=((1,a1-a0),(1,np.zeros(7))))
    return _c(min(max(f,1080.),1234.))
def look(v): b=v[:3]-v[3:6]; b=b/np.linalg.norm(b); r=np.cross([0,0,1.],b); r/=np.linalg.norm(r); return r,np.cross(b,r),b
def cam_sand(f): v=climb(f); r,u,b=look(v); s,Q,t=FIT; w=lambda a:np.r_[a[:2]@Q.T,a[2]]; return w(r),w(u),w(b),np.r_[(v[:2]-t)@Q.T/s,(v[2]-TOP-sand(f)[0])/s],v[6]
# ---- the model that rises: how high the whole of it floats over the board (board units), how far the light has run from Liyuan (m)
START=(176.,759.); RUN=(1084,1124); DOWN=(1160,1188)
def sand(f):
    if f<RUN[0]: return 0.,-50.
    if f<=DOWN[0]: return .42*E((f-RUN[0]-16)/34,1.8),-20+1500*((f-RUN[0])/(RUN[1]-RUN[0]))**1.5
    return .42*(1-E((f-DOWN[0])/24,1.8)),1240*(1-E((f-DOWN[0]-3)/(DOWN[1]-DOWN[0]-3),1.6))-20
def dusk(k): return 1500+1240*E((k-38)/84)   # opening: the hour in his scene, gold at first, lamps on, night when the board takes over
NAMES=dict(air='U',gate='V',library='W',sand='X')
if __name__=='__main__':
    A=sys.argv[1:]; kind=A[0]; opt=lambda k,d:A[A.index(k)+1] if k in A else d; fr=[int(q) for q in opt('--frames','').split(',')]; wd=int(opt('--width','3840')); spp=int(opt('--spp','48')); C=os.environ['CAMPUS']; B=os.environ.get('PROMO_BUILD',os.path.join(H,'build')); out=os.path.join(B,opt('--out','uhd'),NAMES[kind]); os.makedirs(out,exist_ok=True)
    import bpy; from mathutils import Matrix,Vector
    light=os.path.join(C,'output','model.blend'); t0=time.time()
    if kind=='sand' and not os.path.exists(light):   # once: only what lies inside the campus outline, painted surfaces, lamps and windows on
        bpy.ops.wm.open_mainfile(filepath=os.path.join(C,'output','NJUPT.blend')); s=bpy.context.scene; s.frame_set(2760); kill=[o for c in bpy.data.collections if c.name[:2] in('11','12','13','14','16') for o in c.objects]+[o for o in bpy.data.objects if '无缝灰色背景' in o.name]; bpy.data.batch_remove(list({o.name:o for o in kill}.values()))
        for m in bpy.data.materials:
            if not m.use_nodes: continue
            nt=m.node_tree
            for p in [q for q in nt.nodes if q.type=='BSDF_PRINCIPLED']:
                for k in('Base Color','Roughness','Normal','Metallic','Specular IOR Level','Coat Weight'):
                    if k in p.inputs: [nt.links.remove(l) for l in list(p.inputs[k].links)]
                p.inputs['Base Color'].default_value=(*[.473+.45*x for x in list(m.diffuse_color)[:3]],1); p.inputs['Roughness'].default_value=.55; p.inputs['Metallic'].default_value=0
            [nt.nodes.remove(q) for q in [q for q in nt.nodes if q.type=='TEX_IMAGE']]
        bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=light+'.part.blend',compress=False,copy=True); os.replace(light+'.part.blend',light)
    bpy.ops.wm.open_mainfile(filepath=light if kind=='sand' else os.path.join(C,'output','NJUPT.blend')); s=bpy.context.scene; r=s.render; cy=s.cycles; s.frame_set(2760 if kind=='sand' else 1148)
    for k in bpy.data.collections:
        if '字幕' in k.name or '片尾' in k.name: k.hide_render=True
    c=bpy.data.cameras.new('film'); o=bpy.data.objects.new('film',c); s.collection.objects.link(o); s.timeline_markers.clear(); s.camera=o; c.sensor_width=36; c.clip_start=.5; c.clip_end=30000; c.dof.use_dof=False
    r.engine='CYCLES'; dev=opt('--device','OPTIX')
    if dev!='CPU':
        P=bpy.context.preferences.addons['cycles'].preferences; P.compute_device_type=dev; P.refresh_devices(); [setattr(q,'use',q.type==dev) for q in P.devices]; print('device',[q.name for q in P.devices if q.use],flush=True)
    cy.device='CPU' if dev=='CPU' else 'GPU'; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.03; cy.adaptive_min_samples=12; cy.denoiser='OPENIMAGEDENOISE'; cy.denoising_use_gpu=dev!='CPU'; r.resolution_percentage=100; r.use_persistent_data=True; r.use_motion_blur=False
    if kind in('gate','library'):   # the hour of the real clips: afternoon sun behind the camera, summer leaves
        alt,side,sun,sky,expo=dict(gate=(46,24,4.6,.085,.14),library=(20,30,7.,.060,.22))[kind]; w=bpy.data.worlds.new('day'); s.world=w; w.use_nodes=True; t=w.node_tree; t.nodes.clear(); wo,bg,k=[t.nodes.new(q) for q in('ShaderNodeOutputWorld','ShaderNodeBackground','ShaderNodeTexSky')]; a=math.radians(180-side); e=math.radians(alt); d=Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)))
        k.sky_type='MULTIPLE_SCATTERING'; k.sun_disc=False; k.sun_elevation=e; k.sun_rotation=math.pi/2-a; k.air_density=1.; k.ozone_density=1.6; setattr(k,'aerosol_density',.6) if hasattr(k,'aerosol_density') else None; bg.inputs[1].default_value=sky; t.links.new(k.outputs[0],bg.inputs[0]); t.links.new(bg.outputs[0],wo.inputs[0])
        for l in bpy.data.objects:
            if l.type=='LIGHT' and l.data.type=='SUN':
                l.animation_data_clear(); l.data.animation_data_clear(); l.data.energy=0.
                if '斜阳' in l.name: l.rotation_mode='XYZ'; l.rotation_euler=d.to_track_quat('Z','Y').to_euler(); l.data.energy=sun; l.data.color=(1.,.83,.62); l.data.use_temperature=False; l.data.angle=math.radians(.6)
        green=sorted((m for m in bpy.data.materials if m.name.startswith(('plane','laurel'))),key=lambda m:m.name); n=0
        for me in sorted(bpy.data.meshes,key=lambda q:q.name):
            for i,m in enumerate(me.materials):
                if m and m.name.startswith(('autumn','gin')): me.materials[i]=green[n%len(green)]; n+=1
        s.view_settings.exposure=expo
    if kind=='gate':   # as the clip shows it: no flower beds between the camera and the gate, camphor trees in front of it; a little narrower than he built it
        import bmesh; g=next(q for q in bpy.data.objects if q.name.startswith('门前广场')); m=g.matrix_world; bm=bmesh.new(); bm.from_mesh(g.data); bmesh.ops.delete(bm,geom=[f_ for f_ in bm.faces if max((m@v.co).z for v in f_.verts)>.25 and max((m@v.co).y for v in f_.verts)>-6],context='FACES'); bm.to_mesh(g.data); bm.free(); r.pixel_aspect_x=1/.87
        T=sorted((q for q in bpy.data.meshes if 'planeLarge' in q.name or 'canopy' in q.name),key=lambda q:(-len(q.vertices),q.name))[:4]
        for q in {m_ for t_ in T for m_ in t_.materials if m_ and m_.use_nodes}:   # as bright as in the clip
            nt=q.node_tree
            for n_ in [v for v in nt.nodes if v.type.startswith('BSDF')]:
                c_=n_.inputs.get('Base Color') or n_.inputs.get('Color')
                if c_ is None or q.name in('trunk','trunk2','twig','limewash'): continue
                h_=nt.nodes.new('ShaderNodeHueSaturation'); h_.inputs['Value'].default_value=2.3; h_.inputs['Saturation'].default_value=1.05; h_.inputs['Hue'].default_value=.485
                if c_.is_linked: nt.links.new(c_.links[0].from_socket,h_.inputs['Color'])
                else: h_.inputs['Color'].default_value=c_.default_value
                nt.links.new(h_.outputs[0],c_)
        for i,(x,y,h) in enumerate(((-22.5,45.5,14.2),(-17.2,47.5,12.8),(-13.2,51.,10.8),(13.8,51.,10.6),(17.6,47.,13.4),(23.4,45.,14.6))):
            q=T[i%len(T)]; z=[v.co.z for v in q.vertices]; k=h/(max(z)-min(z)); t=bpy.data.objects.new('gate tree %d'%i,q); s.collection.objects.link(t); t.location=(x,y,0); t.scale=(k*1.12,k*1.12,k); t.rotation_euler=(0,0,1.3*i)
    O=[]
    if kind=='sand':
        s.animation_data_clear(); [s.view_layers.remove(l) for l in list(s.view_layers) if l.name!='独立校界' and len(s.view_layers)>1]; vl=s.view_layers[0]; vl.use=True
        for q in vl.layer_collection.children:
            if q.name[:2]=='17': q.exclude=False
        w=bpy.data.worlds.new('model'); s.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.42,.55,.85,1); b.inputs[1].default_value=.16; k=bpy.data.lights.new('soft','SUN'); q=bpy.data.objects.new('soft',k); s.collection.objects.link(q); k.energy=.95; k.color=(.80,.88,1.); k.angle=.12; q.rotation_euler=(.72,.35,.4); r.film_transparent=True; bpy.context.view_layer.update()
        for x in bpy.data.objects:
            if x.type=='LIGHT' and x.users_collection and x.users_collection[0].name[:2]=='15': x.data.animation_data_clear(); x.data.energy*=.28
            if x.type in('MESH','CURVE') and '周界底座' not in x.name: g=x.matrix_world@(sum((Vector(v) for v in x.bound_box),Vector())/8); O.append((x,x.scale[2],math.hypot(g.x-START[0],g.y-START[1])))
    if kind=='library': r.use_border=True; r.use_crop_to_border=False; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=.44,1.,0.,1.   # left of the red line stands the real clip
    s.view_layers[0].use_pass_position=True; im=r.image_settings; last=None; s.view_layers[0].use_pass_position=True; print('open %.0f s'%(time.time()-t0),flush=True)
    def pose(i):
        global last
        f=i/2
        if kind=='air': h=dusk(f); s.frame_set(int(h),subframe=h-int(h)); s.camera=o
        if kind=='sand':
            F=sand(f)[1]
            for x,z,d in O if F!=last else []: u=max(0.,min(1.,(F-d)/170.)); x.scale[2]=z*max(.002,1-(1-u)**3+.10*math.sin(math.pi*u)*u) if u<1 else z   # everything stands up as the light reaches it, a little past its height and back
            last=F
        a,u,b,q,c.lens=dict(air=cam_air,gate=cam_gate,library=cam_library,sand=cam_sand)[kind](f); o.matrix_world=Matrix(((a[0],u[0],b[0],q[0]),(a[1],u[1],b[1],q[1]),(a[2],u[2],b[2],q[2]),(0,0,0,1)))
    def shoot(i,tail,ext):
        p=os.path.join(out,'%04d'%i)+tail
        if os.path.exists(p+ext) or '%s/%04d'%(NAMES[kind],i)+tail in there(): return
        t=time.time(); pose(i); r.filepath=p+'.part'+ext; bpy.ops.render.render(write_still=True); os.replace(p+'.part'+ext,p+ext); print('CAMPUS',kind,i,tail or 'picture','%.1f s'%(time.time()-t),flush=True)
    def there():   # what another machine has made already, read again before every picture
        try: return set(open(opt('--elsewhere','')).read().split())
        except OSError: return ()
    # all pictures first, then all positions: nothing has to be loaded twice into the card when only the camera moves
    r.resolution_x,r.resolution_y=wd,wd*9//16; cy.samples=spp; cy.use_denoising=True; r.use_compositing=kind!='sand'
    if kind=='sand': im.media_type='MULTI_LAYER_IMAGE'; im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16'
    else: im.media_type='IMAGE'; im.file_format='PNG'; im.color_mode='RGB'; im.color_depth='16'; im.compression=15
    for i in fr: shoot(i,'','.exr' if kind=='sand' else '.png')
    r.resolution_x,r.resolution_y=wd//2,wd*9//32; cy.samples=1; cy.use_denoising=False; r.use_compositing=False; im.media_type='MULTI_LAYER_IMAGE'; im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16' if kind=='sand' else '32'
    for i in fr: shoot(i,'p','.exr')
    os._exit(0)
