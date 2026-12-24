# original score + sound design, synthesised from scratch (120 BPM, 62 bars): python music.py OUT.wav
import sys,numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d,uniform_filter1d
SR=48000; DUR=124.; N=int(DUR*SR); rng=np.random.default_rng(7); BT=.5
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
# ---- harmony: 62 bars of 2 s. Sections follow the edit
F_=dict(b=41,c=[53,57,60,67],s=[65,67,69,72,77,79]); C_=dict(b=36,c=[52,55,60,62],s=[64,67,72,74,76,79]); D_=dict(b=38,c=[53,57,62,64],s=[62,65,69,74,76,77]); B_=dict(b=34,c=[53,58,62,69],s=[65,69,70,74,77,81])
fr=lambda f:f/30.; BAR=62; LOOP=[F_,C_,D_,B_]
PR=[B_,F_,C_,D_,B_, C_,D_,D_, D_,B_,F_,C_,C_, F_,C_]+[LOOP[i%4] for i in range(7)]+[D_,B_,F_,C_]+[B_,C_,D_,B_,C_]+[D_,B_,C_]+[F_,C_,D_,B_]+[F_,C_,D_,B_,C_,C_]+[F_,B_,D_,C_,C_]+[LOOP[i%4] for i in range(9)]+[B_,C_,F_,F_]
AIR=set(range(0,6)); TENSE={6,7}; RUN=set(range(8,13)); HALF=set(range(27,34)); FULL=set(range(13,26))|set(range(34,37))|set(range(39,42))|{42,43}|set(range(50,58))
SOFT={38,44,45,46,47,48,49}|{58,59,60,61}; ARP=[0,2,4,1,3,5,2,4,0,3,5,1,4,2,5,3]
MA=[(0,72),(.75,74),(1.5,77),(2.5,81),(3,79)]; MB=[(0,79),(.75,77),(1.5,74),(3,72)]; MC=[(0,81),(1.5,79),(2.5,77),(3.25,74)]
assert len(PR)==BAR,len(PR)
kicks=[]
for b,ch in enumerate(PR):
    t0=b*4*BT; full=b in FULL
    # pads: wide and slow over the aerials
    add('pad',pad(ch['c']+([ch['c'][0]-12] if b in AIR else []),2.,1500 if b in AIR else 700+300*(b-6) if b in TENSE else 900+120*(b-8) if b in RUN else 2600 if full else 1900),t0,1.25 if b in AIR else .85 if full else 1.05)
    # bass
    if full:
        for k in range(8): add('bass',bass(ch['b']+(12 if k in(3,6) else 0),.21),t0+k*.25,.62 if k%2 else .5)
    elif b in HALF: add('bass',bass(ch['b'],1.2),t0,.62); add('bass',bass(ch['b'],.4),t0+1.5,.5)
    elif b in RUN: add('bass',bass(ch['b'],.5),t0,.44); add('bass',bass(ch['b'],.3),t0+.75,.34); add('bass',bass(ch['b'],.4),t0+1.25,.38)
    elif b in AIR or b in SOFT: add('bass',bass(ch['b'],1.85),t0,.42)
    elif b in TENSE: add('bass',bass(ch['b'],.22),t0,.34); add('bass',bass(ch['b'],.22),t0+1.,.34)
    # arp
    for k in range(16):
        v=[1,.5,.7,.5,.9,.45,.75,.5][k%8]
        if b in AIR and (b<2 or k%4): continue
        if b in TENSE and k%2: continue
        if (b in HALF or b in SOFT) and k%2: continue
        if b==26 and k>=12: continue
        br=.7 if b in AIR else .3 if b in TENSE else .4+.14*(b-8)+.02*k if b in RUN else 1.25 if full else .8
        add('pluck',pluck(ch['s'][ARP[k]],.3,br),t0+k*.125,.34*v*(.8 if b in AIR else .5 if b in TENSE else .7 if b in RUN else 1 if full else .6),.55*np.sin(k*2.4))
    # lead
    if b in AIR and b%2==0: 
        for p,m in MC: add('lead',bell(m,2.),t0+p*BT*1.6,.34,.2)
    if full:
        for p,m in (MA if b%4 in(0,2) else MB if b%4==1 else MC): add('lead',bell(m),t0+p*BT,.42,-.15)
    if b in(28,30,32,45,47,60): add('lead',bell(84,2.4),t0,.28,.2); add('lead',bell(81,2.),t0+1.,.22,-.2)
    # drums
    if full:
        for q in range(4): kicks.append(t0+q*BT); add('drum',hat(.11),t0+(q+.5)*BT,.36)
        for q in(1,3): add('drum',CLAP,t0+q*BT,.62)
        for k in range(16): add('drum',hat(.028),t0+k*.125,.16 if k%4 else .08,.3*(-1)**k)
        if b in(14,21,25,36,41,43,53,57):
            for k in range(4): add('drum',CLAP,t0+1.5+k*.125,.22+.1*k)
    elif b in HALF:
        kicks+=[t0,t0+.75]; add('drum',CLAP,t0+1.,.6)
        for k in range(8): add('drum',hat(.04),t0+k*.25,.2 if k%2 else .1,.25*(-1)**k)
    elif b in RUN:
        kicks+=[t0,t0+1.]
        for k in range(8 if b<11 else 16): add('drum',hat(.03),t0+k*(.25 if b<11 else .125),.09+.025*(b-8),.3*(-1)**k)
    elif b in SOFT and b<58:
        kicks.append(t0)
        for k in range(8): add('drum',hat(.03),t0+k*.25,.09 if k%2 else .05,.3*(-1)**k)
