# prepare the B5 sticker sheet for rendering: python stickers.py SHEET.png OUTDIR [ink-threshold]
# -> sheet.jpg, lines.jpg (kiss-cut lines added), blank.jpg (liner with every sticker gone), stickers.npz (one flat mesh per sticker, mm)
import sys,os,cv2,numpy as np
def read(p):
    if not p.lower().endswith('.pdf'): return cv2.imread(p)
    import pypdfium2; pg=pypdfium2.PdfDocument(p)[0]; return cv2.cvtColor(np.asarray(pg.render(scale=600/72).to_pil().convert('RGB')),cv2.COLOR_RGB2BGR)
im=read(sys.argv[1]); out=sys.argv[2]; th=int(sys.argv[3]) if len(sys.argv)>3 else 238; os.makedirs(out,exist_ok=True); mm=im.shape[1]/176.
def el(r): k=max(1,round(r*mm)); return cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*k+1,2*k+1))
ink=(im.min(2)<th).astype(np.uint8); b=round(2*mm); ink[:b]=ink[-b:]=0; ink[:,:b]=ink[:,-b:]=0
n,lab,st,_=cv2.connectedComponentsWithStats(cv2.dilate(ink,el(1.25))); cs=[]; big={}
for a,b in ((0,34),(34,60)):   # the name and the motto are brush lettering with wide gaps: keep each line in one piece
    ks=[k for k in range(1,n) if a*mm<=st[k][1]+st[k][3]/2<b*mm and st[k][0]+st[k][2]/2<118*mm]
    if ks:
        for k in ks[1:]: lab[lab==k]=ks[0]
        ys,xs=np.where(lab==ks[0]); st[ks[0]]=[xs.min(),ys.min(),np.ptp(xs)+1,np.ptp(ys)+1,len(xs)]; big[ks[0]]=1
        for k in ks[1:]: st[k][4]=0
for k in range(1,n):
    x,y,w,h,ar=st[k]
    if ar<60*mm*mm: continue
    P=round(12*mm); q=np.pad((lab[y:y+h,x:x+w]==k).astype(np.uint8),P); q=cv2.morphologyEx(q,cv2.MORPH_CLOSE,el(5. if k in big else 2.)); q=(cv2.GaussianBlur(q.astype(np.float32),(0,0),.6*mm)>.5).astype(np.uint8)
    c=max(cv2.findContours(q,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); cs.append(c+np.array([[x-P,y-P]]))
print('stickers:',len(cs))
sheet=im.copy(); cv2.drawContours(sheet,cs,-1,(206,204,202),max(1,round(.16*mm)),cv2.LINE_AA)
from scipy.spatial import Delaunay
hole=im.copy(); hole[:]=(247,248,248); o={}
for k,c in enumerate(cs):
    cv2.drawContours(hole,cs,k,(214,222,226),-1,cv2.LINE_AA); cv2.drawContours(hole,cs,k,(186,193,198),max(1,round(.18*mm)),cv2.LINE_AA)
    q=c[:,0].astype(float)/mm; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[q,q[:1]],axis=0),axis=1))]; n=max(24,int(s[-1]/.7)); t=np.linspace(0,s[-1],n,endpoint=False); Q=np.r_[q,q[:1]]; B=np.c_[np.interp(t,s,Q[:,0]),np.interp(t,s,Q[:,1])]
    lo,hi=B.min(0),B.max(0); gs=.85 if np.hypot(*((lo+hi)/2-[26,148]))<6 else 1.7; gx,gy=np.meshgrid(np.arange(lo[0],hi[0],gs),np.arange(lo[1],hi[1],gs)); G=np.c_[gx.ravel(),gy.ravel()]; f32=B.astype(np.float32).reshape(-1,1,2)
    G=G[[cv2.pointPolygonTest(f32,(float(a),float(b)),True)>.9 for a,b in G]]; V=np.r_[B,G]; T=Delaunay(V).simplices; cen=V[T].mean(1); T=T[[cv2.pointPolygonTest(f32,(float(a),float(b)),False)>0 for a,b in cen]]
    a=V[T]; cr=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]); T[cr>0]=T[cr>0][:,::-1]; T=T[np.abs(cr)>1e-6]   # y points down in the sheet: this winding faces the viewer
    o[f'v{k}']=V.astype(np.float32); o[f'f{k}']=T.astype(np.int32)
np.savez_compressed(out+'/stickers.npz',n=len(cs),**o); cv2.imwrite(out+'/sheet.jpg',im,[1,95]); cv2.imwrite(out+'/lines.jpg',sheet,[1,94]); cv2.imwrite(out+'/blank.jpg',hole,[1,94])
for k in range(len(cs)): print(k,o[f'v{k}'].mean(0).round(0),len(o[f'v{k}']),end=' | ')
