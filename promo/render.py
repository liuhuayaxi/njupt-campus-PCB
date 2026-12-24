"""render queue: python render.py [--fps1] [--workers 2] [--spp 16] [--blender PATH]
--fps1 renders only the frames comp.py needs for one picture per second. Existing frames are skipped, so a run can be resumed."""
import os,re,sys,subprocess,threading,queue,time
H=os.path.dirname(os.path.abspath(__file__)); A=sys.argv[1:]; opt=lambda k,d:A[A.index(k)+1] if k in A else d
src=open(os.path.join(H,'comp.py'),encoding='utf-8').read(); SEG=eval(re.search(r'^SEG=(\[.*\])$',src,re.M)[1]); N=int(re.search(r'^W,H,N=\d+,\d+,(\d+)',src,re.M)[1])
LEN=dict(B=408,J=660,F=1); need={}
def want(s,k): need.setdefault(s,set()).add(k)
if '--fps1' in A:
    for f in range(15,N,30):
        s,a,b=next(x for x in SEG if x[1]<=f<x[2]); k=f-a
        if s=='M6' and k>=72: want('B',min(107,k-72))
        elif s=='F': want('F',0); want('E',239)
        elif s=='B': want('B',k+108)
        elif s[0]!='M': want(s,min(k,LEN.get(s,b-a)-1))
else: need={s:range(LEN.get(s,b-a)) for s,a,b in SEG if s[0]!='M'}
bl=opt('--blender',''); base=[bl,'-b','-P',os.path.join(H,'shots.py')] if bl else [sys.executable,os.path.join(H,'shots.py')]; W=int(opt('--workers','2')); q=queue.Queue()
for s,ks in sorted(need.items(),key=lambda t:-len(t[1])):
    ks=sorted(ks); parts=1 if '--fps1' in A or len(ks)<200 else W
    for i in range(parts): q.put((s,ks[i::parts]))
def work():
    while True:
        try: s,ks=q.get_nowait()
        except queue.Empty: return
        r=subprocess.run(base+['--',s,'--frames',','.join(map(str,ks)),'--spp',opt('--spp','16')],capture_output=True,text=True,encoding='utf-8',errors='ignore'); out=r.stdout+r.stderr
        print('\n'.join(l for l in out.splitlines() if re.search(r'^DONE|^GPU|CPU render|Error',l)),flush=True)
t=time.time(); T=[threading.Thread(target=work) for _ in range(W)]; [x.start() for x in T]; [x.join() for x in T]; print(f'QUEUE DONE {sum(map(len,need.values()))} frames {time.time()-t:.0f}s',flush=True)
