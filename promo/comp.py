# compositing: captions, 2D->3D scan wipe, light grading, encode
# uv run --with numpy --with opencv-python-headless --with skia-python python comp.py OUT.mp4 AUDIO.wav [--still f,f,...] [--frames DIR]
import os,sys,subprocess,glob,numpy as np,cv2,skia
from multiprocessing import Pool
HERE=os.path.dirname(os.path.abspath(__file__)); BUILD=os.environ.get('PROMO_BUILD',os.path.join(HERE,'build')); FR=os.path.join(BUILD,'frames')
W,H,N=1920,1080,2040
SEG=[('A',0,120),('B',120,300),('C',300,420),('D1',420,480),('D2',480,540),('D3',540,600),('E',600,840),('F',840,885),('G1',885,960),('G2',960,1020),('G3',1020,1080),('G4',1080,1140),('L',1140,1260),('P1',1260,1320),('P2',1320,1380),('P3',1380,1440),('S1',1440,1500),('S2',1500,1560),('K',1560,1680),('H',1680,1800),('J',1800,2040)]
INK=(14,23,33); WHT=(255,255,255); GOLD=(236,182,92); RED=(240,52,34); PANEL=(15,25,36); PW=730
def font(w):
    c={'H':['~/Library/Fonts/SourceHanSansCN-Heavy.otf','/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'],'M':['~/Library/Fonts/SourceHanSansCN-Medium.otf','/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc']}[w]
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
def captions(c,f,dark=None):
    if f<120: text(c,'认得出这是哪里吗？',X,956,96,'H',WHT,f,10,114,shadow=1)
    elif f<300: text(c,'从南门出发，沿走线一路向北',X,962,64,'H',WHT,f,132,226,shadow=1)
    elif f<420:
        text(c,'南邮仙林，',X,470,100,'H',INK,f,322,421); text(c,'画成一块电路板',X,600,100,'H',INK,f,322,421,4)
        text(c,'道路是走线，楼宇是焊盘',X,704,46,'M',INK,f,350,421); text(c,'61 × 89 mm',X,774,46,'M',INK,f,350,421,5)
    elif f<600:
        i=(f-420)//60; a=420+60*i; big,sub=[('宿舍楼','画成贴片电阻'),('食堂','画成 SOT-23-5'),('图书馆','画成 QFN 芯片')][i]
        p=skia.Paint(Color=skia.Color(*PANEL)); c.drawRect(skia.Rect.MakeWH(PW*eo((f-420)/12,3.2),H),p)
        text(c,big,X,560,150,'H',WHT,f,a,a+61,3); text(c,sub,X+4,664,58,'M',GOLD,f,a,a+61,7)
    elif f<840 or (f<885 and dark is False):
        i=min(3,(f-600)//60); a=600+60*i; text(c,'背面，四处校园地标',X,430,50,'M',INK,f,606,900)
        text(c,['图书馆','南大门','三好亭','图腾柱'][i],X,600,150,'H',INK,f,a,a+61 if i<3 else 900,8)
    elif f<960:
        text(c,'图腾柱',X,600,150,'H',WHT,f,700,961); text(c,'还有完整 3D 模型',X,430,50,'M',WHT,f,700,961); text(c,'按约 10 m 总高复原',X+4,700,50,'M',GOLD,f,892,961)
    elif f<1140:
        i=(f-960)//60; a=960+60*i; big,sub=[('四组题刻','逐字阳刻'),('16 块浮雕','从东甘霖村到仙林校门'),('一只信鸽','每个部件都能单独编辑')][i]
        text(c,big,X,560,128,'H',WHT,f,a,a+61,2); text(c,sub,X+4,656,50,'M',GOLD,f,a,a+61,6)
    elif f<1260:
        text(c,'水晶内雕',X,520,136,'H',WHT,f,1146,1261); text(c,'10 cm 方块，1:125 缩小',X+4,620,52,'M',WHT,f,1152,1261); text(c,'附 STL、点云与 G-code',X+4,696,52,'M',GOLD,f,1206,1261)
    elif f<1440:
        i=(f-1260)//60; a=1260+60*i; big,sub=[('细边','提起细框就能换面'),('悬浮','板底悬空约 27 mm'),('双轨','调整间距，横竖通用')][i]
        text(c,'3D 打印展示架，免螺丝',X,400,50,'M',WHT,f,1266,1441); text(c,big,X,570,150,'H',WHT,f,a,a+61,3); text(c,sub,X+4,672,56,'M',WHT,f,a,a+61,8)
    elif f<1560:
        text(c,'还有',X,240,104,'H',INK,f,1446,1561); text(c,'一套贴纸',X,366,104,'H',INK,f,1446,1561,4); text(c,'一张 B5，25 枚',X+3,456,50,'M',INK,f,1462,1561)
    elif f<1680: text(c,'校园纪念章',X,560,128,'H',WHT,f,1566,1681); text(c,'镜面底，磨砂浮雕',X+4,656,52,'M',WHT,f,1572,1681)
    elif f<1800:
        text(c,'文件都能下载',X,350,100,'H',WHT,f,1684,1801)
        for j,s in enumerate(['嘉立创EDA 工程 4 份','Gerber 制板包 4 份','图腾柱 STL、内雕点云','展示架 3MF、STL','贴纸 PDF，纪念章 SVG']): text(c,s,X+3,464+j*76,50,'M',WHT,f,1700+7*j,1801)
        text(c,'个人非商用免费',X+3,866,50,'M',GOLD,f,1738,1801)
    else:   # 4 s of the full line-up, then a scrim from the left makes room for the title
        z=9999; o=1912; k=eio((f-o)/18)
        if k>0:
            sh=skia.GradientShader.MakeLinear([skia.Point(0,0),skia.Point(W,0)],[skia.Color(12,20,29,int(246*k)),skia.Color(12,20,29,int(232*k)),skia.Color(12,20,29,int(60*k))],[0.,.42,.86]); c.drawRect(skia.Rect.MakeWH(W,H),skia.Paint(Shader=sh))
        text(c,'南邮仙林校园文创',X,350,104,'H',WHT,f,o+10,z); text(c,'模型、水晶、PCB、展示架、贴纸、纪念章',X+3,440,44,'M',WHT,f,o+16,z)
        text(c,'GitHub 搜索',X+3,630,50,'M',GOLD,f,o+28,z); text(c,'njupt-campus-PCB',X,732,92,'H',WHT,f,o+28,z,4)
        wd=F('H',92).measureText('njupt-campus-PCB'); e=eio((f-o-44)/26)
        if e>0:
            c.drawRect(skia.Rect.MakeXYWH(X+3,768,wd*e,8),skia.Paint(AntiAlias=True,Color=skia.Color(*RED)))
            if e<1: c.drawCircle(X+3+wd*e,772,12,skia.Paint(AntiAlias=True,Color=skia.Color(255,150,130),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,4)))
        text(c,'画面为三维渲染',X+3,962,36,'M',(190,202,214),f,o+54,z)
