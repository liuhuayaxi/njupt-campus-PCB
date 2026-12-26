"""Single-colour relief artwork for the gold commemorative medal.

    python design.py                 public version  -> front.svg back.svg (black = raised, frosted; white = mirror field)
    python design.py --maps DIR      turn front.svg / back.svg into height and finish maps for rendering (no fonts needed)
    python design.py --class DIR     class edition of the front (class numbers, 2026 meeting) -> DIR

needs: numpy opencv-python-headless skia-python potracer, and a CJK serif font (Noto Serif CJK SC / Source Han Serif)
"""
import os,sys,math,cv2,numpy as np,skia
HERE=os.path.dirname(os.path.abspath(__file__)); R=1000.   # medal radius in drawing units, y down, centre 0,0
def typeface():
    for p,i in ((os.environ.get('COIN_FONT',''),0),('~/Library/Fonts/SourceHanSerifCN-Bold.otf',0),('~/Library/Fonts/NotoSerifCJKsc-Bold.otf',0),('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',2)):
        p=os.path.expanduser(p)
        if os.path.exists(p): return skia.Typeface.MakeFromFile(p,i)
    return skia.Typeface('Songti SC',skia.FontStyle.Bold())
TF=None
def trace(png,height,optical=False):
    """trace the dark parts of an emblem PNG into a path, scaled to `height`; centred on its bounding box, or on the centroid of its silhouette"""
    import potrace
    g=cv2.imread(os.path.join(HERE,'src',png)); m=cv2.GaussianBlur(cv2.resize(g.min(2) if g.ndim==3 else g,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC),(0,0),1.6)<128
    ys,xs=np.where(m); k=height/(ys.max()-ys.min()+1); ox,oy=(xs.min()+xs.max()+1)/2,(ys.min()+ys.max()+1)/2; P=skia.Path(); f=lambda p:((p.x-ox)*k,(p.y-oy)*k)
    if optical:   # a shield is wider at the top: line up its centre of mass with the medal centre
        c=max(cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); M=cv2.moments(c); ox,oy=M['m10']/M['m00'],M['m01']/M['m00']
    for c in potrace.Bitmap(~m).trace(turdsize=20,alphamax=1.05,opttolerance=.4):
        P.moveTo(*f(c.start_point))
        for s in c.segments:
            if s.is_corner: P.lineTo(*f(s.c)); P.lineTo(*f(s.end_point))
            else: P.cubicTo(*f(s.c1),*f(s.c2),*f(s.end_point))
        P.close()
    P.setFillType(skia.PathFillType.kEvenOdd); return P
def arc_text(P,s,r,size,step,bottom=False,at=0.):
    """centre glyphs on radius r, `step` degrees apart (a list gives individual advances)"""
    global TF; TF=TF or typeface(); ft=skia.Font(TF,size); adv=[step]*(len(s)-1) if not isinstance(step,list) else step; pos=np.r_[0,np.cumsum(adv)]; pos=pos-pos[-1]/2
    for ch,a in zip(s,pos):
        g=ft.getPath(ft.unicharToGlyph(ord(ch))); 
        if g is None or g.isEmpty(): continue
        mid=g.computeTightBounds().centerX()
        if bottom: m=skia.Matrix(); m.setTranslate(-mid,size*.375+r); m.postRotate(-a+at)
        else: m=skia.Matrix(); m.setTranslate(-mid,size*.375-r); m.postRotate(a+at)
        g.transform(m); P.addPath(g)
def ring(P,r,w):
    q=skia.Path(); q.addCircle(0,0,r+w/2); q.addCircle(0,0,r-w/2,skia.PathDirection.kCCW); P.addPath(q)
def star(P,x,y,a,b=.17):
    q=skia.Path(); q.moveTo(x,y-a)
    for i in range(1,9):
        t=math.radians(45*i-90); r=a if i%2==0 else a*b*1.35; q.lineTo(x+r*math.cos(t),y+r*math.sin(t))
    q.close(); P.addPath(q)
def frame(inner):
    P=skia.Path(); ring(P,952,8); ring(P,890,7); ring(P,inner,9)
    P.setFillType(skia.PathFillType.kEvenOdd)
    for i in range(150): t=i*math.tau/150; P.addCircle(921*math.cos(t),921*math.sin(t),8.6)
    for sx in(-1,1):
        star(P,sx*803,0,52)
        for r in(745,812,868):
            for d in(5.4,8.6,11.8) if r!=812 else (9.4,14.2,19.):
                for sy in(-1,1): t=math.radians(d*sy); P.addCircle(sx*r*math.cos(t),r*math.sin(t),5.2)
    return P
