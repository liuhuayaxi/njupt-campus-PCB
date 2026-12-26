# compositing: captions, 2D->3D scan wipe, light grading, encode
# uv run --with numpy --with opencv-python-headless --with skia-python python comp.py OUT.mp4 AUDIO.wav [--still f,f,...] [--frames DIR]
import os,sys,json,subprocess,glob,numpy as np,cv2,skia
from multiprocessing import get_context
from collections import deque
Pool=get_context("spawn").Pool
from plan import *
HERE=os.path.dirname(os.path.abspath(__file__)); BUILD=os.environ.get('PROMO_BUILD',os.path.join(HERE,'build')); FRS=[os.path.join(BUILD,d) for d in os.environ.get('PROMO_FRAMES','frames').split(';')]
W,H=1920,1080; N=TOTAL   # W,H: the layout in which every position, width and blur below is written
UHD='--uhd' in sys.argv; HDR='--hdr' in sys.argv; U=2 if UHD else 1; SUB=2 if UHD else 1; PX,PY=W*U,H*U   # --uhd: 3840x2160, 60 pictures a second. --hdr: PQ, BT.2020, 10 bit
WHITE_NITS,PEAK_NITS=203.,1000.; HMAX=PEAK_NITS/WHITE_NITS if HDR else 1.
enc=lambda x:np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,1e-9)**(1/2.4)-.055); dec=lambda v:np.where(v<=.04045,v/12.92,((np.maximum(v,0)+.055)/1.055)**2.4); TOP=255*float(enc(np.float64(HMAX)))   # code values above 255 are brighter than paper white
def neutral(c):
    """scene-linear -> code values 0..TOP. The Khronos PBR Neutral curve the previews are rendered with; for HDR the shoulder runs up to the peak of the screen instead of paper white"""
    c=np.maximum(c,0).astype(np.float32); x=c.min(2,keepdims=True); c=c-np.where(x<.08,x-6.25*x*x,.04); pk=c.max(2,keepdims=True); s=.8-.04; d=HMAX-s; m=pk>s
    n=np.where(m,HMAX-d*d/np.maximum(pk+d-s,1e-6),pk); c=c*np.where(m,n/np.maximum(pk,1e-6),1.); g=np.where(m,1-1/(.15*(pk-n)+1),0.); return (enc(c*(1-g)+n*g)*255).astype(np.float32)
LAST=lambda shot:RENDER[shot]-LEAD.get(shot,0)-1/SUB
INK=(14,23,33); WHT=(255,255,255); GOLD=(236,182,92); RED=(240,52,34); PANEL=(15,25,36); PW=730
def font(w):
    c={'H':[os.path.join(BUILD,'heavy.otf'),'~/Library/Fonts/SourceHanSansCN-Heavy.otf','/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'],'M':[os.path.join(BUILD,'medium.otf'),'~/Library/Fonts/SourceHanSansCN-Medium.otf','/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'],
       'N':[os.path.join(BUILD,'names.ttf'),'C:/Windows/Fonts/STXINGKA.TTF','~/Library/Fonts/STXINGKA.TTF']}[w]   # N: the running script (xingkai) for the people in the thanks
    for p in c:
        p=os.path.expanduser(p)
        if os.path.exists(p): return skia.Typeface.MakeFromFile(p,2 if p.endswith('ttc') else 0)
    if w=='N' and '--strict' in sys.argv: raise FileNotFoundError('no running script font for the names')
    return font('H')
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
def label(c,s,x,y,size,ink,f,a,b):
    """a name floats in: letter by letter, out of focus to sharp, and drifts off the same way. No panel, no second line"""
    ft=F('H',size)
    for i,g in enumerate(s):
        w=ft.measureText(s[:i]); k=f-a-1.6*i; o=eo(k/20,2.6); q=eio((b-f)/14,1.6); al=o*q
        if k<=0 or al<=0: continue
        bl=(1-o)*9+(1-q)*7; yy_=y+(1-o)*34-(1-q)*16; col=INK if ink else WHT; mf=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,bl) if bl>.3 else None
        c.drawString(g,x+w,yy_,ft,skia.Paint(AntiAlias=True,Color=skia.Color(*((255,255,255,int(120*al)) if ink else (0,0,0,int(130*al)))),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,16)))
        c.drawString(g,x+w,yy_,ft,skia.Paint(AntiAlias=True,Color=skia.Color(*col,int(255*al)),MaskFilter=mf))
