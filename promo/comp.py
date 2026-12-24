# compositing: captions, 2D->3D scan wipe, light grading, encode
# uv run --with numpy --with opencv-python-headless --with skia-python python comp.py OUT.mp4 AUDIO.wav [--still f,f,...] [--frames DIR]
import os,sys,subprocess,glob,numpy as np,cv2,skia
from multiprocessing import get_context
Pool=get_context("spawn").Pool
from plan import *
HERE=os.path.dirname(os.path.abspath(__file__)); BUILD=os.environ.get('PROMO_BUILD',os.path.join(HERE,'build')); FRS=[os.path.join(BUILD,d) for d in os.environ.get('PROMO_FRAMES','frames').split(';')]
W,H=1920,1080; N=TOTAL
INK=(14,23,33); WHT=(255,255,255); GOLD=(236,182,92); RED=(240,52,34); PANEL=(15,25,36); PW=730
def font(w):
    c={'H':[os.path.join(BUILD,'heavy.otf'),'~/Library/Fonts/SourceHanSansCN-Heavy.otf','/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'],'M':[os.path.join(BUILD,'medium.otf'),'~/Library/Fonts/SourceHanSansCN-Medium.otf','/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc']}[w]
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
    """no captions anywhere except the repository name and its address at the very end (place names are real letters in the 3D scene)"""
    o=TITLE
    if f<o: return
    k=eio((f-o)/20); z=9999; sh=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(W,0)],[skia.Color(12,20,29,int(244*k)),skia.Color(12,20,29,int(226*k)),skia.Color(12,20,29,int(50*k))],[0.,.42,.86]); c.drawRect(skia.Rect.MakeWH(W,H),skia.Paint(Shader=sh))
    text(c,'GitHub',X,500,92,'H',GOLD,f,o+10,z); text(c,'njupt-campus-PCB',X,632,108,'H',WHT,f,o+14,z); wd=F('H',108).measureText('njupt-campus-PCB'); e=eio((f-o-28)/26)
    if e>0:
        c.drawRect(skia.Rect.MakeXYWH(X+3,676,wd*e,9),skia.Paint(AntiAlias=True,Color=skia.Color(*RED)))
        text(c,'github.com/liuhuayaxi/njupt-campus-PCB',X+4,750,42,'M',(198,210,222),f,o+42,z)
        if e<1: c.drawCircle(X+3+wd*e,680.5,13,skia.Paint(AntiAlias=True,Color=skia.Color(255,150,130),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,4)))
def overlay(img,f):
    rgba=np.dstack([img[:,:,::-1],np.full(img.shape[:2],255,np.uint8)]).copy(); s=skia.Surface(rgba,colorType=skia.kRGBA_8888_ColorType); captions(s.getCanvas(),f); s.flushAndSubmit(); return rgba[:,:,2::-1].copy()
_ls={}
def listing(shot):
    if shot not in _ls: _ls[shot]={int(os.path.basename(x)[:4]):x for q in FRS[::-1] for x in glob.glob(os.path.join(q,shot,'*.png'))}   # the first folder in PROMO_FRAMES wins
    return _ls[shot]
def load(shot,k):
    if shot[0]=='M' or shot[:2]=='R_':
        d=os.path.join(BUILD,'foot',shot); p=f'{d}/{k+1:04d}.jpg'
    else:
        L=listing(shot)
        if k not in L and (not L or '--strict' in sys.argv): raise SystemExit(f'missing {shot} {k}')
        p=L[k] if k in L else L[min(L,key=lambda q:abs(q-k))]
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
    real=grade(real)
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
        pcb=bloom(load('B',min(LOCK-1,k-72)).astype(np.float32),.42); e=(yy-f2+(rnd-.5)*170); m2=np.clip(e/10+.5,0,1)[...,None]; edge=np.exp(-(e/13)**2)[...,None]*(g*np.clip(1.5-t/2.6,0,1))[...,None]; out=out*(1-m2)+pcb*m2+edge*np.array([40,70,255],np.float32)*.85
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
def sunset(k): s=min(100.99,k*101/146); q=int(s); z=s-q; return grade(load('M1',q).astype(np.float32)*(1-z)+load('M1',q+1)*z)
def unfold(k):
    """the real square spreads out from the foot of the totem, stays while the drone flies, and is drawn back in"""
    i=k-AIR0; im=load('G',k).astype(np.float32); real=grade(load('R_air',i).astype(np.float32)); p=air_pose(i); f_=AIRF; d=np.array([math.sin(p[4])*math.cos(p[3]),math.cos(p[4])*math.cos(p[3]),-math.sin(p[3])]); r=np.cross(d,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,d); q=np.array([0,0,2.2])-np.array(p[:3]); cx=W/2+f_*(q@r)/(q@d); cy=H/2-f_*(q@u)/(q@d)
    a=eio(i/20,1.7); b=eio((AIRN-1-i)/20,1.7); R=2500.*min(a,b); rr=np.hypot(xx-cx,(yy-cy)*1.35); w=26+.05*R; m=np.clip((R-rr)/w+.5,0,1)[...,None]; m=m*m*(3-2*m); g=min(1.,R/300)*min(1.,max(0.,(2500-R)/400)); out=im*(1-m)+real*m
    e=np.abs(rr-R)[...,None]; return out+np.array([80,178,255],np.float32)*(np.exp(-(e/5.)**2)*.9+np.exp(-e/70)*.30)*g
