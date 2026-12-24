# compositing: captions, 2D->3D scan wipe, light grading, encode
# uv run --with numpy --with opencv-python-headless --with skia-python python comp.py OUT.mp4 AUDIO.wav [--still f,f,...] [--frames DIR]
import os,sys,subprocess,glob,numpy as np,cv2,skia
from multiprocessing import Pool
HERE=os.path.dirname(os.path.abspath(__file__)); BUILD=os.environ.get('PROMO_BUILD',os.path.join(HERE,'build')); FR=os.path.join(BUILD,'frames')
W,H,N=1920,1080,3720
SEG=[('M1',0,60),('M2',60,120),('M3',120,180),('M4',180,240),('M5',240,300),('M6',300,480),('B',480,780),('C',780,900),('D',900,1320),('E',1320,1560),('F',1560,1605),('G1',1605,1680),('G2',1680,1740),('G3',1740,1800),('G4',1800,1860),('L',1860,2040),('P',2040,2280),('S',2280,2640),('K1',2640,2760),('K2',2760,2940),('J',2940,3720)]
INK=(14,23,33); WHT=(255,255,255); GOLD=(236,182,92); RED=(240,52,34); PANEL=(15,25,36); PW=730
def font(w):
    c={'H':[os.path.join(BUILD,'heavy.otf'),'~/Library/Fonts/SourceHanSansCN-Heavy.otf','/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'],'M':['~/Library/Fonts/SourceHanSansCN-Medium.otf','/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc']}[w]
    for p in c:
        p=os.path.expanduser(p)
        if os.path.exists(p): return skia.Typeface.MakeFromFile(p,2 if p.endswith('ttc') else 0)
TF={}
def F(w,s):
    if w not in TF: TF[w]=font(w)
    f=skia.Font(TF[w],s); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f
def eo(x,p=3): x=max(0.,min(1.,x)); return 1-(1-x)**p
def eio(x,p=2.4): x=max(0.,min(1.,x)); return x**p/(x**p+(1-x)**p)
def text(c,s,x,y,size,w,col,f,a,b,delay=0,shadow=0):
    """line slides up from behind its baseline on frame a, fades out before frame b"""
    k=f-a-delay
    if k<0 or f>=b: return
    e=eo(k/11,3.4); al=min(1,(b-f)/6); ft=F(w,size); c.save(); c.clipRect(skia.Rect.MakeLTRB(x-20,y-size*1.02,W,y+size*.26))
    p=skia.Paint(AntiAlias=True,Color=skia.Color(*col,int(255*al)))
    if shadow:
        q=skia.Paint(AntiAlias=True,Color=skia.Color(0,0,0,int(150*al)),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,14)); c.drawString(s,x,y+(1-e)*size*1.25,ft,q)
    c.drawString(s,x,y+(1-e)*size*1.25,ft,p); c.restore()
X=112
def captions(c,f):
    """no captions anywhere except the repository name at the very end (place names are real letters in the 3D scene)"""
    o=3604
    if f<o: return
    k=eio((f-o)/20); z=9999; sh=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(W,0)],[skia.Color(12,20,29,int(244*k)),skia.Color(12,20,29,int(226*k)),skia.Color(12,20,29,int(50*k))],[0.,.42,.86]); c.drawRect(skia.Rect.MakeWH(W,H),skia.Paint(Shader=sh))
    text(c,'GitHub',X,500,92,'H',GOLD,f,o+10,z); text(c,'njupt-campus-PCB',X,632,108,'H',WHT,f,o+14,z); wd=F('H',108).measureText('njupt-campus-PCB'); e=eio((f-o-28)/26)
    if e>0:
        c.drawRect(skia.Rect.MakeXYWH(X+3,676,wd*e,9),skia.Paint(AntiAlias=True,Color=skia.Color(*RED)))
        if e<1: c.drawCircle(X+3+wd*e,680.5,13,skia.Paint(AntiAlias=True,Color=skia.Color(255,150,130),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,4)))
def overlay(img,f):
    rgba=np.dstack([img[:,:,::-1],np.full(img.shape[:2],255,np.uint8)]).copy(); s=skia.Surface(rgba,colorType=skia.kRGBA_8888_ColorType); captions(s.getCanvas(),f); s.flushAndSubmit(); return rgba[:,:,2::-1].copy()
def load(shot,k):
    foot=shot[0]=='M'; d=os.path.join(BUILD,'foot',shot) if foot else os.path.join(FR,shot); p=f'{d}/{k+1:04d}.jpg' if foot else f'{d}/{k:04d}.png'
    if not os.path.exists(p):
        c=sorted(glob.glob(d+'/*.??g'))
        if not c or '--strict' in sys.argv: raise SystemExit('missing '+p)
        p=min(c,key=lambda q:abs(int(os.path.basename(q)[:4])-k))
    im=cv2.imread(p); return im if im.shape[1]==W else cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)