def overlay(img,f,dark=None):
    rgba=np.dstack([img[:,:,::-1],np.full(img.shape[:2],255,np.uint8)]).copy(); s=skia.Surface(rgba); captions(s.getCanvas(),f,dark); s.flushAndSubmit(); return rgba[:,:,2::-1].copy()
def load(shot,k):
    d=os.path.join(FR,shot); p=f'{d}/{k:04d}.png'
    if not os.path.exists(p):
        c=sorted(glob.glob(d+'/*.png'))
        if not c or '--strict' in sys.argv: raise SystemExit('missing '+p)
        p=min(c,key=lambda q:abs(int(os.path.basename(q)[:4])-k))
    im=cv2.imread(p); return im if im.shape[1]==W else cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); VIG=(1-.16*np.clip(((xx/W-.5)**2*1.1+(yy/H-.5)**2*1.3)*2.2,0,1))[...,None]
SH=np.clip((yy/H-.62)/.38,0,1)[...,None]**1.3
def bloom(im,amt,th=170):
    s=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA).astype(np.float32); m=np.clip((s.max(2,keepdims=True)-th)/(255-th),0,1); red=np.clip((s[:,:,2:]-s[:,:,:1]*1.5)/110,0,1); s=s*m*red
    g=cv2.GaussianBlur(s,(0,0),7)*.8+cv2.GaussianBlur(s,(0,0),26)*.9; return im.astype(np.float32)+cv2.resize(g,(W,H))*amt
def frame(f):
    for shot,a,b in SEG:
        if a<=f<b: break
    k=f-a
    if shot=='F':
        top=overlay(load('E',239),f,False).astype(np.float32); bot=overlay(load('F',0),f,True).astype(np.float32)
        y=H*1.02-H*1.06*eio((k-5)/34,1.8); m=np.clip(yy-y+.5,0,1)[...,None]; im=top*(1-m)+bot*m
        if 4<k<41:
            d=np.abs(yy-y)[...,None]; im+=np.array([34,52,240],np.float32)*(np.exp(-(d/2.2)**2)*1.1+np.exp(-d/26)*.45)
    else:
        im=load(shot,min(k,129) if shot=='J' else k)
        if shot in 'AB': im=bloom(im,.55)
        elif shot=='C' and k<26: im=bloom(im,.55*(1-k/26))
        else: im=im.astype(np.float32)
        if f<300: im=im*(1-SH*.55*min(1,f/12+.4))
        im=overlay(np.clip(im*VIG,0,255).astype(np.uint8),f).astype(np.float32)
    if f>=N-16: im*=max(0,(N-1-f)/15)**1.2
    rng=np.random.default_rng(f); g=cv2.resize(rng.normal(0,1,(H//2,W//2)).astype(np.float32),(W,H))*1.5
    return np.clip(im+g[...,None],0,255).astype(np.uint8)
def job(f): cv2.setNumThreads(1); return frame(f).tobytes()
if __name__=='__main__':
    if '--still' in sys.argv:
        for f in sys.argv[sys.argv.index('--still')+1].split(','): cv2.imwrite(os.path.join(BUILD,f'still_{int(f):04d}.png'),frame(int(f)))
        sys.exit()
    out,wav=sys.argv[1:3]
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-i',wav,'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','16','-maxrate','24M','-bufsize','48M','-profile:v','high','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-ar','48000','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    with Pool(max(2,os.cpu_count()-2)) as pool:
        for i,b in enumerate(pool.imap(job,range(N),chunksize=4)):
            p.stdin.write(b)
            if i%240==0: print(i,flush=True)
    p.stdin.close(); print('exit',p.wait())