LUM=np.array([.114,.587,.299],np.float32)
def grade(im,sat=.80):
    """one calm look for clips from different years: less saturation, soft shoulder, slightly cool shadows and warm lights"""
    y=(im@LUM)[...,None]; x=np.clip((y+(im-y)*sat)/255,0,1); x=x*x*(3-2*x)*.45+x*.55; x=x/(1+.12*x)*1.09; t=x.mean(2,keepdims=True); return np.clip(x+(1-t)**2*np.array([.020,.006,-.006],np.float32)+t**2*np.array([-.020,.002,.016],np.float32),0,1)*255
def redline(im,x,g=1.,tilt=0.):
    d=np.abs(xx-x-tilt*(yy-H/2))[...,None]; im+=np.array([60,70,255],np.float32)*(np.exp(-(d/1.7)**2)*1.25*g)+np.array([22,30,235],np.float32)*(np.exp(-d/9)*.55*g+np.exp(-d/60)*.20*g); return im
def take(k):
    """the board shot; at each stop the red line opens the real place, filmed from the same camera position"""
    im=load('B',k).astype(np.float32); im=bloom(im,.42)
    for nm,clip,b,n,_ in STOPS:
        i=k-b
        if 0<=i<n:
            real=load(clip,(n-1-i) if clip=='R_totem' else i).astype(np.float32); real=grade(real); L,R=wipe(i,n); L*=W; R*=W; flip=clip=='R_teach'; L,R=(W-R,W-L) if flip else (L,R); m=np.clip(xx-L+.5,0,1)*np.clip(R-xx+.5,0,1); m=m[...,None]; im=im*(1-m)+real*m
            for e in (L,R):
                if 0<e<W: im=redline(im,e,1. if i<IN+HOLD else 1.25)
    return im
def frame(f):
    for shot,a,b in SEG:
        if a<=f<b: break
    k=f-a
    if shot=='G' and AIR0<=k<AIR0+AIRN: im=unfold(k)
    elif shot=='M6': im=morph(k)
    elif shot=='M1': im=sunset(k)
    elif shot=='B': im=take(k+LOCK)
    elif shot=='L' and k<GLASS: q=eio((k+1)/(GLASS+1),1.5); im=load('G',GEND+k).astype(np.float32)*(1-q)+load('L',k).astype(np.float32)*q
    else: im=load(shot,min(k,RENDER[shot]-1)).astype(np.float32)
    # overlaps: the outgoing shot keeps running underneath
    if shot=='M6' and k<26: q=eio((k+1)/27,1.6); a=sunset(120+k); g_=np.clip(1-abs(q-.5)*2,0,1); im=a*(1-q)+im*q; im=im+(cv2.GaussianBlur(cv2.resize(im,(W//8,H//8)),(0,0),12).repeat(8,0).repeat(8,1)*.22+np.array([14,30,44],np.float32))*g_
    for s_,p_,n_,e_ in (('E','B',12,1.6),('G','E',12,1.6),('S','L',5,1.),('J','K',11,1.5)):
        if shot==s_ and k<n_: q=eio((k+1)/(n_+1),e_); im=load(p_,min(RENDER[p_]-1,{'B':RENDER['B'],'E':239,'L':420,'K':KJ}[p_]+k)).astype(np.float32)*(1-q)+im*q
    if shot=='K' and k<20:   # gold spreads over the print from the middle of the crest
        old=load('S',min(RENDER['S']-1,480+k)).astype(np.float32); R=-.35+2.1*eio((k+1)/21,1.5); q=np.hypot(xx-W/2,(yy-H/2)*1.1)/(W/2); m=np.clip((R-q)/.42+.5,0,1)[...,None]; m=m*m*(3-2*m); im=old*(1-m)+im*m; im+=np.array([70,170,255],np.float32)*(np.exp(-((q-R)/.13)**2)*.30*min(1,(20-k)/6))[...,None]
    im=im*VIG
    if f>=TITLE: im=overlay(np.clip(im,0,255).astype(np.uint8),f).astype(np.float32)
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
    out,wav=sys.argv[1:3]; RG=[int(x) for x in sys.argv[sys.argv.index('--range')+1].split(',')] if '--range' in sys.argv else [0,N,1]; ids=list(range(*RG))
    size=sys.argv[sys.argv.index('--size')+1] if '--size' in sys.argv else f'{W}:{H}'
    p=subprocess.Popen([os.environ.get('FFMPEG','ffmpeg'),'-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',f'{30/RG[2]:g}','-i','-','-ss',f'{RG[0]/30:.4f}','-i',wav,'-vf',f'scale={size}:out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','17','-maxrate','22M','-bufsize','44M','-profile:v','high','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-ar','48000','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    GM()
    with Pool(max(2,os.cpu_count()-2)) as pool:
        for i,b in enumerate(pool.imap(job,ids,chunksize=4)):
            p.stdin.write(b)
            if i%240==0: print(i,flush=True)
    p.stdin.close(); print('exit',p.wait())