# ---- the aerial turns into the board. Same drone pose as shotB
POSE=np.array([(.1288,-4.6456,.8259,.2102,.0297,.0006,1594.36),(.1201,-4.8071,.8587,.2115,.0294,.0005,1594.36)]); BW,BH=6.1092,8.8981
def gerber_mask(layer,ppm=40):
    """rasterise one Gerber layer of the shared front, 0..255"""
    out=os.path.join(BUILD,f'gm_{layer}.png')
    if os.path.exists(out): return cv2.imread(out,0)
    import zipfile,re
    t=zipfile.ZipFile(os.path.join(HERE,'..','pcb','gerber','zhanyou-totem-gerber.zip')).read('PCB-'+layer).decode(); w,h=round(BW*10*ppm),round(BH*10*ppm); a=np.zeros((h,w,4),np.uint8); s=skia.Surface(a,colorType=skia.kRGBA_8888_ColorType); c=s.getCanvas(); c.clear(skia.ColorBLACK); c.scale(ppm/1e5,-ppm/1e5); c.translate(0,-BH*1e6); q=skia.Paint(AntiAlias=True); dark=True; p=None
    for ln in t.splitlines():
        if ln.startswith('%LP'): dark=ln[3]=='D'
        elif ln=='G36*': p=skia.Path(); p.setFillType(skia.PathFillType.kEvenOdd)
        elif ln=='G37*': q.setColor(skia.ColorWHITE if dark else skia.ColorBLACK); c.drawPath(p,q); p=None
        elif p is not None:
            m=re.match(r'X(-?\d+)Y(-?\d+)D0([12])',ln)
            if m: (p.moveTo if m[3]=='2' else p.lineTo)(int(m[1]),int(m[2]))
    s.flushAndSubmit(); r=a[:,:,0].copy(); cv2.imwrite(out,r); return r
def axes(p):
    d=np.array([np.sin(p[4])*np.cos(p[3]),np.cos(p[4])*np.cos(p[3]),-np.sin(p[3])]); r=np.cross(d,[0,0,1.]); r/=np.linalg.norm(r); return d,r,np.cross(r,d)
def morph(k):
    """k: 0..179. gold traces draw themselves over the real campus, then the ground flips to the board tile by tile"""
    s=k*159/179; i=int(s); a=s-i; real=load('M6',i).astype(np.float32); real=real if a<.02 or i>=159 else real*(1-a)+load('M6',i+1)*a
    if k<46: return real
    p=POSE[0]+(POSE[1]-POSE[0])*k/180; d,r,u=axes(p); U=(xx-W/2)/p[6]; V=(H/2-yy)/p[6]; dz=d[2]+r[2]*U+u[2]*V; g=dz<-1e-3; t=np.where(g,(.08-p[2])/np.where(g,dz,-1),0); mx=p[0]+t*(d[0]+r[0]*U+u[0]*V); my=p[1]+t*(d[1]+r[1]*U+u[1]*V)
    q=np.array([[-BW/2,BH/2],[BW/2,BH/2],[BW/2,-BH/2],[-BW/2,-BH/2]]); cu,sk=GM(); hh,ww=cu.shape; uvx=((mx/BW+.5)*ww).astype(np.float32); uvy=((.5-my/BH)*hh).astype(np.float32); uvx[~g]=-9; uvy[~g]=-9
    lod=np.clip(t/9.,0,1)[...,None]; ln=cv2.remap(cu,uvx,uvy,cv2.INTER_LINEAR)[...,None]/255.; si=cv2.remap(sk,uvx,uvy,cv2.INTER_LINEAR)[...,None]/255.
    rnd=np.sin(np.floor(mx*5.)*12.9898+np.floor(my*3.2)*78.233)*43758.5453; rnd=(rnd-np.floor(rnd)); rnd=.5+(rnd-.5)*np.clip(1.5-t/2.6,0,1); rnd[~g]=.5
    f1=H*1.06-H*1.16*eio((k-46)/70,1.7); f2=H*1.12-H*1.34*eio((k-92)/82,1.8)
    m1=np.clip((yy-f1)/46+.5,0,1)[...,None]; near=np.exp(-np.clip((yy-f1),0,None)/110)[...,None]*m1
    dim=1-.62*m1*np.clip((k-46)/60,0,1); base=real*dim*(1-m1*np.array([-.04,.05,.16],np.float32)*np.clip((k-46)/60,0,1))
    lines=ln*np.array([70,176,255],np.float32)*(.85+1.3*near)+si*np.array([235,225,215],np.float32)*(.28+.6*near); lines=lines*m1*(1-.45*lod); gl=cv2.resize(cv2.GaussianBlur(cv2.resize(lines,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),5),(W,H)); out=base*(1-.72*np.maximum(ln,si*.5)*m1)+lines+gl*.75
    if k>=72:
        pcb=load('B',min(107,k-72)).astype(np.float32); e=(yy-f2+(rnd-.5)*170); m2=np.clip(e/10+.5,0,1)[...,None]; edge=np.exp(-(e/13)**2)[...,None]*(g*np.clip(1.5-t/2.6,0,1))[...,None]; out=out*(1-m2)+pcb*m2+edge*np.array([40,70,255],np.float32)*.85
        d2=np.abs(yy-f2)[...,None]; out+=np.array([34,52,240],np.float32)*(np.exp(-(d2/2.4)**2)*1.1+np.exp(-d2/34)*.5)*min(1,(k-88)/6 if k>88 else 0)
    return out
