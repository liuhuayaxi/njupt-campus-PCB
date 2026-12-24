# Gerber regions -> triangulated slabs (npz: v,f)
# usage: uv run --with numpy --with pyclipper --with mapbox_earcut python mesh.py OUT.npz
import re,sys,io,zipfile,os,numpy as np,pyclipper as pc,mapbox_earcut as ec
G=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','pcb','gerber','')
def rd(design,layer):
    with zipfile.ZipFile(f'{G}{design}-gerber.zip') as z: return io.StringIO(z.read('PCB-'+layer).decode())
W,H=61.092,88.981
def layers(path):
    dark=True;reg=None;out=[];cur=None
    for l in path:
        l=l.strip()
        if l=='%LPD*%': dark=True
        elif l=='%LPC*%': dark=False
        elif l=='G36*': reg=[]
        elif l=='G37*':
            if out and out[-1][0]==dark: out[-1][1].append(reg)
            else: out.append((dark,[reg]))
            reg=None
        elif reg is not None:
            m=re.match(r'X(-?\d+)Y(-?\d+)D0([12])',l)
            if m[3]=='2': reg.append([])
            reg[-1].append((int(m[1]),int(m[2])))
    return out
def boolean(path):
    acc=[]
    for dark,regs in layers(path):
        ps=[]
        for r in regs:
            c=pc.Pyclipper(); c.AddPaths([p for p in r if len(p)>2],pc.PT_SUBJECT,True); ps+=c.Execute(pc.CT_UNION,pc.PFT_EVENODD,pc.PFT_EVENODD)
        c=pc.Pyclipper()
        if acc: c.AddPaths(acc,pc.PT_SUBJECT,True)
        elif dark: acc=ps; continue
        c.AddPaths(ps,pc.PT_CLIP,True)
        acc=c.Execute(pc.CT_UNION if dark else pc.CT_DIFFERENCE,pc.PFT_NONZERO,pc.PFT_NONZERO)
    return acc
def polys(paths):
    c=pc.Pyclipper(); c.AddPaths(paths,pc.PT_SUBJECT,True); t=c.Execute2(pc.CT_UNION,pc.PFT_NONZERO,pc.PFT_NONZERO); out=[]
    def rec(n):
        for ch in n.Childs:
            out.append([ch.Contour]+[h.Contour for h in ch.Childs])
            for h in ch.Childs: rec(h)
    rec(t); return out
def slab(paths,z0,z1,mirror=False,down=False):
    V=[];F=[];n=0
    for rings in polys(paths):
        rings=[np.array(pc.CleanPolygon(r,60),float) for r in rings]; rings=[r for r in rings if len(r)>2]
        if not rings: continue
        P=np.concatenate(rings)/1e6; ends=np.cumsum([len(r) for r in rings]).astype(np.uint32)
        tri=ec.triangulate_float64(P,ends).reshape(-1,3).astype(int); m=len(P)
        P=P-[W/20,H/20]
        top=np.c_[P,np.full(m,z1)]; bot=np.c_[P,np.full(m,z0)]
        # force CCW caps
        a,b,c=P[tri[:,0]],P[tri[:,1]],P[tri[:,2]]; d1,d2=b-a,c-a; s=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]<0; tri[s]=tri[s][:,::-1]
        V.append(np.r_[top,bot]); F.append(tri+n)
        st=0; q=[]
        for r in rings:
            k=len(r); i=np.arange(k)+st; j=np.roll(i,-1); ccw=pc.Orientation([(int(x),int(y)) for x,y in r]) if st==0 else True
            q.append(np.c_[i,i+m,j]); q.append(np.c_[j,i+m,j+m]); st+=k
        F.append(np.concatenate(q)+n); n+=2*m
    v=np.concatenate(V); f=np.concatenate(F)
    if down: v[:,2]*=-1; f=f[:,::-1]
    return v.astype(np.float32),f.astype(np.int32)
def outline(r=30e4*1):
    pts=[]
    for cx,cy,a0 in((W*1e5-r,H*1e5-r,0),(r,H*1e5-r,90),(r,r,180),(W*1e5-r,r,270)):
        for i in range(17): a=np.radians(a0+i*90/16); pts.append((int(cx+r*np.cos(a)),int(cy+r*np.sin(a))))
    return pts
circ=lambda r,n=64:[(int((57.229+r*np.cos(a))*1e5),int((85.267+r*np.sin(a))*1e5)) for a in np.linspace(0,2*np.pi,n,endpoint=False)]
def diff(a,b):
    c=pc.Pyclipper(); c.AddPaths(a,pc.PT_SUBJECT,True); c.AddPaths(b,pc.PT_CLIP,True); return c.Execute(pc.CT_DIFFERENCE,pc.PFT_NONZERO,pc.PFT_NONZERO)
if __name__=='__main__':
    o={}; Z='zhanyou-totem'
    cu,mk,sk=(boolean(rd(Z,l)) for l in('TopCopper.GTL','TopSolderMask.GTS','TopSilkscreen.GTO'))
    hole=circ(1.53); ring=diff([circ(2.0)],[hole]); T=.08
    o['body']=slab(diff([outline()],[hole]),-T,T-.004)
    o['mask']=slab(diff([outline()],mk+[circ(2.02)]),T-.004,T)
    o['gold']=slab(cu+ring,T-.004,T+.0008); o['silk']=slab(sk,T,T+.0016)
    o['backmask']=slab(diff([outline()],[circ(2.02)]),T-.001,T,down=True); o['backring']=slab(ring,T-.001,T+.0008,down=True)
    for d in ['zhanyou-totem','xianlin-library','xianlin-south-gate','xianlin-sanhao-pavilion']:
        o['b_'+d]=slab(boolean(rd(d,'BottomSilkscreen.GBO')),T,T+.0016,down=True)
    for k,(v,f) in o.items(): print(k,len(v),len(f))
    np.savez_compressed(sys.argv[1],**{k+s:a for k,p in o.items() for s,a in zip(('_v','_f'),p)})