for k in kicks: add('kick',KICK,k,.86)
for k in(116.,): kicks.append(k); add('kick',KICK,k,.86)
# ---- sound design
def morse(f0,g,m=81):
    t=f0
    for ch in('-.','-.--'):
        for k in ch:
            n=(15 if k=='-' else 5)/30.; u=T(n); x=(np.sin(2*np.pi*hz(m)*u)+.18*np.sin(2*np.pi*3*hz(m)*u))*adsr(len(u),.006,.012); add('fx',x,fr(t),g,.1); t+=(15 if k=='-' else 5)+5
        t+=10
morse(372,.12); morse(3606,.05)
def wind(d): return flt(rng.normal(size=(int(d*SR),2)),'band',[180,900],1)*(np.sin(np.linspace(0,np.pi,int(d*SR)))**.7)[:,None]
add('fx',wind(11.5),0,.20)
for t_,g in((0.,.45),(16.,.9),(26.,1.),(53.5,.8),(62.,.5),(88.,.35),(98.,.7),(116.,.7)): add('fx',impact(),t_,g)
for t_ in(2.,4.,6.,8.): add('fx',noise_sweep(.5,2600,700,.15,1.),t_-.03,.34)
# the campus turns into a board: traces drawing themselves, then tiles flipping
for k in range(90): q=k/90; u=T(.05); add('fx',np.sin(2*np.pi*(900+1900*q)*(1+.03*rng.normal())*u)*np.exp(-u*90),11.6+q*2.2,.05,.8*np.sin(k*1.3))
for k in range(150): q=k/150; add('fx',RIM[:int(.03*SR)],13.2+2.6*q**.8+.01*rng.random(),.05+.06*np.sin(np.pi*q),.8*np.sin(k*2.1))
add('fx',noise_sweep(3.,260,8500,.95),13.05,.95); u=T(2.7); add('fx',np.sin(2*np.pi*np.cumsum(110*2**(2*(u/2.7)**1.6))/SR)*(u/2.7)**2*adsr(len(u),.1,.02),13.3,.13)
add('fx',noise_sweep(1.6,5200,300,.25,.8),16.1,.6); add('fx',noise_sweep(3.4,260,9000,.97),22.6,.8)
def click(t_,g=1.,lo=190):
    u=T(.16); x=np.sin(2*np.pi*lo*u)*np.exp(-u*38)+.5*flt(rng.normal(size=len(u)),'band',[1500,6000])*np.exp(-u*120)+.35*np.sin(2*np.pi*2300*u)*np.exp(-u*160); add('fx',x,t_,g)
