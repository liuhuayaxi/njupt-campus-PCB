"""render queue: python render.py [--fps1] [--workers 2] [--spp 16] [--blender PATH]
--fps1 renders only the frames comp.py needs for one picture per second. Existing frames are skipped, so a run can be resumed.
--reverse works from the last frame backwards: two machines can start at opposite ends and meet in the middle.
--uhd: 3840x2160, 60 pictures a second, scene-linear EXR (frame numbers then count sixtieths of a second).
--order P,K,E: these shots in this order. --elsewhere FILE: a list of frames (P/0012) that need not be rendered here; it is read again before every frame."""
import os,re,sys,subprocess,threading,queue,time
H=os.path.dirname(os.path.abspath(__file__)); A=sys.argv[1:]; opt=lambda k,d:A[A.index(k)+1] if k in A else d
sys.path.insert(0,H); from plan import *; N=TOTAL
LEN=RENDER; need={}
def want(s,k): need.setdefault(s,set()).add(k)
if '--fps1' in A:
    for f in range(15,N,30):
        s,a,b=next(x for x in SEG if x[1]<=f<x[2]); k=f-a
        if s=='M6' and k>=72: want('B',min(107,k-72))
        elif s=='B': want('B',k+LOCK)
        elif s[0]!='M': want(s,min(k,LEN[s]-1)); s=='L' and k<LASER1+14 and want('G',GEND+k)
elif '--draft' in A:   # motion check: python render.py --draft B:0-1128,S:0-480 --step 2 --scale 50 --spp 6 --out draft
    for d in opt('--draft','').split(','): s,g=d.split(':'); a,b=map(int,g.split('-')); need.setdefault(s,set()).update(range(a,b,int(opt('--step','2'))))
else: need={s:range(n*(2 if '--uhd' in A else 1)) for s,n in RENDER.items()}
bl=opt('--blender',''); base=[bl,'-b','-P',os.path.join(H,'shots.py')] if bl else [sys.executable,os.path.join(H,'shots.py')]; W=int(opt('--workers','2')); q=queue.Queue()
for s in opt('--skip','').split(','): need.pop(s,None)
order=opt('--order','').split(',') if '--order' in A else sorted(need,key=lambda s:-len(need[s]))   # --order B,S,J: only these shots, in this order
for s,ks in ((s,need[s]) for s in order if s in need):
    ks=sorted(ks,reverse='--reverse' in A); parts=1 if '--fps1' in A or len(ks)<200 else W
    for i in range(parts): q.put((s,ks[i::parts]))
def work():
    while True:
        try: s,ks=q.get_nowait()
        except queue.Empty: return
        r=subprocess.run(base+['--',s,'--frames',','.join(map(str,ks)),'--spp',opt('--spp','16'),'--scale',opt('--scale','100'),'--out',opt('--out','frames'),*(['--sub','2','--exr','1','--size','3840x2160'] if '--uhd' in A else []),*(['--elsewhere',opt('--elsewhere','')] if '--elsewhere' in A else [])],capture_output=True,text=True,encoding='utf-8',errors='ignore'); out=r.stdout+r.stderr
        print('\n'.join(l for l in out.splitlines() if re.search(r'^DONE|^GPU|CPU render|Error',l)),flush=True)
t=time.time(); T=[threading.Thread(target=work) for _ in range(W)]; [x.start() for x in T]; [x.join() for x in T]; print(f'QUEUE DONE {sum(map(len,need.values()))} frames {time.time()-t:.0f}s',flush=True)