CRED=os.path.join(BUILD,'credits.json'); CREDITS=json.load(open(CRED,encoding='utf-8')) if os.path.exists(CRED) else []   # [["role",["name",...]],...]; kept out of the repository
def captions(c,f):
    """the names of the six things, then the repository and the thanks at the very end (place names are real letters in the 3D scene)"""
    for s,a,b,x,y,ink in NAMES:
        if a<=f<b: label(c,s,x,y,88,ink,f,a,b)
    for s,a,b,x,y,z in ASK:
        if a<=f<b: label(c,s,x,y,z,False,f,a,b)
    o=TITLE
    if f<o: return
    t=THANKS if CREDITS else 9999; k=eio((f-o)/20); k2=eio((f-t+10)/26); # (the dark veil itself is laid on in veil(), in floating point, so that it shows no bands)
    text(c,'GitHub',X,500,92,'H',GOLD,f,o+10,t); text(c,'njupt-souvenirs',X,632,108,'H',WHT,f,o+14,t); wd=F('H',108).measureText('njupt-souvenirs'); e=eio((f-o-28)/26)*(1-k2)
    red=lambda w_,y: (c.drawRect(skia.Rect.MakeXYWH(X+3,y,w_,9),skia.Paint(AntiAlias=True,Color=skia.Color(*RED))),)
    if f<t: text(c,'github.com/liuhuayaxi/njupt-souvenirs',X+4,758,51,'M',(214,224,234),f,o+30,t)
    if not CREDITS or f<t-10:
        if e>0: red(wd*e,676)
        if 0<e<1: c.drawCircle(X+3+wd*e,680.5,13,skia.Paint(AntiAlias=True,Color=skia.Color(255,150,130),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,4)))
        return
    # the red line travels up and becomes the rule under the thanks
    red(wd+(196-wd)*k2,676+(384-676)*k2); text(c,'致谢',X,346,100,'H',GOLD,f,t+8,9999); y=500
    for i,(role,who) in enumerate(CREDITS):
        d=t+18+10*i; text(c,role,X,y,46,'M',(158,174,190),f,d,9999); x=X+176; rows=[who[j:j+3] for j in range(0,len(who),3)]
        for r_ in rows:
            for j,n_ in enumerate(r_): text(c,n_,x+j*270,y+4,76,'N',WHT,f,d+4+3*j,9999)
            y+=94
        y+=34
def veil(img,f):
    """the end cards darken the family behind them, more on the left where the letters are"""
    if f<TITLE: return img
    k=eio((f-TITLE)/20); k2=eio((f-THANKS+10)/26) if CREDITS else 0.; m=lambda u,v:k*(u+(v-u)*k2)/255
    al=np.interp(xx[:1]/W,[0.,.42,.86,1.],[m(244,250),m(226,244),m(96,160),m(96,160)]).astype(np.float32)[...,None]; return img*(1-al)+np.array([29,20,12],np.float32)*al
def overlay(img,f):
    img=veil(img,f)
    q=np.zeros((PY,PX,4),np.uint8); s=skia.Surface(q,colorType=skia.kRGBA_8888_ColorType,alphaType=skia.kPremul_AlphaType); c=s.getCanvas(); c.scale(U,U); captions(c,f); s.flushAndSubmit(); q=q.astype(np.float32); return img*(1-q[:,:,3:]/255)+q[:,:,2::-1]
_ls={}
def listing(shot):
    if shot not in _ls: _ls[shot]={int(os.path.basename(x)[:4]):x for q in FRS[::-1] for x in glob.glob(os.path.join(q,shot,'[0-9][0-9][0-9][0-9].???'))}   # the first folder in PROMO_FRAMES wins
    return _ls[shot]
def load(shot,k):
    if shot[0]=='M' or shot[:2]=='R_':
        d=os.path.join(BUILD,'foot',shot); p=f'{d}/{k+1:04d}.jpg'
    else:
        L=listing(shot); k=int(round((k+LEAD.get(shot,0))*SUB))
        if k not in L and (not L or '--strict' in sys.argv): raise FileNotFoundError(f'missing {shot} {k}')   # an ordinary error, so that a worker hands it on instead of dying
        p=L[k] if k in L else L[min(L,key=lambda q:abs(q-k))]
    if p.endswith('.exr'):
        import OpenEXR; ch=OpenEXR.File(p).channels(); im=neutral(ch[next(iter(ch))].pixels[:,:,2::-1].astype(np.float32))
    else: im=cv2.imread(p)
    return im if im.shape[1]==PX else cv2.resize(im,(PX,PY),interpolation=cv2.INTER_CUBIC if shot[0]!='M' and shot[:2]!='R_' else cv2.INTER_LANCZOS4)