def pop(t_,g,f=420): u=T(.14); add('fx',np.sin(2*np.pi*np.cumsum(f+1300*(u/.14))/SR)*np.exp(-u*26),t_,g)
for i in range(8): pop(fr(900+60*i-16) if i else fr(903),.30,380+35*i)
for i in range(4): add('fx',noise_sweep(.62,500,4200,.55,.9),fr(1320+60*i)+.03,.75); add('fx',RIM,fr(1320+60*i)+.66,.16)
add('fx',noise_sweep(1.55,350,8500,.93,.7),fr(1560),.95); u=T(1.35); add('fx',(np.sin(2*np.pi*np.cumsum(220*2**(2*u/1.35))/SR)*.6+np.sin(2*np.pi*np.cumsum(330*2**(2*u/1.35))/SR)*.4)*adsr(len(u),.2,.05),fr(1563),.12)
for f_ in(1680,1740,1800): add('fx',noise_sweep(.3,3500,900,.12,1.),fr(f_)-.02,.42)
for k in range(176): q=k/176; u=T(.045); add('fx',np.sin(2*np.pi*(1700+2600*q)*(1+.02*rng.normal())*u)*np.exp(-u*110),fr(1863)+q*2.8,.055+.03*q,.7*np.sin(k*1.7))
u=T(2.8); add('fx',np.sin(2*np.pi*np.cumsum(180*2**(1.2*u/2.8))/SR)*(.5+.5*np.sin(2*np.pi*31*u))*adsr(len(u),.2,.08),fr(1863),.05)
add('fx',noise_sweep(.7,500,3000,.5,.9),fr(2042),.4); add('fx',noise_sweep(4.6,300,2200,.5,.6),fr(2070),.55)
# stickers: paper slide, the crest lets go, the rest snap off, then the burst
add('fx',noise_sweep(1.6,700,3200,.3,1.),fr(2280),.45); pop(fr(2366),.5,260); add('fx',noise_sweep(1.2,600,2600,.4,.9),fr(2366),.35)
for k in range(24): pop(fr(2430+.9*k),.17,300+26*k); add('fx',RIM[:int(.03*SR)],fr(2430+.9*k),.10,.8*np.sin(k*2.))
add('fx',noise_sweep(1.,400,5200,.2,.9),fr(2430),.6); add('fx',noise_sweep(1.1,400,7000,.92,.7),fr(2542)-1.1,.6); add('fx',impact(),fr(2546),.75); add('fx',noise_sweep(1.6,6500,500,.12,1.),fr(2546),1.)
add('fx',noise_sweep(1.5,300,6000,.96,.8),fr(2594),.75)
def ding(t_,g):   # struck metal: inharmonic partials
    u=T(2.6); x=sum(a*np.sin(2*np.pi*f*u*(1+.0006*k))*np.exp(-u*d) for k,(f,a,d) in enumerate(((2093,.5,2.2),(2101,.4,2.3),(3951,.34,3.4),(5588,.26,5.),(7459,.18,7.),(9397,.1,9.)))); add('fx',x*np.minimum(1,u/.001),t_,g,.25)
ding(fr(2640),.30); ding(fr(2700),.10); ding(fr(2766),.20); ding(fr(2850),.14)
for f_ in(2775,2810,2850): add('fx',noise_sweep(.7,900,6000,.5,.9),fr(f_),.36)
for i in range(10): add('fx',noise_sweep(.7,500,2400,.5,1.),fr(2940+56.5*(i+.5))-.35,.28)
add('fx',noise_sweep(1.8,350,8000,.94,.7),fr(3500)-1.8,.6)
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
sec=[20*np.log10(np.sqrt((mix[int(b*2*SR):int(b*2*SR+2*SR)]**2).mean())+1e-9) for b in range(BAR)]; print('bar RMS',' '.join('%.0f'%s for s in sec))
wavfile.write(sys.argv[1],SR,(np.clip(mix+rng.uniform(-1,1,mix.shape)/65536,-1,1)*32767).astype(np.int16))
