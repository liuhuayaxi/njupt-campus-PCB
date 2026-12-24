"""Totem -> point cloud for laser engraving inside a 100 x 100 x 100 mm glass cube.

    python points.py                          rebuild totem-in-cube.stl, totem-points.dxf, totem-engrave.gcode
    python points.py --spacing 0.16 --on "M3 S600" --dwell 0.002 --ior 1.52

All files share one frame, in mm: origin at the lower left front corner of the cube, X right, Y back, Z up (0..100).
needs: numpy scipy
"""
import argparse,os,struct,numpy as np
from scipy.spatial import cKDTree
HERE=os.path.dirname(os.path.abspath(__file__)); CUBE=100.
def load(p):
    b=open(p,'rb').read(); n=struct.unpack('<I',b[80:84])[0]; return np.frombuffer(b[84:],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]),count=n)['v'].astype(float)
def fit(v,height):
    """scale to `height`, column axis on the cube axis, centred top to bottom"""
    k=height/(v[...,2].max()-v[...,2].min()); v=v*k; lo=v.reshape(-1,3).min(0); hi=v.reshape(-1,3).max(0); base=v.reshape(-1,3)[v.reshape(-1,3)[:,2]<.05*height]; c=(base.min(0)+base.max(0))/2
    return v+np.array([CUBE/2-c[0],CUBE/2-c[1],(CUBE-height)/2-lo[2]])
def sample(v,h,layer,rng):
    """near-Poisson points on the surface, at least h apart (dart throwing on a dense uniform sample)"""
    e1,e2=v[:,1]-v[:,0],v[:,2]-v[:,0]; cr=np.cross(e1,e2); A=np.linalg.norm(cr,axis=1)/2; n=int(A.sum()/(h*h)*5); t=rng.choice(len(v),n,p=A/A.sum()); r=np.sqrt(rng.random(n)); s=rng.random(n)
    P=v[t,0]*(1-r)[:,None]+v[t,1]*(r*(1-s))[:,None]+v[t,2]*(r*s)[:,None]; P[:,2]=np.round(P[:,2]/layer)*layer; tree=cKDTree(P); pairs=tree.query_pairs(h,output_type='ndarray'); order=rng.permutation(n); rank=np.empty(n,int); rank[order]=np.arange(n)
    alive=np.ones(n,bool); keep=np.zeros(n,bool); a=np.where(rank[pairs[:,0]]<rank[pairs[:,1]],pairs[:,0],pairs[:,1]); b=pairs.sum(1)-a   # a comes first
    while alive.any():   # keep every point that no earlier living point blocks, drop its neighbours, repeat
        live=alive[a]&alive[b]; blocked=np.zeros(n,bool); blocked[b[live]]=True; new=alive&~blocked; keep|=new; alive&=blocked; kill=new[a]&alive[b]; alive[b[kill]]=False
    return P[keep]
def order(P):
    """deepest layer first so finished points never sit in the beam (laser above the cube); serpentine inside a layer"""
    out=[]
    for i,z in enumerate(np.unique(P[:,2])):
        q=P[P[:,2]==z]; row=np.round(q[:,1]/.4).astype(int); key=np.where(row%2==0,q[:,0],-q[:,0]); out.append(q[np.lexsort((key,row if i%2==0 else -row))])
    return np.concatenate(out)
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('--height',type=float,default=80.); a.add_argument('--spacing',type=float,default=.12); a.add_argument('--layer',type=float,default=.08)
    a.add_argument('--on',default='M3 S1000'); a.add_argument('--off',default='M5'); a.add_argument('--dwell',type=float,default=.001); a.add_argument('--ior',type=float,default=1.); a.add_argument('--out',default=HERE); o=a.parse_args()
    v=fit(load(HERE+'/../models/zhanyou-totem-200mm.stl'),o.height); f=np.zeros(len(v),dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')])); f['v']=v
    open(o.out+'/totem-in-cube.stl','wb').write(b'NJUPT totem, 80 mm tall, placed in a 100 mm cube (origin at corner)'.ljust(80,b' ')+struct.pack('<I',len(v))+f.tobytes())
    P=order(sample(v,o.spacing,o.layer,np.random.default_rng(1942))); lo,hi=P.min(0),P.max(0); d=cKDTree(P).query(P,2)[0][:,1]
    assert (lo>5).all() and (hi<CUBE-5).all(),'keep 5 mm clear of every face'
    np.save(o.out+'/points.npy',P.astype(np.float32)) if o.out!=HERE else None
    with open(o.out+'/totem-points.dxf','w') as w:
        w.write('0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1009\n9\n$EXTMIN\n10\n0\n20\n0\n30\n0\n9\n$EXTMAX\n10\n100\n20\n100\n30\n100\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n'); w.write(''.join(f'0\nPOINT\n8\n0\n10\n{x:.2f}\n20\n{y:.2f}\n30\n{z:.2f}\n' for x,y,z in P)); w.write('0\nENDSEC\n0\nEOF\n')
    with open(o.out+'/totem-engrave.gcode','w') as w:
        w.write(f'''; NJUPT totem, engraved inside a {CUBE:.0f} x {CUBE:.0f} x {CUBE:.0f} mm glass cube
; {len(P)} points, one pulse each, min spacing {o.spacing} mm, layer {o.layer} mm, engraved height {o.height:.0f} mm
; box X {lo[0]:.2f}..{hi[0]:.2f}  Y {lo[1]:.2f}..{hi[1]:.2f}  Z {lo[2]:.2f}..{hi[2]:.2f}
; origin: lower left front corner of the cube. Z up, laser above, deepest layer first
; refraction: {'NOT compensated, Z is the true depth position in glass' if o.ior==1 else f'compensated, depth below the top face divided by {o.ior}'}
; GENERIC FILE, NOT TESTED ON A MACHINE. Set power, pulse and dwell for your laser. G4 P is in seconds (GRBL)
G21
G90
{o.off}
'''); last=None
        for x,y,z in P:
            zz=CUBE-(CUBE-z)/o.ior; w.write(f'G0 X{x:.2f} Y{y:.2f}'+(f' Z{zz:.2f}' if zz!=last else '')+f'\n{o.on}\nG4 P{o.dwell:g}\n{o.off}\n'); last=zz
        w.write(f'G0 Z{CUBE+10:.0f}\nM2\n')
    print(len(P),'points; box',lo.round(2),hi.round(2),'; nearest neighbour min %.3f median %.3f mm'%(d.min(),np.median(d)))
