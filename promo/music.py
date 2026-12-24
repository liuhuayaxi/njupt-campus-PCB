# original score + sound design, synthesised from scratch (120 BPM, 34 bars): python music.py OUT.wav
import sys,numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d,uniform_filter1d
SR=48000; DUR=68.; N=int(DUR*SR); rng=np.random.default_rng(7); BT=.5
bus={k:np.zeros((N+SR*4,2)) for k in('kick','drum','bass','pad','pluck','lead','fx')}
hz=lambda m:440*2**((m-69)/12)
def add(b,x,t,g=1.,pan=0.):
    i=int(round(t*SR)); x=np.atleast_2d(x.T).T if x.ndim==1 else x
    if x.shape[1]==1: x=x*np.array([[np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4)]])*1.2
    n=min(len(x),len(bus[b])-i); 
    if n>0: bus[b][i:i+n]+=x[:n]*g
def flt(x,kind,f,o=2): return sosfilt(butter(o,np.array(f)/(SR/2),kind,output='sos'),x,axis=0)
T=lambda d:np.arange(int(d*SR))/SR
def adsr(n,a,r): e=np.ones(n); a=max(1,int(a*SR)); r=max(1,int(r*SR)); e[:a]=np.linspace(0,1,a); e[-r:]*=np.linspace(1,0,r)**1.5; return e
# ---- drums
t=T(.42); KICK=np.sin(2*np.pi*(47*t+ (165-47)/34*(1-np.exp(-34*t))))*np.exp(-t*7.5)+.25*rng.normal(size=len(t))*np.exp(-t*420); KICK=np.tanh(KICK*1.7)*.8
t=T(.26); cl=rng.normal(size=(len(t),2)); env=sum(np.where(t>=d,np.exp(-(t-d)*(210 if d<.02 else 24)),0) for d in(0,.009,.018,.027)); CLAP=flt(cl*env[:,None],'band',[900,6500])*.55
def hat(d): t=T(d*1.6+.02); return flt(rng.normal(size=(len(t),2))*np.exp(-t/d*2.6)[:,None],'high',7800,3)*.45
t=T(.07); RIM=(np.sin(2*np.pi*1750*t)+.6*np.sin(2*np.pi*520*t))*np.exp(-t*95)
# ---- tonal voices
def pluck(m,d=.34,br=1.,g=1.):
    t=T(d+.25); f=hz(m); x=np.zeros((len(t),2))
    for k in range(1,16):
        if f*k>15000: break
        a=k**-1.05*np.exp(-t*(5.5+k*4.2/br)); 
        for s,det in((0,.9985),(1,1.0015)): x[:,s]+=a*np.sin(2*np.pi*f*k*det*t+k*.7*s)
    return x*np.minimum(1,t/.002)[:,None]*adsr(len(t),.001,.06)[:,None]*g*.5
def bell(m,d=1.5):
    t=T(d); f=hz(m); mod=np.sin(2*np.pi*f*3.5*t)*np.exp(-t*7)*1.5
    x=np.sin(2*np.pi*f*t+mod)*np.exp(-t*3.1)+.35*np.sin(2*np.pi*2*f*t)*np.exp(-t*6); return x*np.minimum(1,t/.003)*adsr(len(t),.001,.2)*.5
def pad(ms,d,cut):
    t=T(d+1.); x=np.zeros((len(t),2))
    for m in ms:
        for i,c in enumerate((-9,-5,0,5,9)):
            f=hz(m)*2**(c/1200); ph=rng.random(); saw=2*((f*t+ph)%1)-1; p=(i-2)/2.4; x[:,0]+=saw*(1-p)*.5; x[:,1]+=saw*(1+p)*.5
    x=flt(x,'low',cut,2); x=flt(x,'high',170); return x*adsr(len(t),.35,1.)[:,None]/len(ms)*.55
def bass(m,d):
    t=T(d); f=hz(m); s=2*((f*2*t)%1)-1; x=np.sin(2*np.pi*f*t)*1.0+flt(s,'low',420,2)*.45; return np.tanh(x*1.3)*adsr(len(t),.006,.05)*.7