_gm=[]
def GM():
    if not _gm: _gm.extend(cv2.GaussianBlur(gerber_mask(x),(0,0),.8) for x in('TopCopper.GTL','TopSilkscreen.GTO'))
    return _gm
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); VIG=(1-.16*np.clip(((xx/W-.5)**2*1.1+(yy/H-.5)**2*1.3)*2.2,0,1))[...,None]
def bloom(im,amt,th=170):
    s=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA).astype(np.float32); m=np.clip((s.max(2,keepdims=True)-th)/(255-th),0,1); red=np.clip((s[:,:,2:]-s[:,:,:1]*1.5)/110,0,1); s=s*m*red
    g=cv2.GaussianBlur(s,(0,0),7)*.8+cv2.GaussianBlur(s,(0,0),26)*.9; return im.astype(np.float32)+cv2.resize(g,(W,H))*amt
def frame(f):
    for shot,a,b in SEG:
        if a<=f<b: break
    k=f-a
    if shot=='F':
        top=load('E',239).astype(np.float32); bot=load('F',0).astype(np.float32); y=H*1.02-H*1.06*eio((k-5)/34,1.8); m=np.clip(yy-y+.5,0,1)[...,None]; im=top*(1-m)+bot*m
        if 4<k<41: d=np.abs(yy-y)[...,None]; im+=np.array([34,52,240],np.float32)*(np.exp(-(d/2.2)**2)*1.1+np.exp(-d/26)*.45)
    elif shot=='M6': im=morph(k)
    elif shot[0]=='M': im=load(shot,k).astype(np.float32)
    else:
        k=k+108 if shot=='B' else min(k,659) if shot=='J' else k; im=load(shot,k)
        im=bloom(im,.55) if shot=='B' else bloom(im,.55*(1-k/26)) if shot=='C' and k<26 else im.astype(np.float32)
    im=im*VIG
    if f>=3604: im=overlay(np.clip(im,0,255).astype(np.uint8),f).astype(np.float32)
    if f<14: im*=(f/14)**1.3
    if f>=N-16: im*=max(0,(N-1-f)/15)**1.2
    rng=np.random.default_rng(f); g=cv2.resize(rng.normal(0,1,(H//2,W//2)).astype(np.float32),(W,H))*1.4
    return np.clip(im+g[...,None],0,255).astype(np.uint8)
def still(f): cv2.setNumThreads(1); cv2.imwrite(os.path.join(BUILD,f'still_{f:04d}.png'),frame(f)); print('still',f,flush=True)
def job(f): cv2.setNumThreads(1); return frame(f).tobytes()
if __name__=='__main__':
    if '--still' in sys.argv:
        a=sys.argv[sys.argv.index('--still')+1]; fs=list(range(15,N,30)) if a=='1fps' else [int(x) for x in a.split(',')]
        if a=='1fps' or len(fs)>8: GM()
        with Pool(min(6,max(1,os.cpu_count()-2))) as pool: pool.map(still,fs,chunksize=1)
        sys.exit()
    out,wav=sys.argv[1:3]
    p=subprocess.Popen([os.environ.get('FFMPEG','ffmpeg'),'-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-i',wav,'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','17','-maxrate','22M','-bufsize','44M','-profile:v','high','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-ar','48000','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    GM()
    with Pool(max(2,os.cpu_count()-2)) as pool:
        for i,b in enumerate(pool.imap(job,range(N),chunksize=4)):
            p.stdin.write(b)
            if i%240==0: print(i,flush=True)
    p.stdin.close(); print('exit',p.wait())
