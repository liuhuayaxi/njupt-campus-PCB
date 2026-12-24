"""read the component footprints of the campus map back out of the Gerber copper layer -> city.json
python footprints.py   (needs numpy scipy opencv-python-headless pyclipper mapbox_earcut)"""
import json,os,sys,re,zipfile,cv2,numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.argv=[sys.argv[0]]; from mesh import layers,rd,boolean,W,H
k=1373/W; pad=[]
for _,rs in layers(rd('zhanyou-totem','TopCopper.GTL')):
    for r in rs:
        p=(np.array(max(r,key=len),float)/1e5).astype(np.float32); a=cv2.contourArea(p); (x,y),(w,h),t=cv2.minAreaRect(p)
        if a<3.5 and a/(w*h+1e-9)>.8: pad.append((x,y,*(sorted((w,h))),t if w<h else t+90))
pad=np.array(pad); near=lambda s,l,e=.09:pad[(abs(pad[:,2]-s)<e)&(abs(pad[:,3]-l)<e)]
def groups(P,d,n):
    e=cKDTree(P[:,:2]).query_pairs(d,output_type='ndarray'); _,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(P),)*2),False)
    return [P[l==i] for i in range(l.max()+1) if (l==i).sum()==n]
def box(g):   # oriented box of the pad centres
    (x,y),(w,h),t=cv2.minAreaRect(g[:,:2].astype(np.float32)); t=(t+45)%90-45; return x,y,t
out=[]
def put(kind,x,y,ang,w,h): out.append(dict(kind=kind,x=round(x/10-W/20,4),y=round(y/10-H/20,4),ang=round(ang,1),w=round(w/10,3),h=round(h/10,3),px=[round(x*k),round((H-y)*k)]))
D=near(.3,.3,.07); T=cKDTree(D[:,:2]); used=set()
for i in np.argsort(T.query(D[:,:2],2)[0][:,1]):
    if i in used: continue
    j=[j for j in T.query(D[i,:2],4)[1][1:] if j not in used]; 
    if not j or np.linalg.norm(D[i,:2]-D[j[0],:2])>.75: continue
    j=j[0]; used|={i,j}; v=D[j,:2]-D[i,:2]; c=(D[i,:2]+D[j,:2])/2; put('dorm',*c,(np.degrees(np.arctan2(v[1],v[0]))+90)%180-90,np.linalg.norm(v)+.3,.3)
for kind,(s,l),d,n in (('lab',(.3,.5),1.15,12),('big',(.3,.8),1.6,16),('sot5',(.6,1.1),3.2,5),('teach',(.8,.8),3.2,2),('sot3',(.7,1.25),3.4,3)):
    for g in groups(near(s,l),d,n):
        x,y,t=box(g)
        if kind=='teach': v=g[1,:2]-g[0,:2]; t=(np.degrees(np.arctan2(v[1],v[0]))+90)%180-90
        if kind in('sot5','sot3'): t=(np.median((g[:,4]+90)%180)+90)%180-90   # pads point along the leads
        r=np.radians(t); q=(g[:,:2]-[x,y])@np.array([[np.cos(r),-np.sin(r)],[np.sin(r),np.cos(r)]]); lo,hi=q.min(0),q.max(0); c=(lo+hi)/2; x+=c[0]*np.cos(r)-c[1]*np.sin(r); y+=c[0]*np.sin(r)+c[1]*np.cos(r); put(kind,x,y,t,*(hi-lo)); out[-1]['pads']=[[round(float(v)/10,3) for v in (a-c)] for a in q]
legend=lambda o:o['px'][0]<160 and o['px'][1]>1280
out=[o for o in out if not legend(o)]
# hills and lakes: areas enclosed by silkscreen lines
ppm=20; w,h=round(W*ppm),round(H*ppm); m=np.zeros((h,w),np.uint8); P=boolean(rd('zhanyou-totem','TopSilkscreen.GTO')); cv2.fillPoly(m,[np.round((np.array(q,float)/1e5*[1,-1]+[0,H])*ppm*16).astype(np.int32) for q in P],255,cv2.LINE_8,4)
def enclosed(p,grow=.0):
    f=np.pad(np.where(m>0,1,0).astype(np.uint8),1,constant_values=1); g=m.copy(); s=(int(p[0]/k*ppm),int(p[1]/k*ppm)); _,_,mk,_=cv2.floodFill(g,f,s,128); a=(g==128).astype(np.uint8); a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(9,9)))
    c=max(cv2.findContours(a,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); c=cv2.approxPolyDP(c,1.2,True)[:,0]; return cv2.contourArea(c.astype(np.float32))/ppm**2,[[round(x/ppm/10-W/20,4),round((H-y/ppm)/10-H/20,4)] for x,y in c]
def gaps(x0,x1,y):   # midpoints of the clear stretches along one row of the map (preview pixels)
    r=m[int(y/k*ppm),int(x0/k*ppm):int(x1/k*ppm)]>0; e=np.flatnonzero(np.diff(np.r_[1,r.astype(int),1])); return [((a+b)/2/ppm*k+x0,y) for a,b in zip(e[::2],e[1::2]) if b-a>2]
shapes={}; g=gaps(575,680,870); print('gaps',[round(x) for x,_ in g])
for n,p in list({f'hill{q}':p for q,p in enumerate(g[::-1][:6])}.items())+[('lz',(765,1235)),('lake1',(800,1690)),('lake2',(866,1560))]:
    try: a,c=enclosed(p)
    except ValueError: print(n,'miss'); continue
    shapes[n]=c; print(n,round(a,1),'mm2',len(c))
import collections; print(collections.Counter(o['kind'] for o in out)); print([(o['kind'],o['px'],o['ang'],o['w'],o['h']) for o in out if o['kind']!='dorm'])
shapes={k:v for k,v in shapes.items() if k in('hill2','lake1')}
json.dump(dict(parts=out,shapes=shapes),open('city.json','w'),separators=(',',':')); print(os.path.getsize('city.json'))