def noise_sweep(d,f0,f1,pk=.6,q=.6):
    n=int(d*SR); x=rng.normal(size=(n,2)); out=np.zeros((n,2)); B=2400; w=np.hanning(B)
    for i in range(0,n-B,B//2):
        f=f0*(f1/f0)**(i/n); out[i:i+B]+=flt(x[i:i+B],'band',[f*(1-q/2),min(f*(1+q),22000)],1)*w[:,None]
    u=np.linspace(0,1,n); return out*np.where(u<pk,(u/pk)**2.2,((1-u)/(1-pk))**1.6)[:,None]
def impact(g=1.):
    t=T(2.6); s=np.sin(2*np.pi*(36*t+38/9*(1-np.exp(-9*t))))*np.exp(-t*2.1); n=flt(rng.normal(size=(len(t),2)),'low',2600)*np.exp(-t*5)[:,None]*.45; return (np.tanh(s*1.6)[:,None]+n)*g*.7
# ---- harmony
F_=dict(b=41,c=[53,57,60,67],s=[65,67,69,72,77,79]); C_=dict(b=36,c=[52,55,60,62],s=[64,67,72,74,76,79]); D_=dict(b=38,c=[53,57,62,64],s=[62,65,69,74,76,77]); B_=dict(b=34,c=[53,58,62,69],s=[65,69,70,74,77,81])
PR=[D_,D_,D_,B_,C_,F_,C_,D_,B_,C_,F_,C_,D_,B_,C_,B_,F_,D_,C_,D_,B_,F_,C_,D_,B_,F_,D_,B_,F_,C_,F_,B_,F_,F_]
FULL=set(range(5,14))|set(range(21,32)); HALF=set(range(15,21)); ARP=[0,2,4,1,3,5,2,4,0,3,5,1,4,2,5,3]
MA=[(0,72),(.75,74),(1.5,77),(2.5,81),(3,79)]; MB=[(0,79),(.75,77),(1.5,74),(3,72)]
kicks=[]
for b,ch in enumerate(PR):
    t0=b*4*BT
    # pads
    if b<2: 
        if b==0: add('pad',pad([38,45,50],4.,420),0,.8)
    else: add('pad',pad(ch['c'],2.,900 if b<5 else 2600 if b in FULL else 1900),t0,.85 if b in FULL else 1.05)
    # bass
    if b in FULL:
        for k in range(8): add('bass',bass(ch['b']+(12 if k in(3,6) else 0),.21),t0+k*.25,.62 if k%2 else .5)
    elif b in HALF: add('bass',bass(ch['b'],1.2),t0,.62); add('bass',bass(ch['b'],.4),t0+1.5,.5)
    elif 2<=b<5: add('bass',bass(ch['b'],.5),t0,.4); add('bass',bass(ch['b'],.3),t0+.75,.3); add('bass',bass(ch['b'],.4),t0+1.25,.34)
    elif b>=32: add('bass',bass(ch['b'],1.8),t0,.5)
    # arp
    if 2<=b<33:
        for k in range(16):
            v=[1,.5,.7,.5,.9,.45,.75,.5][k%8]; 
            if b in HALF and k%2: continue
            if b==14 and k>=10: continue
            br=.35+.22*(b-2)+.013*k*2 if b<5 else 1.25 if b in FULL else .8 if b in HALF else .6; add('pluck',pluck(ch['s'][ARP[k]],.3,br),t0+k*.125,.34*v*(.6 if b<5 else 1 if b<32 else .55),.55*np.sin(k*2.4))
    # lead
    if b in FULL or b in(16,18,20,32):
        for p,m in (MA if b%2 else MB): add('lead',bell(m),t0+p*BT,.42 if b in FULL else .34,-.15)
    if b in(15,17,19): add('lead',bell(84,2.4),t0+(.0),.3,.2); add('lead',bell(81,2.),t0+1.,.24,-.2)
    # drums
    if b in FULL:
        for q in range(4): kicks.append(t0+q*BT); add('drum',hat(.11),t0+(q+.5)*BT,.36)
        for q in(1,3): add('drum',CLAP,t0+q*BT,.62)
        for k in range(16): add('drum',hat(.028),t0+k*.125,.16 if k%4 else .08,.3*(-1)**k)
        if b in(9,13,23,29,31):
            for k in range(4): add('drum',CLAP,t0+1.5+k*.125,.22+.1*k)
    elif b in HALF:
        kicks+= [t0,t0+.75]; add('drum',CLAP,t0+1.,.6)
        for k in range(8): add('drum',hat(.04),t0+k*.25,.2 if k%2 else .1,.25*(-1)**k)
    elif 2<=b<5:
        kicks+=[t0,t0+1.]
        for k in range(8 if b<4 else 16): add('drum',hat(.03),t0+k*(.25 if b<4 else .125),.09+.03*(b-2),.3*(-1)**k)
    elif b==14:
        kicks+=[t0,t0+.5,t0+.875]
    elif b<2:
        for k in range(4): add('drum',RIM,t0+k*BT,.05)
for k in kicks: add('kick',KICK,k,.86)
kicks+= [64.]; add('kick',KICK,64.,.86)
# ---- sound design (frame numbers / 30)
fr=lambda f:f/30.
def morse(f0,g,m=81):
    t=f0
    for ch in('-.','-.--'):
        for k in ch:
            n=(15 if k=='-' else 5)/30.; u=T(n); x=(np.sin(2*np.pi*hz(m)*u)+.18*np.sin(2*np.pi*3*hz(m)*u))*adsr(len(u),.006,.012); add('fx',x,fr(t),g,.1); t+=(15 if k=='-' else 5)+5
        t+=10
morse(0,.17); morse(1916,.05)
add('fx',impact(.5),0,.7); add('fx',noise_sweep(1.6,300,3000,.9),2.5,.5); add('fx',noise_sweep(3.8,260,9000,.97),6.2,.95)
u=T(3.); add('fx',np.sin(2*np.pi*np.cumsum(110*2**(2*(u/3)**1.6))/SR)*(u/3)**2*adsr(len(u),.1,.02),7.,.14)
for t_,g in((10.,1.),(29.5,.8),(38.,.5),(42.,.8),(60.,1.),(64.,.55)): add('fx',impact(),t_,g)
for t_ in(20.,22.,24.,26.): add('fx',noise_sweep(.62,500,4200,.55,.9),t_+.03,.75); add('fx',RIM,t_+.66,.16)
for t_ in(14.,16.,18.,32.,34.,36.,38.,42.,44.,46.,56.): add('fx',noise_sweep(.3,3500,900,.12,1.),t_-.02,.42)
add('fx',noise_sweep(1.55,350,8500,.93,.7),28.,.95)
u=T(1.35); add('fx',(np.sin(2*np.pi*np.cumsum(220*2**(2*u/1.35))/SR)*.6+np.sin(2*np.pi*np.cumsum(330*2**(2*u/1.35))/SR)*.4)*adsr(len(u),.2,.05),28.1,.12)
def click(t_,g=1.,lo=190):
    u=T(.16); x=np.sin(2*np.pi*lo*u)*np.exp(-u*38)+.5*flt(rng.normal(size=len(u)),'band',[1500,6000])*np.exp(-u*120)+.35*np.sin(2*np.pi*2300*u)*np.exp(-u*160); add('fx',x,t_,g)
click(fr(1260+27),.75,170); click(fr(1320+24),.7,240); click(fr(1380+39),.7,210); click(fr(1380+41),.4,260); add('fx',noise_sweep(.7,500,3500,.5,.9),fr(1380+12),.5)
# sticker peel: gritty crackle, then a soft pop as it lets go
u=T(1.0); cr=flt(rng.normal(size=(len(u),2)),'band',[2200,11000])*(np.repeat(rng.random(len(u)//220+1)**3,220)[:len(u)])[:,None]*np.sin(np.pi*np.clip(u/1.,0,1))[:,None]; add('fx',cr,fr(1502),.62)
u=T(.12); add('fx',np.sin(2*np.pi*np.cumsum(260+900*(u/.12))/SR)*np.exp(-u*30),fr(1528),.5)
add('fx',noise_sweep(.9,700,3000,.35,1.),48.,.45); add('fx',noise_sweep(.8,900,300,.3,1.),56.15,.7)
for i in range(4): add('fx',RIM,56.35+i*.12,.13,-.5+.33*i)
def ding(t_,g):   # struck metal: inharmonic partials
    u=T(2.2); x=sum(a*np.sin(2*np.pi*f*u*(1+.0006*k))*np.exp(-u*d) for k,(f,a,d) in enumerate(((2093,.5,2.4),(2101,.4,2.5),(3951,.34,3.6),(5588,.26,5.),(7459,.18,7.),(9397,.1,9.)))); add('fx',x*np.minimum(1,u/.001),t_,g,.25)
ding(52.45,.24); ding(54.45,.2)
for t_ in(52.,54.): add('fx',noise_sweep(.55,900,6000,.5,.9),t_,.55)
add('fx',noise_sweep(1.4,350,8000,.92,.7),58.55,.6)
# laser: a stream of tiny glassy ticks climbing in pitch as the layers rise
for k in range(136):
    q=k/136; u=T(.045); add('fx',np.sin(2*np.pi*(1700+2600*q)*(1+.02*rng.normal())*u)*np.exp(-u*110),38.1+q*2.14,.055+.03*q,.7*np.sin(k*1.7))
u=T(2.15); add('fx',np.sin(2*np.pi*np.cumsum(180*2**(1.2*u/2.15))/SR)*(.5+.5*np.sin(2*np.pi*31*u))*adsr(len(u),.2,.08),38.1,.05)
# ---- mix
def L(b): return bus[b]
env=np.ones(N+SR*4)
for k in kicks:
    i=int(k*SR); n=int(.30*SR); env[i:i+n]=np.minimum(env[i:i+n],.28+.72*np.linspace(0,1,n)**.8)
sc=lambda d:(1-d+d*env)[:,None]
def verb(x,d,lo=250,hi=7000):
    n=int(d*SR); ir=rng.normal(size=(n,2))*np.exp(-np.linspace(0,6.5,n))[:,None]; ir=flt(flt(ir,'low',hi),'high',lo); ir/=np.sqrt((ir**2).sum(0)); return np.stack([fftconvolve(x[:,c],ir[:,c])[:len(x)] for c in(0,1)],1)
def echo(x,dt=.375,fb=.42,n=5):
    o=np.zeros_like(x); s=int(dt*SR); y=flt(x,'band',[400,5200],1)
    for k in range(1,n+1): z=y if k%2==0 else y[:,::-1]; o[s*k:]+=z[:-s*k]*fb**k
    return o
pl=L('pluck'); ld=L('lead'); fx=L('fx'); 
mix=L('kick')*.72+L('drum')*1.0+L('bass')*sc(.85)*.50+L('pad')*sc(.6)*.74+(pl+echo(pl)*.75)*sc(.35)*1.0+(ld+echo(ld)*.8)*sc(.2)*.88+fx*.80
mix+=verb(pl*.5+ld*.75+L('pad')*.3+fx*.55+L('drum')*.13,2.4)*.42
mix=mix[:N]; mix=flt(mix,'high',32); mix=mix-.30*flt(mix,'low',85,1)+.55*flt(mix,'high',3000,1); mix=np.tanh(mix*1.05)
fo=int(1.3*SR); mix[-fo:]*=(np.linspace(1,0,fo)**1.4)[:,None]
def lufs(x):   # BS.1770 K-weighting, gated
    from scipy.signal import lfilter
    a=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x,axis=0); a=lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],a,axis=0)
    w=int(.4*SR); h=w//4; p=np.array([(a[i:i+w]**2).mean(0).sum() for i in range(0,len(a)-w,h)]); l=-.691+10*np.log10(p+1e-12); g=p[l>-70]; r=-.691+10*np.log10(g.mean())-10; return -.691+10*np.log10(p[l>r].mean())
def limit(x,c=.86):
    pk=np.abs(x).max(1); g=np.minimum(1,c/np.maximum(pk,1e-9)); w=int(.004*SR); g=uniform_filter1d(minimum_filter1d(g,2*w+1),w); return x*g[:,None]
for _ in range(3): mix=limit(mix*10**((-14.-lufs(mix))/20))
print('LUFS %.1f  peak %.2f dBFS'%(lufs(mix),20*np.log10(np.abs(mix).max())))
sec=[20*np.log10(np.sqrt((mix[int(b*2*SR):int(b*2*SR+2*SR)]**2).mean())+1e-9) for b in range(34)]; print('bar RMS',' '.join('%.0f'%s for s in sec))
wavfile.write(sys.argv[1],SR,(np.clip(mix+rng.uniform(-1,1,mix.shape)/65536,-1,1)*32767).astype(np.int16))