def front(edition='public'):
    P=frame(612); P.addPath(trace('college-emblem.png',1130)); s='厚德弘毅，求是笃行'; arc_text(P,s,752,128,[16.5,16.5,16.5,12.5,12.5,16.5,16.5,16.5])
    if edition=='class':
        import json; low,rim=json.load(open(os.path.join(HERE,'class.json'),encoding='utf-8'))   # the two lines of a private edition, kept out of the repository
        arc_text(P,low,690,62,5.0,True); arc_text(P,rim,812,82,8.6 if len(rim)<5 else [5.4,5.4,5.4,7.6]+[8.6]*(len(rim)-5),True)
    else: arc_text(P,'仙林校区·纪念',752,112,[14.5,14.5,14.5,10.,10.,14.5],True)
    return P
def back():
    P=frame(664); P.addPath(trace('university-crest.png',930,True)); arc_text(P,'信达天下',776,128,21.); arc_text(P,'自强不息',776,128,21.,True); return P
def dstr(P):
    out=[]; V=skia.Path.Verb; F=lambda *q:' '.join(f'{v:.1f}'.rstrip('0').rstrip('.') for p in q for v in (p.x(),p.y()))
    for verb,p in P:
        if verb==V.kMove_Verb: out.append('M'+F(p[0]))
        elif verb==V.kLine_Verb: out.append('L'+F(p[1]))
        elif verb==V.kQuad_Verb: out.append('Q'+F(p[1],p[2]))
        elif verb==V.kCubic_Verb: out.append('C'+F(p[1],p[2],p[3]))
        elif verb==V.kConic_Verb:
            w=.7071067812; k=4/3*w/(1+w); a,b,c=p[0],p[1],p[2]; m=lambda s,e:skia.Point(s.x()+(e.x()-s.x())*k,s.y()+(e.y()-s.y())*k); out.append('C'+F(m(a,b),m(c,b),c))   # quarter-circle arcs
        elif verb==V.kClose_Verb: out.append('Z')
    return ''.join(out)
def svg(P,f,title):
    open(f,'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1010 -1010 2020 2020"><title>{title}</title><circle r="{R:.0f}" fill="#fff" stroke="#000" stroke-width="4"/><path fill="#000" fill-rule="evenodd" d="{dstr(P)}"/></svg>\n')
def raster_svg(name,n):
    a=np.zeros((n,n,4),np.uint8); s=skia.Surface(a); c=s.getCanvas(); c.clear(skia.ColorWHITE); c.scale(n/2000,n/2000); c.translate(1000,1000)
    b=open(f'{HERE}/{name}.svg','rb').read().replace(b'viewBox="-1010 -1010 2020 2020"',b'').replace(b'stroke="#000" stroke-width="4"',b''); st=skia.MemoryStream(b,True); d=skia.SVGDOM.MakeFromStream(st); d.render(c); s.flushAndSubmit(); return 255-a[:,:,0]
def raster(P,n):
    a=np.zeros((n,n,4),np.uint8); s=skia.Surface(a); c=s.getCanvas(); c.clear(skia.ColorBLACK); c.scale(n/2000,n/2000); c.translate(1000,1000); c.drawPath(P,skia.Paint(AntiAlias=True,Color=skia.ColorWHITE)); s.flushAndSubmit(); return a[:,:,0].copy()
if __name__=='__main__':
    A=sys.argv
    if '--maps' not in A: f,b=front(),back(); svg(f,HERE+'/front.svg','正面 · 黑色为磨砂浮雕，白色为镜面底'); svg(b,HERE+'/back.svg','背面 · 黑色为磨砂浮雕，白色为镜面底')
    if '--maps' in A:
        d=A[A.index('--maps')+1]; os.makedirs(d,exist_ok=True)
        for n in('front','back'):
            N=3000; m=raster_svg(n,N); D=cv2.distanceTransform((m>127).astype(np.uint8),cv2.DIST_L2,5); h=np.clip(D/7.5,0,1); h=np.sin(h*np.pi/2); h=cv2.GaussianBlur(h.astype(np.float32),(0,0),1.6)
            cv2.imwrite(f'{d}/{n}_h.png',(h*65535).astype(np.uint16)); cv2.imwrite(f'{d}/{n}_m.png',cv2.GaussianBlur(m,(0,0),1.0))
    if '--class' in A:
        d=A[A.index('--class')+1]; os.makedirs(d,exist_ok=True); svg(front('class'),d+'/front-class.svg','正面 · 班级版'); cv2.imwrite(d+'/front-class.png',255-raster(front('class'),2400))