_fl={}
def real(clip,j):
    """frame j of a clip of real footage, j may lie between two frames: both are moved along the optical flow to the moment asked for, so slowed footage neither stutters nor shows double edges"""
    i=int(j); z=j-i; a=load(clip,i)
    if z<.02 or not os.path.exists(os.path.join(BUILD,'foot',clip,f'{i+2:04d}.jpg')): return a.astype(np.float32)
    b=load(clip,i+1)
    if (clip,i) not in _fl:
        g=[cv2.cvtColor(cv2.resize(q,(W//2,H//2),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY) for q in(a,b)]; D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); _fl.clear(); _fl[clip,i]=[cv2.GaussianBlur(D.calc(g[u],g[1-u],None),(0,0),2.5) for u in(0,1)]
    X_,Y_=np.meshgrid(np.arange(PX,dtype=np.float32),np.arange(PY,dtype=np.float32)); out=0.
    for im,f_,t,w in((a,_fl[clip,i][0],z,1-z),(b,_fl[clip,i][1],1-z,z)): f_=cv2.resize(f_,(PX,PY))*(PX/(W//2)); out=out+w*cv2.remap(im.astype(np.float32),X_-f_[...,0]*t,Y_-f_[...,1]*t,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    return out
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
    ph=grade(real('M6',k*159/179))
    if k>=36: ph=opening(ph,k)
    if k<46: return ph
    p=POSE[0]+(POSE[1]-POSE[0])*k/180; d,r,u=axes(p); U=(xx-W/2)/p[6]; V=(H/2-yy)/p[6]; dz=d[2]+r[2]*U+u[2]*V; g=dz<-1e-3; t=np.where(g,(.08-p[2])/np.where(g,dz,-1),0); mx=p[0]+t*(d[0]+r[0]*U+u[0]*V); my=p[1]+t*(d[1]+r[1]*U+u[1]*V)
    q=np.array([[-BW/2,BH/2],[BW/2,BH/2],[BW/2,-BH/2],[-BW/2,-BH/2]]); cu,sk=GM(); hh,ww=cu.shape; uvx=((mx/BW+.5)*ww).astype(np.float32); uvy=((.5-my/BH)*hh).astype(np.float32); uvx[~g]=-9; uvy[~g]=-9
    lod=np.clip(t/9.,0,1)[...,None]; ln=cv2.remap(cu,uvx,uvy,cv2.INTER_LINEAR)[...,None]/255.; si=cv2.remap(sk,uvx,uvy,cv2.INTER_LINEAR)[...,None]/255.
    rnd=np.sin(np.floor(mx*5.)*12.9898+np.floor(my*3.2)*78.233)*43758.5453; rnd=(rnd-np.floor(rnd)); rnd=.5+(rnd-.5)*np.clip(1.5-t/2.6,0,1); rnd[~g]=.5
    f1=H*1.06-H*1.16*eio((k-46)/70,1.7); f2=H*1.12-H*1.34*eio((k-92)/82,1.8)
    m1=np.clip((yy-f1)/46+.5,0,1); w_=np.clip((H*.40-yy)/(H*.09),0,1); w_=w_*w_*(3-2*w_); m1=(m1*(1-w_)+eio((k-66)/40,1.6)*w_)[...,None]   # the sky darkens as a whole, no edge runs across it
    near=np.exp(-np.clip((yy-f1),0,None)/110)[...,None]*m1
    dim=1-.62*m1*np.clip((k-46)/60,0,1); base=ph*dim*(1-m1*np.array([-.04,.05,.16],np.float32)*np.clip((k-46)/60,0,1))
    lines=ln*np.array([70,176,255],np.float32)*(.85+1.3*near)+si*np.array([235,225,215],np.float32)*(.28+.6*near); lines=lines*m1*(1-.45*lod); gl=cv2.resize(cv2.GaussianBlur(cv2.resize(lines,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),5),(PX,PY)); out=base*(1-.72*np.maximum(ln,si*.5)*m1)+lines+gl*.75
    if k>=72:
        pcb=bloom(load('B',min(LOCK-1,k-72)).astype(np.float32),.42); e=(yy-f2+(rnd-.5)*170); m2=np.clip(e/10+.5,0,1)[...,None]; edge=np.exp(-(e/13)**2)[...,None]*(g*np.clip(1.5-t/2.6,0,1))[...,None]; out=out*(1-m2)+pcb*m2+edge*np.array([40,70,255],np.float32)*.85
        d2=np.abs(yy-f2)[...,None]; out+=np.array([34,52,240],np.float32)*(np.exp(-(d2/2.4)**2)*1.1+np.exp(-d2/34)*.5)*min(1,(k-88)/6 if k>88 else 0)
    return out
_gm=[]
def GM():
    if not _gm: _gm.extend(cv2.GaussianBlur(gerber_mask(x),(0,0),.8) for x in('TopCopper.GTL','TopSilkscreen.GTO'))
    return _gm
yy,xx=np.mgrid[0:PY,0:PX].astype(np.float32)/U; VIG=(1-.16*np.clip(((xx/W-.5)**2*1.1+(yy/H-.5)**2*1.3)*2.2,0,1))[...,None]
def bloom(im,amt,th=170):
    s=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA).astype(np.float32); m=np.clip((s.max(2,keepdims=True)-th)/(255-th),0,1); red=np.clip((s[:,:,2:]-s[:,:,:1]*1.5)/110,0,1); s=s*m*red
    g=cv2.GaussianBlur(s,(0,0),7)*.8+cv2.GaussianBlur(s,(0,0),26)*.9; return im.astype(np.float32)+cv2.resize(g,(PX,PY))*amt
LIBM1,LIBM6=(1130.,496.),(1041.,462.); JOIN=2.35; MOVE=34   # the library in both aerials (px); how much larger it is in the first; frames the second takes to open out
def dive(im,s,c,t,m=9):
    """zoom by s(t) about the point c(t) of the picture, which is carried to the place it has on the screen, with the blur of a real shutter"""
    out=0.; im=im.astype(np.float32)
    for j in range(m):
        u=t+.5*(j/(m-1)-.5); z=s(u); (cx,cy),(sx,sy)=c(u); tx,ty=sx-z*cx,sy-z*cy; tx=min(0.,max(W*(1-z),tx)); ty=min(0.,max(H*(1-z),ty)); out=out+cv2.warpAffine(im,np.float32([[z,0,U*tx],[0,z,U*ty]]),(PX,PY),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    return (out/m).astype(np.float32)
mixp=lambda a,b,q:(a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q)
SPOT=(985.,505.)   # where the library stands on the screen when the two pictures change over
def s1(t): return 1-(1-max(0.,min(1.,(t+120)/123)))**1.7   # moving from the first frame on, coming to rest on the library just as the pictures change over
def z1(t): return float(np.exp(.24*s1(t)))
def c1(t): return LIBM1,mixp(LIBM1,SPOT,s1(t))
def z6(t): u=max(0.,min(1.,(t+5)/(MOVE+5))); return float(np.exp(np.log(JOIN*np.exp(.24))*(1-eio(u,1.75))))
def c6(t): u=max(0.,min(1.,(t+5)/(MOVE+5))); return LIBM6,mixp(SPOT,LIBM6,eio(u,1.75))
WARM=np.array([.86,.99,1.09],np.float32)
def push(f):   # the camera keeps creeping forward while the campus turns into the board, and hands over to the camera of shot B once that has got going
    return 1+.075*eio((f-150)/160,1.3)*(1-eio((f-322)/120,1.6))
def sunset(k): return grade(real('M1',min(100.99,k*101/146)))
def engrave(k):
    """the laser line climbs: stone totem above it, white engraving in clear glass below"""
    im=load('L',k).astype(np.float32); st=load('G',GEND+k).astype(np.float32); P,T_,L=crystal_cam(k); P,T_=np.array(P),np.array(T_); d=T_-P; D=np.linalg.norm(d); d/=D; r=np.cross(d,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,d); q=np.array([0,LIFT,laser_z(k)+.005])-P; y=H/2-L/36*W*(q@u)/(q@d)
    if k<LASER0: y=H+60+(y-H-60)*max(0,k/LASER0) if y<H else H+60
    if k>=LASER1: y=y-(y+80)*eio((k-LASER1+1)/14,1.6)
    x=W/2+L/36*W*(q@r)/(q@d); on=(np.clip((xx-x+104)/16,0,1)*np.clip((x+176-xx)/16,0,1))[...,None]; im[:,:,1]=np.where(on[...,0]>0,im[:,:,1],np.minimum(im[:,:,1],np.maximum(im[:,:,0],im[:,:,2])*1.04))   # green belongs to the column and to nothing beside it
    e_=[]
    for sx_ in(-5,5):
        for sy_ in(-5,5): v=np.array([sx_,sy_,max(0.,min(10.,laser_z(k)))])-P; e_.append(W/2+L/36*W*(v@r)/(v@d))
    xa,xb=min(e_),max(e_); ins=(np.clip((xx-xa)/5+.5,0,1)*np.clip((xb-xx)/5+.5,0,1))[...,None]   # the block, at the height of the laser
    sf=5+300*np.clip(np.maximum(xa-xx,xx-xb)/260,0,1); m=np.clip((yy-y)/sf+.5,0,1)[...,None]; m=m*m*(3-2*m); g=np.clip(im[:,:,1:2]-np.maximum(im[:,:,:1],im[:,:,2:])*1.15,0,255); g[:28*U]=g[28*U:28*U+1]; beams=on*g*np.array([.42,1.25,.35],np.float32); out=(st+beams)*(1-m)+im*m; dd=np.abs(yy-y)[...,None]; out+=ins*np.array([90,255,120],np.float32)*(np.exp(-(dd/1.5)**2)*.85+np.exp(-dd/22)*.20)*(1 if k<LASER1 else 1-(k-LASER1)/14.); return out
LUM=np.array([.114,.587,.299],np.float32)
def grade(im,sat=.80):
    """one calm look for clips from different years: less saturation, soft shoulder, slightly cool shadows and warm lights"""
    y=(im@LUM)[...,None]; x=np.clip((y+(im-y)*sat)/255,0,1); x=x*x*(3-2*x)*.45+x*.55; x=x/(1+.12*x)*1.09; t=x.mean(2,keepdims=True); return np.clip(x+(1-t)**2*np.array([.020,.006,-.006],np.float32)+t**2*np.array([-.020,.002,.016],np.float32),0,1)*255*(1. if not HDR else 1+.30*np.clip((t-.70)/.30,0,1)**1.6)   # HDR: sky, sun and lit fronts are allowed above paper white, about twice as bright at most

def redline(im,x,g=1.,tilt=0.):
    d=np.abs(xx-x-tilt*(yy-H/2))[...,None]; im+=np.array([60,70,255],np.float32)*(np.exp(-(d/1.7)**2)*1.25*g)+np.array([22,30,235],np.float32)*(np.exp(-d/9)*.55*g+np.exp(-d/60)*.20*g); return im
def reveal(im,clip,i,n):
    """frame i of n: the red line opens the real place, filmed from the same camera position, and closes it again"""
    j=min(1.,i/(n-1)); j=(1-j if clip=='R_totem' else j)*(CLIPLEN[clip]-1); ph=grade(real(clip,j))
    if clip=='R_totem': y_=(ph@LUM)[...,None]/255; ph=ph*(1-.20*np.clip((y_-.45)/.5,0,1))   # sunlit stone, brought down to the studio's
    L,R=wipe(i,n,clip,j); L*=W; R*=W; m=(np.clip(xx-L+.5,0,1)*np.clip(R-xx+.5,0,1))[...,None]; im=im*(1-m)+ph*m
    for e in (L,R):
        if 0<e<W: im=redline(im,e,1. if i<sum(PACE.get(clip,(IN,HOLD))[:2]) else 1.25)
    return im
# ---- the campus as a model (campus.py), between the real clips and the board. A light runs out from where the change begins; what it has passed has changed
import campus as CP
def model(shot,f):
    """-> picture in code values (or linear with alpha), where every point of it lies in the campus (m), and where there is nothing"""
    i=int(round(f*2)); q=next((os.path.join(d,shot,'%04d'%i) for d in FRS if os.path.exists(os.path.join(d,shot,'%04dp.exr'%i))),None)
    if q is None:
        if '--strict' in sys.argv: raise FileNotFoundError(f'missing {shot} {i}')
        return None
    import OpenEXR
    def part(p,n):
        for t in OpenEXR.File(p).parts:
            if t.name().endswith(n): c=t.channels; return (next(iter(c.values())).pixels if len(c)==1 else np.stack([next(v for k,v in c.items() if k.endswith(a)).pixels for a in('.X','.Y','.Z')],-1)).astype(np.float32)
    P=part(q+'p.exr','Position'); no=(np.abs(P).sum(2)<1e-6).astype(np.float32); big=lambda a,m=cv2.INTER_LINEAR:a if a.shape[1]==PX else cv2.resize(a,(PX,PY),interpolation=m); im=part(q+'.exr','Combined') if os.path.exists(q+'.exr') else cv2.imread(q+'.png',cv2.IMREAD_UNCHANGED).astype(np.float32)
    if im.shape[2]==3 and im.max()>256: im=im/257.
    return big(im,cv2.INTER_CUBIC),big(P),big(no)>.5
WARM=np.array([110,200,255],np.float32)
def glow(o,g,near=.6):   # a line of light, screened on; it never darkens what is brighter than paper
    s=cv2.resize(g.astype(np.float32),(W//2,H//2),interpolation=cv2.INTER_AREA); k=np.clip(cv2.resize(cv2.GaussianBlur(s,(0,0),2)+near*cv2.GaussianBlur(s,(0,0),13),(PX,PY))[...,None]*WARM/255,0,1); return o+np.maximum(255-o,0)*k+(60*k if HDR else 0)
def sweep(a_,b_,F,w,soft,wd,fade): m=cv2.GaussianBlur(np.clip(.5+(F-w)/soft,0,1).astype(np.float32),(0,0),1.3*U)[...,None]; return glow(a_*(1-m)+b_*m,np.exp(-((F-w)/wd)**2)*fade)
def opening(ph,k):   # the real campus turns into the model from the south gate on, while evening falls and the lamps come on
    m=model('U',min(172.,k)); 
    if m is None: return ph
    im,P,no=m; w=np.hypot(P[...,0]-1.,(P[...,1]+60.)*.8)+np.maximum(P[...,2],0); w=np.where(no|(w>1900),np.hypot((xx/W-.5)*1500,(yy/H-.42)*1500)*1.25+1330,w); F=-30+1700*max(0.,(k-36)/42)**1.75; f=max(F,0); return sweep(ph,im,F,w,14+.05*f,7+.02*f,max(0.,min(1.,(2900-F)/700)))
def grown(im,clip,i,k):   # the board turns into the model beside the red line, so that the real clip meets the same building
    if clip=='R_gate' and i<=54:
        m=model('V',i)
        if m is None: return im
        c,P,no=m; w=np.hypot((P[...,0]-1.)*.62,(P[...,1]-44.)*.55)+1.35*np.maximum(P[...,2],0); w=np.where(no|(w>90),np.maximum(26+np.hypot(xx/W-.49,(yy/H-.30)*.7)*70,20),w)
        c=grade(np.clip(np.maximum(c,0)/255,0,1)**.92*np.array([1.03,1.02,1.],np.float32)*255); F=-3+88*max(0.,(i+2)/24)**1.6; f=max(F,0); return sweep(im,c,F,w,1.2+.03*f,.8+.02*f,max(0.,min(1.,(80-F)/25)))
    if clip=='R_lib' and 19<=i<88:
        m=model('W',k)
        if m is None: return im
        c,P,no=m; v,u=P[...,0]-23,397-P[...,1]; w=np.hypot(u*.92,v+13.)+2.3*np.maximum(P[...,2],0); z=1.055; T=np.float32([[z,0,916*(1-z)*U],[0,z,820*(1-z)*U]]); q=lambda a:cv2.warpAffine(a.astype(np.float32),T,(PX,PY),flags=cv2.INTER_CUBIC if a.ndim==3 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); c,w,no=q(c),q(w),q(no)>.5
        x=np.clip(np.maximum(c,0)/255,0,1); c=grade(np.where(no[...,None],x*np.array([1.05,.985,.90],np.float32),x**1.10*np.array([.90,.97,1.03],np.float32))*255); t=max(0.,min(1.2,(i-19)/46)); F=-6+175*t**1.7; f=max(F,0); sk=48+.105*np.hypot(xx-960,(yy-430)*1.15); w=np.where(no,sk,np.where(w>96,np.minimum(w,np.maximum(sk,60)),w)); hi=yy<440
        return sweep(im,c,F,w,1.4+.02*f+np.where(hi,5.,0.),(1.+.013*f)*np.where(hi,.5,1.),max(0.,min(1.,(150-F)/50)))
    return im
def rise(b,k):   # out of the board, up as a lit model, back into the board
    gold=np.clip((b[:,:,2]-b[:,:,0]-28)/60,0,1)*np.clip(b[:,:,2]/150,0,1); lift,F=CP.sand(k); E=CP.E; dim=1-.70*E((k-1088)/30)*(1-E((k-1162)/30)); m=model('X',k) if 1084.5<=k<=1188 else None; q=np.exp(-max(0,k-1187)/7) if k>=1184 else 0.
    if m is not None:
        S,P,no=m; a=np.clip(S[...,3],0,1); f=max(F,0); s=neutral(np.maximum(S[:,:,2::-1],0)*1.45/np.maximum(a,.02)[...,None]); w=np.hypot(P[...,0]-CP.START[0],P[...,1]-CP.START[1])+1.2*np.maximum(P[...,2],0); hid=(P[...,2]*CP.FIT[0]+lift<-.004)&~no; edge=(a>.5)&~hid; a=(a*np.clip(.5+(F-w)/(5+.012*f),0,1)*~hid).astype(np.float32); up=min(1.,lift/.3)
        l=cv2.resize(a,(W//2,H//2),interpolation=cv2.INTER_AREA); sh=cv2.resize(cv2.GaussianBlur(np.roll(l,(11,9),(0,1)),(0,0),11),(PX,PY))[...,None]*up*.62; ha=cv2.resize(cv2.GaussianBlur(l,(0,0),28),(PX,PY))[...,None]*up*(1-dim); a=a[...,None]
        b=b*dim*np.array([1+.12*(1-dim),1.,1-.08*(1-dim)],np.float32)*(1-sh*(1-a))+ha*np.array([40,58,84],np.float32)*(1-a); o=glow(b*(1-a)+s*a,np.exp(-((F-w)/(5+.018*f))**2)*edge*max(0.,min(1.,(1150-F)/250))); b=bloom(o,.55*(1-dim)/.7+.2)
    else: b=b*dim
    if q>.01: g=cv2.resize(gold,(W//2,H//2),interpolation=cv2.INTER_AREA); b=b+cv2.resize(cv2.GaussianBlur(g,(0,0),1.5)+.8*cv2.GaussianBlur(g,(0,0),11),(PX,PY))[...,None]*np.array([60,130,200],np.float32)*q   # it touches down: the gold lines flash once
    return b
def take(k):
    b=load('B',k).astype(np.float32)
    if CP.RUN[0]<=k<=1240: return rise(b,k)
    im=bloom(b,.42)
    for nm,clip,b,n,_ in STOPS:
        if 0<=k-b<n: im=reveal(grown(im,clip,k-b,k),clip,k-b,n)
    return im
def frame(f):
    for shot,a,b in SEG:
        if a<=f<b: break
    k=f-a
    if shot=='G' and REAL0<=k<REAL0+REALN: im=reveal(load('G',k).astype(np.float32),'R_totem',k-REAL0,REALN)
    elif shot=='M6': im=morph(k)
    elif shot=='M1': im=sunset(k)
    elif shot=='B': im=take(k+LOCK)
    elif shot=='L' and k<LASER1+14: im=engrave(k)
    else:
        im=load(shot,min(k,LAST(shot))).astype(np.float32)
        if shot=='J' and k>LAST(shot): z=1+.03*((k-LAST(shot))/180)**1.6; im=cv2.warpAffine(im,np.float32([[z,0,PX*(1-z)/2],[0,z,PY*(1-z)/2]]),(PX,PY),flags=cv2.INTER_CUBIC)   # behind the thanks the picture only creeps on
    # overlaps: the outgoing shot keeps running underneath
    if shot=='M1': im=dive(im,z1,c1,k-120)
    if shot=='M6' and k<MOVE:
        im=dive(im*(1+(WARM-1)*(1-eio(k/MOVE,1.3))),z6,c6,k); q=eio((k+1)/11,1.4)   # the evening light lingers for a moment
        if q<1: im=dive(sunset(120+k),z1,c1,k)*(1-q)+im*q
    if 150<f<442: z=push(f); im=cv2.warpAffine(im.astype(np.float32),np.float32([[z,0,PX*.5*(1-z)],[0,z,PY*.40*(1-z)]]),(PX,PY),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    for s_,p_,n_,e_ in (('E','B',12,1.6),('G','E',12,1.6),('J','K',11,1.5)):
        if shot==s_ and k<n_: q=eio((k+1)/(n_+1),e_); im=load(p_,min(LAST(p_),{'B':RENDER['B'],'E':239,'K':KJ}[p_]+k)).astype(np.float32)*(1-q)+im*q
    if shot=='L' and k>=WAVE[0]:   # the room behind the engraving changes: light spreads softly from the column, and what it leaves is the board
        new=load('P',k-(AT['P']-AT['L'])).astype(np.float32); r_=-.62+2.75*eio((k-WAVE[0]+1)/(WAVE[1]-WAVE[0]+1),1.25); q=np.hypot(xx-W*.47,(yy-H*.62)*.92)/(W/2); m=np.clip((r_-q)/.62+.5,0,1)[...,None]; m=m*m*(3-2*m); im=im*(1-m)+new*m
    if shot=='S' and k<20:   # colour runs into the drawing from the middle of the library outwards
        old=load('P',min(LAST('P'),330+k)).astype(np.float32); r_=-.5+2.3*eio((k+1)/21,1.2); q=np.hypot(xx-W/2,(yy-H*.52)*1.25)/(W/2); m=np.clip((r_-q)/.5+.5,0,1)[...,None]; m=m*m*(3-2*m); im=old*(1-m)+im*m
    if shot=='K' and k<36:   # gold spreads over the print from the middle of the crest
        old=load('S',min(LAST('S'),S_LEN+k)).astype(np.float32); R=-.35+2.2*eio((k+1)/37,1.15); q=np.hypot(xx-W/2,(yy-H/2)*1.1)/(W/2); m=np.clip((R-q)/.60+.5,0,1)[...,None]; m=m*m*(3-2*m); im=old*(1-m)+im*m; im+=np.array([70,170,255],np.float32)*(np.exp(-((q-R)/.13)**2)*.24*min(1,(36-k)/10))[...,None]
    im=im*VIG
    if f>=TITLE or any(a<=f<b for _,a,b,*_r in NAMES+ASK): im=overlay(np.clip(im,0,TOP),f)
    if f<14: im*=(f/14)**1.3
    if f>=N-16: im*=max(0,(N-1-f)/15)**1.2
    rng=np.random.default_rng(int(round(f*SUB))); g=cv2.resize(rng.normal(0,1,(H//2,W//2)).astype(np.float32),(PX,PY))*1.4; im=im+g[...,None]
    return np.clip(im,0,255).astype(np.uint8) if not HDR else pq(im)
M2020=np.float32([[.6274,.3293,.0433],[.0691,.9195,.0114],[.0164,.0880,.8956]])
def pq(im):
    """code values (BGR, sRGB curve carried on above 255) -> BT.2020 PQ, 16 bit RGB, paper white at 203 nits"""
    l=dec(np.clip(im[:,:,::-1],0,TOP)/255).astype(np.float32)@M2020.T; y=np.clip(l*WHITE_NITS/10000,0,1)**.1593017578125; return (((.8359375+18.8515625*y)/(1+18.6875*y))**78.84375*65535+.5).astype(np.uint16)
def still(f): cv2.setNumThreads(1); cv2.imwrite(os.path.join(BUILD,f'still_{f:04d}.png'),frame(f)); print('still',f,flush=True)
def light(i):
    """brightest subpixel and frame average of the brightest subpixels, in nits: what the HDR10 header wants to know"""
    cv2.setNumThreads(1); x=frame(i/SUB if i%SUB else i//SUB)[::4,::4].astype(np.float32)/65535; y=np.maximum(x,0)**(1/78.84375); n=10000*(np.maximum(y-.8359375,0)/(18.8515625-18.6875*y))**(1/.1593017578125); m=n.max(2); return float(m.max()),float(m.mean())
def job(i): cv2.setNumThreads(1); return frame(i/SUB if i%SUB else i//SUB).tobytes()   # i counts pictures: 30 or 60 a second
if __name__=='__main__':
    if '--still' in sys.argv:
        a=sys.argv[sys.argv.index('--still')+1]; fs=list(range(15,N,30)) if a=='1fps' else [int(x) for x in a.split(',')]
        if a=='1fps' or len(fs)>8: GM()
        with Pool(min(6,max(1,os.cpu_count()-2))) as pool: pool.map(still,fs,chunksize=1)
        sys.exit()
    if '--light' in sys.argv:   # python comp.py --uhd --hdr --light 60 : sample every 60th picture
        GM(); st=int(sys.argv[sys.argv.index('--light')+1])
        with Pool(int(os.environ.get('COMP_WORKERS',6))) as pool: r=pool.map(light,range(0,int(sys.argv[sys.argv.index('--until')+1]) if '--until' in sys.argv else N*SUB,st),chunksize=1)
        a=np.array(r); k=int(a[:,1].argmax()); print('MAXCLL=%d,%d'%(min(PEAK_NITS,a[:,0].max()*1.02),a[k,1]*1.05),'brightest picture',int(a[:,0].argmax())*st,'highest average',k*st); sys.exit()
    MUTE='--mute' in sys.argv   # picture only: pieces made on several machines (--range) are joined without encoding again, the sound is added to the whole
    out,wav=sys.argv[1:3]; RG=[int(x) for x in sys.argv[sys.argv.index('--range')+1].split(',')] if '--range' in sys.argv else [0,N*SUB,1]; ids=list(range(*RG))
    size=sys.argv[sys.argv.index('--size')+1] if '--size' in sys.argv else f'{PX}:{PY}'; fps=30*SUB; r_=f'{fps/RG[2]:g}'
    if HDR: vf=f'scale={size}:out_color_matrix=bt2020nc:out_range=tv,format=yuv420p10le'; col=['bt2020nc','bt2020','smpte2084']
    else: vf=f'scale={size}:out_color_matrix=bt709:out_range=tv,format='+('yuv420p10le' if UHD else 'yuv420p'); col=['bt709']*3
    if UHD:   # HEVC for streaming: 10 bit, closed two-second groups, capped rate, index at the front, hvc1 so that Apple devices play it
        x=f'keyint={2*fps}:min-keyint={fps}:open-gop=0:repeat-headers=1:aud=1:colorprim={col[1]}:transfer={col[2]}:colormatrix={col[0]}:range=limited'+(f':hdr10=1:hdr10-opt=1:master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L({int(PEAK_NITS*10000)},50):max-cll={os.environ.get('MAXCLL','1000,300')}' if HDR else '')+os.environ.get('X265X','')   # X265X: e.g. :pools=8:frame-threads=2 where memory is short
        v=['-c:v','libx265','-preset',os.environ.get('X265','medium'),'-crf','14','-maxrate','60M','-bufsize','90M','-profile:v','main10','-tag:v','hvc1','-x265-params',x]
    else: v=['-c:v','libx264','-preset','slow','-crf','17','-maxrate','22M','-bufsize','44M','-profile:v','high']
    p=subprocess.Popen([os.environ.get('FFMPEG','ffmpeg'),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb48le' if HDR else 'bgr24','-s',f'{PX}x{PY}','-r',r_,'-i','-',*([] if MUTE else ['-ss',f'{RG[0]/fps:.4f}','-i',wav]),'-vf',vf,*v,'-colorspace',col[0],'-color_primaries',col[1],'-color_trc',col[2],*([] if MUTE else ['-c:a','aac','-b:a','320k','-ar','48000','-shortest']),'-movflags','+faststart',out],stdin=subprocess.PIPE)
    if CREDITS and RG[1]>THANKS*SUB: F('N',76)   # say so at once if the font is not there
    GM()
    with Pool(int(os.environ.get('COMP_WORKERS',max(2,os.cpu_count()-2)))) as pool:
        q=deque(); it=iter(ids); i=0; room=4*pool._processes   # never more finished pictures waiting than the encoder can take: a 4K one is 50 MB
        while True:
            while len(q)<room and (k:=next(it,None)) is not None: q.append(pool.apply_async(job,(k,)))
            if not q: break
            p.stdin.write(q.popleft().get()); i+=1
            if i%240==1: print(i-1,flush=True)
    p.stdin.close(); print('exit',p.wait())
