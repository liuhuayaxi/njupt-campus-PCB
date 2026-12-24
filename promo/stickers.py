# prepare the B5 sticker sheet for rendering: python stickers.py SHEET.png OUTDIR [ink-threshold]
# -> sheet.jpg (kiss-cut lines added), hole.jpg (one sticker peeled off), peel.png (that sticker, die-cut alpha), peel.txt (its box in mm)
import sys,os,cv2,numpy as np
im=cv2.imread(sys.argv[1]); out=sys.argv[2]; th=int(sys.argv[3]) if len(sys.argv)>3 else 238; os.makedirs(out,exist_ok=True); mm=im.shape[1]/176.
def el(r): k=max(1,round(r*mm)); return cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*k+1,2*k+1))
ink=(im.min(2)<th).astype(np.uint8); b=round(2*mm); ink[:b]=ink[-b:]=0; ink[:,:b]=ink[:,-b:]=0
n,lab,st,_=cv2.connectedComponentsWithStats(cv2.dilate(ink,el(1.25))); cs=[]
for k in range(1,n):
    x,y,w,h,ar=st[k]
    if ar<60*mm*mm: continue
    P=round(6*mm); q=np.pad((lab[y:y+h,x:x+w]==k).astype(np.uint8),P); q=cv2.morphologyEx(q,cv2.MORPH_CLOSE,el(2.)); q=(cv2.GaussianBlur(q.astype(np.float32),(0,0),.6*mm)>.5).astype(np.uint8)
    c=max(cv2.findContours(q,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); cs.append(c+np.array([[x-P,y-P]]))
print('stickers:',len(cs))
sheet=im.copy(); cv2.drawContours(sheet,cs,-1,(206,204,202),max(1,round(.16*mm)),cv2.LINE_AA)
pt=(144*mm,30*mm); i=[k for k,c in enumerate(cs) if cv2.pointPolygonTest(c,pt,False)>0][0]
hole=sheet.copy(); cv2.drawContours(hole,cs,i,(216,224,228),-1,cv2.LINE_AA); cv2.drawContours(hole,cs,i,(176,184,190),max(1,round(.2*mm)),cv2.LINE_AA)
x,y,w,h=cv2.boundingRect(cs[i]); p=round(.6*mm); x0,y0,x1,y1=x-p,y-p,x+w+p,y+h+p
a=np.zeros(im.shape[:2],np.uint8); cv2.drawContours(a,cs,i,255,-1,cv2.LINE_AA)
cv2.imwrite(out+'/sheet.jpg',sheet,[1,94]); cv2.imwrite(out+'/hole.jpg',hole,[1,94]); cv2.imwrite(out+'/peel.png',np.dstack([im,a])[y0:y1,x0:x1])
open(out+'/peel.txt','w').write(' '.join(f'{v/mm:.3f}' for v in(x0,y0,x1,y1)))
