# original score + sound design, synthesised from scratch (120 BPM): python music.py OUT.wav
import sys,numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from plan import *
import sounds; E0,G0,L0,P0,S0,K0,J0=(AT[q] for q in 'EGLPSKJ')
from scipy.ndimage import minimum_filter1d,uniform_filter1d
SR=48000; DUR=TOTAL/30.; N=int(DUR*SR); rng=np.random.default_rng(7); BT=.5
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
# ---- harmony: bars of 2 s. Sections follow the edit in plan.py. They were written for 74 bars; the two bars in CUT went with a tighter totem and sticker sequence
F_=dict(b=41,c=[53,57,60,67],s=[65,67,69,72,77,79]); C_=dict(b=36,c=[52,55,60,62],s=[64,67,72,74,76,79]); D_=dict(b=38,c=[53,57,62,64],s=[62,65,69,74,76,77]); B_=dict(b=34,c=[53,58,62,69],s=[65,69,70,74,77,81])
fr=lambda f:f/30.; CUT=(30,54); BARS=[b for b in range(74) if b not in CUT]; BAR=len(BARS); LOOP=[F_,C_,D_,B_]; bf=lambda f:B0+f   # bf: frame of shot B -> film frame
PR=[B_,F_, D_,D_,B_, D_,D_,B_,F_,C_,D_,B_,F_,C_,D_,B_,C_]+[F_,C_,D_,B_,F_,C_,D_,B_,F_,B_,C_]+[D_,D_,B_,B_]+[F_,C_,D_,B_,C_]+[F_,C_,D_]+[B_,F_,D_,B_,F_,C_]+[F_,C_,D_,C_]+[F_,B_]+[D_,D_,B_,C_]+[F_,C_,D_]+[F_,B_,D_,C_,C_]+[F_,C_,D_,B_,C_]+[F_,C_]+[B_,C_,F_]
#    opening, the walk by night, daylight and the boards, the shadow, the orbit, laser, glass to print, stands, the sheet, peel, burst, medal, the family, title, thanks
AIR={0,1}; TENSE={2,3,4}; RUN=set(range(5,17)); FULL=set(range(17,28))|{46,47,48}|{56,57,58}|set(range(64,69)); HALF=set(range(32,40))|{69,70}; SOFT=set(range(28,32))|set(range(40,46))|{49,50,51,55}|set(range(59,64))|{71,72,73}; HUSH={52,53,54}
ARP=[0,2,4,1,3,5,2,4,0,3,5,1,4,2,5,3]; MA=[(0,72),(.75,74),(1.5,77),(2.5,81),(3,79)]; MB=[(0,79),(.75,77),(1.5,74),(3,72)]; MC=[(0,81),(1.5,79),(2.5,77),(3.25,74)]
assert len(PR)==74 and BAR*60==TOTAL,(len(PR),BAR)
def key_(m,g=1.):   # soft felt piano: a few decaying partials with a little hammer noise
    t=T(3.4); f=hz(m); x=sum(k**-1.5*np.sin(2*np.pi*f*k*(1+.0004*k*k)*t)*np.exp(-t*(1.1+.75*k)) for k in range(1,9)); h=flt(rng.normal(size=len(t)),'band',[300,2200])*np.exp(-t*70)*.10; return (x+h)*np.minimum(1,t/.006)*adsr(len(t),.001,.6)*.55*g
kicks=[]
for i_,b in enumerate(BARS):
    ch=PR[b]; t0=i_*4*BT; full=b in FULL
    add('pad',pad(ch['c']+([ch['c'][0]-12] if b in AIR else []),2.,1300 if b in AIR else 620+240*(b-2) if b in TENSE else 820+58*(b-5) if b in RUN else 2600 if full else 900 if b in HUSH else 1900),t0,1.2 if b in AIR else .85 if full else .7 if b in HUSH else 1.05)
    if full:
        for k in range(8): add('bass',bass(ch['b']+(12 if k in(3,6) else 0),.21),t0+k*.25,.62 if k%2 else .5)
    elif b in HALF: add('bass',bass(ch['b'],1.2),t0,.62); add('bass',bass(ch['b'],.4),t0+1.5,.5)
    elif b in RUN:   # a slow pulse, like a clock line
        for k in range(8): add('bass',bass(ch['b'],.16),t0+k*.25,(.44 if k%4==0 else .22))
    elif b in AIR or b in SOFT: add('bass',bass(ch['b'],1.85),t0,.40)
    elif b in TENSE: add('bass',bass(ch['b'],.22),t0,.30); add('bass',bass(ch['b'],.22),t0+1.,.30)
    for k in range(16):
        v=[1,.5,.7,.5,.9,.45,.75,.5][k%8]
        if b in AIR or b in HUSH: continue
        if b in TENSE and k%4: continue
        if (b in HALF or b in SOFT) and k%2: continue
        if b==28 and k>=12: continue
        br=.3 if b in TENSE else .34+.042*(b-5)+.01*k if b in RUN else 1.25 if full else .8
        add('pluck',pluck(ch['s'][ARP[k]],.3,br),t0+k*.125,.34*v*(.45 if b in TENSE else .55 if b in RUN else 1 if full else .6),.55*np.sin(k*2.4))
    # felt piano carries the quiet parts
    if b in AIR or b in TENSE or b in RUN or b in HUSH:
        for p,m,g in {0:((0,74,1.),(1.5,77,.8),(3,81,.9)),1:((0,79,1.),(2,77,.7),(3,72,.7))}[b%2]: add('lead',key_(m if m<80 or b not in HUSH else m-12,1.),t0+p*BT,(.62 if b in AIR else .30 if b in RUN else .40)*g,.15)
        add('lead',key_(ch['b']+12),t0,.42 if b in AIR else .2,-.2)
    if full:
        for p,m in (MA if b%4 in(0,2) else MB if b%4==1 else MC): add('lead',bell(m),t0+p*BT,.42,-.15)
    if b in(33,35,41,43,45,51,60,62,71): add('lead',bell(84,2.4),t0,.28,.2); add('lead',bell(81,2.),t0+1.,.22,-.2)
    if full:
        for q in range(4): kicks.append(t0+q*BT); add('drum',hat(.11),t0+(q+.5)*BT,.36)
        for q in(1,3): add('drum',CLAP,t0+q*BT,.62)
        for k in range(16): add('drum',hat(.028),t0+k*.125,.16 if k%4 else .08,.3*(-1)**k)
        if b in(20,24,27,48,58,66,68):
            for k in range(4): add('drum',CLAP,t0+1.5+k*.125,.22+.1*k)
    elif b in HALF:
        kicks+=[t0,t0+.75]; add('drum',CLAP,t0+1.,.6)
        for k in range(8): add('drum',hat(.04),t0+k*.25,.2 if k%2 else .1,.25*(-1)**k)
    elif b in RUN:
        kicks+=[t0]+([t0+1.] if b>8 else [])
        for k in range(8): add('drum',hat(.03),t0+k*.25,.06+.009*(b-5),.3*(-1)**k)
    elif b in SOFT and b<71:
        kicks.append(t0)
        for k in range(8): add('drum',hat(.03),t0+k*.25,.09 if k%2 else .05,.3*(-1)**k)
for k in kicks: add('kick',KICK,k,.86)
kicks.append(fr(THANKS)); add('kick',KICK,fr(THANKS),.86)
# ---- duck the band while the real place is on screen, and under the peel
duck=np.ones(N+SR*4)
def window(a,b,g,ra=.25,rb=.3):
    i0,i1,i2,i3=(int(max(0,v)*SR) for v in(a,a+ra,b-rb,b)); w=np.ones(len(duck)); w[i0:i1]=np.linspace(1,g,i1-i0); w[i1:i2]=g; w[i2:i3]=np.linspace(g,1,i3-i2); duck[:]*=w
for nm,cl,b,n,_ in STOPS: window(fr(bf(b+sum(PACE.get(cl,(IN,HOLD))[:2])-4)),fr(bf(b+n)),.30)
window(fr(G0+REAL0+IN+HOLD-4),fr(G0+REAL0+REALN),.34); window(fr(S0+PEEL0-14),fr(S0+PEEL1+6),.62)
# ---- ambience of the real places: breeze and birds, a fountain at the gate
def breeze(d,g=1.):
    n=int(d*SR); e=np.interp(np.arange(n),np.linspace(0,n,9),rng.uniform(.5,1.,9)); return flt(rng.normal(size=(n,2)),'band',[220,1500],1)*(e*np.minimum(1,np.minimum(np.arange(n),n-np.arange(n))/(.35*SR)))[:,None]*g
def bird(t_,g,pan):
    b=rng.uniform(3200,4700)
    for k in range(rng.integers(2,6)):
        d=rng.uniform(.045,.10); u=T(d); f=b*(1+rng.uniform(-.1,.12)+rng.uniform(-.25,.25)*(u/d)+.03*np.sin(2*np.pi*rng.uniform(25,45)*u)); add('fx',np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*u/d)**2,t_,g,pan); t_+=d+rng.uniform(.02,.09)
add('fx',breeze(6.4),0,.26); add('fx',noise_sweep(2.9,220,3400,.66,.8),fr(66),.60); [bird(t_,.05,p) for t_,p in((.7,-.6),(1.6,.5),(2.7,-.2),(3.3,.7))]
for nm,cl,b,n,_ in STOPS:
    a,z=fr(bf(b+2)),fr(bf(b+n)); add('fx',breeze(z-a+.3),a,.30); [bird(a+x*(z-a),.055,p) for x,p in((.28,-.5),(.50,.6),(.72,-.1))]
    if cl=='R_gate': n_=int((z-a+.2)*SR); add('fx',flt(rng.normal(size=(n_,2)),'high',2600,1)*(np.minimum(1,np.minimum(np.arange(n_),n_-np.arange(n_))/(.4*SR)))[:,None],a,.045)
add('fx',breeze(REALN/30+.2),fr(G0+REAL0),.30); [bird(fr(G0+REAL0+f_),.055,q_) for f_,q_ in((20,-.5),(38,.6),(54,-.1))]
# ---- sound design
rec={k:sounds.load(k,SR) for k in('page','pages','paper','crumple')}
def slot0(d): x=rec['page'][int(.35*SR):int((.35+d)*SR)]; n=len(x); return x*np.minimum(1,np.minimum(np.arange(n)/(.15*SR),(n-np.arange(n))/(.3*SR)))[:,None]/(np.abs(x).max()+1e-9)
def hum(d,f=100.):
    t=T(d); return (np.sign(np.sin(2*np.pi*f*t))*.25+np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*3*f*t))*(1+.35*np.sin(2*np.pi*7*t))
def zip_(t_,g=1.,up=True):   # the red line: a short electric arc sweeping across
    d=.46; n=int(d*SR); u=np.arange(n)/SR; f=np.linspace(700,3400,n) if up else np.linspace(3400,700,n); c=np.sin(2*np.pi*np.cumsum(f)/SR+3*np.sin(2*np.pi*50*u))*.22+flt(rng.normal(size=n),'band',[1800,9000])*(np.repeat(rng.random(n//180+1)**2.5,180)[:n])*.9
    pn=np.linspace(-.8,.8,n) if up else np.linspace(.8,-.8,n); e=np.sin(np.pi*np.linspace(0,1,n))**.8; add('fx',np.c_[c*e*np.cos((pn+1)*np.pi/4),c*e*np.sin((pn+1)*np.pi/4)],t_,g)
    u=T(.35); add('fx',np.sin(2*np.pi*(52*u+4*(1-np.exp(-18*u))))*np.exp(-u*9),t_,g*.55)
for nm,cl,b,n,_ in STOPS:
    i_,h_,_o,b_=PACE.get(cl,(IN,HOLD,OUT,BACK)); zip_(fr(bf(b)),.30); u=T(fr(h_+4)); add('fx',hum(len(u)/SR)*adsr(len(u),.1,.15),fr(bf(b+i_-2)),.030); zip_(fr(bf(b+i_+h_)),.34); zip_(fr(bf(b+n-b_)),.34,True)
add('lead',bell(88,2.8),fr(bf(STOPS[1][2]+PACE['R_lib'][0])),.20,0.)   # the two rainbows meet
for k,(_s,f_,*_r) in enumerate(ASK): add('lead',bell((77,81)[k],2.6),fr(f_+6),.13,(-.3,.2)[k])
for t_,g in((0.,.35),(10.,.9),(fr(E0),.9),(fr(G0+INK1+4),.60),(fr(S0+BURST),.8),(fr(K0),.35),(fr(J0+368),.75),(fr(TITLE-20),.6),(fr(THANKS),.35)): add('fx',impact(),t_,g)
s0=120   # film frame where the aerial over the main axis begins
for k in range(90): q=k/90; u=T(.05); add('fx',np.sin(2*np.pi*(900+1900*q)*(1+.03*rng.normal())*u)*np.exp(-u*90),fr(s0+48)+q*2.2,.045,.8*np.sin(k*1.3))
for k in range(190): q=k/190; add('fx',RIM[:int(.03*SR)],fr(s0+94)+2.7*q**.8+.01*rng.random(),.05+.06*np.sin(np.pi*q),.8*np.sin(k*2.1))
def click(t_,g=1.,lo=190,pan=0.):
    u=T(.16); x=np.sin(2*np.pi*lo*u)*np.exp(-u*38)+.5*flt(rng.normal(size=len(u)),'band',[1500,6000])*np.exp(-u*120)+.35*np.sin(2*np.pi*2300*u)*np.exp(-u*160); add('fx',x,t_,g,pan)
for k in range(46): q=k/46; click(fr(s0+104)+2.3*q+.02*rng.random(),.16*(1-.5*q),150+130*rng.random(),.8*np.sin(k*1.9))   # components seating on their pads
add('fx',noise_sweep(3.,260,7000,.95),fr(s0+90),.7); add('fx',noise_sweep(2.8,4200,260,.2,.8),fr(300)+.1,.5)
def pop(t_,g,f=420,pan=0.): u=T(.14); add('fx',np.sin(2*np.pi*np.cumsum(f+1300*(u/.14))/SR)*np.exp(-u*26),t_,g,pan)
for k,f_ in enumerate((STOPS[0][2]-44,OVER[0]-14,STOPS[1][2]-36,ORB0+34)): add('lead',bell(76+[0,3,5,7][k],1.6),fr(bf(f_)),.20,.2)
for k,f_ in enumerate([d[4] for d in DAYNAMES]): pop(fr(bf(f_)),.20,420+50*k)
for a,b,g in((276,334,.55),(364,410,.45),(538,606,.50),(606,740,.34),(728,840,.62),(836,920,.36),(912,996,.42)): add('fx',noise_sweep(fr(b-a),300,3200,.5,.8),fr(bf(a)),g)
for k in range(60): q=k/60; click(fr(bf(LIFTOFF+80))+2.*q,.10,230-90*q,.8*np.sin(k*2.3))
add('fx',noise_sweep(2.6,2600,240,.3,.8),fr(bf(LIFTOFF+70)),.45)
for i in range(4): add('fx',noise_sweep(.62,500,4200,.55,.9),fr(E0+60*i)+.03,.75); add('fx',RIM,fr(E0+60*i)+.66,.16)
# the illusion: a held breath, then the camera slides off the picture; colour climbs the column with a rising shimmer; the stage lamp clunks on
add('fx',noise_sweep(fr(74),240,3400,.62,.8),fr(G0+MOVE0-4),.62); u=T(fr(INK1-INK0)); add('fx',(np.sin(2*np.pi*np.cumsum(196*2**(1.5*u/u[-1]))/SR)*.6+np.sin(2*np.pi*np.cumsum(294*2**(1.5*u/u[-1]))/SR)*.4)*adsr(len(u),.35,.25),fr(G0+INK0),.075)
for k in range(46): q=k/46; add('fx',RIM[:int(.03*SR)],fr(G0+INK0)+fr(INK1-INK0)*q+.01*rng.random(),.05+.06*np.sin(np.pi*q),.7*np.sin(k*1.9))
click(fr(G0+MOVE0+2),.22,150); click(fr(G0+MOVE0+4),.14,95); add('lead',bell(86,2.8),fr(G0+INK1-2),.24,-.1); add('lead',bell(81,2.4),fr(G0+MOVE0+6),.16,.2)
for a,b,g in((172,REAL0-8,.60),(REAL0+68,GEND,.50)): add('fx',noise_sweep(fr(b-a),260,2600,.5,.7),fr(G0+a),g)   # the orbit
def chain(t_,g,f,pan): u=T(.9); add('fx',(np.sin(2*np.pi*f*u)+.5*np.sin(2*np.pi*f*2.41*u))*np.exp(-u*5)*np.minimum(1,u/.004),t_,g,pan)
s_=SWING; add('fx',noise_sweep(fr(40),180,1500,.55,.8),fr(G0+s_[0]-4),.60); add('fx',noise_sweep(fr(40),1500,180,.45,.8),fr(G0+s_[1]-36),.60); chain(fr(G0+s_[0]+2),.05,310,-.4); chain(fr(G0+s_[1]-32),.05,280,.4)   # the lamp swings aside and back
click(fr(G0+s_[1]-3),.34,120); add('lead',bell(86,2.8),fr(G0+s_[1]-3),.26,-.1); add('lead',bell(93,2.2),fr(G0+s_[1]+1),.12,.2)   # and the shadow locks onto the print
zip_(fr(G0+REAL0),.30); u=T(fr(HOLD+4)); add('fx',hum(len(u)/SR)*adsr(len(u),.1,.15),fr(G0+REAL0+IN-2),.030); zip_(fr(G0+REAL0+IN+HOLD),.34); zip_(fr(G0+REAL0+REALN-BACK),.34); add('lead',bell(81,2.6),fr(G0+REAL0+IN),.20,.1)
add('fx',noise_sweep(1.2,1200,6500,.5,.9),fr(112),.22)
d_=fr(LASER1-LASER0)
for k in range(150): q=k/150; u=T(.045); add('fx',np.sin(2*np.pi*(1700+2600*q)*(1+.02*rng.normal())*u)*np.exp(-u*110),fr(L0+LASER0)+q*d_,.055+.03*q,.7*np.sin(k*1.7))
u=T(d_); add('fx',np.sin(2*np.pi*np.cumsum(180*2**(1.2*u/d_))/SR)*(.5+.5*np.sin(2*np.pi*31*u))*adsr(len(u),.2,.08),fr(L0+LASER0),.05)
add('fx',noise_sweep(fr(SPIN[1]-SPIN[0]),240,1700,.5,.7),fr(L0+SPIN[0]),.46)   # the block turns
n_=int(fr(MELT[1]-MELT[0]+30)*SR); u=np.linspace(0,1,n_)   # the glass melts away: a rubbed wine glass that opens into air
for k,(m_,g_) in enumerate(((81,.5),(88,.4),(93,.3),(100,.18))): f_=hz(m_)*(1+.004*np.sin(2*np.pi*(4.6+.3*k)*u*n_/SR)); add('fx',np.sin(2*np.pi*np.cumsum(f_)/SR)*np.sin(np.pi*u)**1.5*(.75+.25*np.sin(2*np.pi*(1.1+.4*k)*u*n_/SR)),fr(L0+MELT[0]),.055*g_/.5,(-.5,.4,-.2,.6)[k])
add('fx',noise_sweep(fr(WAVE[1]-WAVE[0]+26),500,7500,.70,.8),fr(L0+WAVE[0]-14),.42); add('fx',flt(slot0(.9),'low',5200,1),fr(L0+WAVE[0]+8),.20); add('lead',bell(88,3.),fr(L0+WAVE[0]+4),.22,.1)   # light comes up, the white of the board with it
def knock(t_,g,f,pan,dec=26.,ring=0.):   # a board seating in its slot
    u=T(.5); x=np.sin(2*np.pi*f*u)*np.exp(-u*dec)+.6*np.sin(2*np.pi*f*2.76*u)*np.exp(-u*dec*1.7)+.55*flt(rng.normal(size=len(u)),'band',[900,7000])*np.exp(-u*130)+ring*(np.sin(2*np.pi*1870*u)+.6*np.sin(2*np.pi*3120*u))*np.exp(-u*13); add('fx',x,t_,g,pan)
add('fx',noise_sweep(2.6,2600,300,.30,.8),fr(P0+6),.48)   # back, and back, and it is a board
for i,(a_,f_,pn,rg_) in enumerate(((LAND[0],210,-.5,0.),(LAND[1],330,0.,.16),(LAND[2],260,.5,0.))):
    t_=fr(P0+a_); add('fx',noise_sweep(.5,3800,700,.8,1.),t_-.46,.34); knock(t_,.60,f_,pn,ring=rg_); knock(t_+7/30,.20,f_*1.04,pn,ring=rg_*.5); knock(t_+14/30,.07,f_*1.06,pn)
add('fx',flt(rng.normal(size=(int(.42*SR),2)),'band',[1400,6500],1)*(np.linspace(0,1,int(.42*SR))**1.5)[:,None],fr(P0+CLICK)-.42,.20); knock(fr(P0+CLICK),.55,520,-.45,40.); knock(fr(P0+CLICK)+.045,.42,880,-.4,60.)   # the frame slides down its grooves and snaps in
add('fx',noise_sweep(fr(TURN[1]-TURN[0]),240,1500,.5,.6),fr(P0+TURN[0]),.40); add('fx',noise_sweep(fr(TOLIB[1]-TOLIB[0]+20),300,3600,.78,.8),fr(P0+TOLIB[0]),.50)
add('lead',bell(89,3.),fr(L0+LASER1+2),.30,.1)
# ---- stickers: real tape, real paper (sounds.py). The picture follows the recording: peel.json is its loudness, integrated
def slot(name,a,d,fi=.004,fo=.05,rate=1.):   # a slice of a recording, d seconds long, played at another speed if asked
    x=rec[name][int(a*SR):int((a+d*rate)*SR)]; n=int(len(x)/rate); g=np.arange(n)*rate; x=np.stack([np.interp(g,np.arange(len(x)),x[:,c]) for c in(0,1)],1); e=np.minimum(1,np.minimum(np.arange(n)/(fi*SR),(n-np.arange(n))/(fo*SR))); return x*e[:,None]/(np.abs(x).max()+1e-9)
for k in range(26): q=k/26; pop(fr(S0)+.62*q+.012*rng.random(),.055+.05*np.sin(np.pi*q),620+900*q,.8*np.sin(k*2.2))   # colour runs into the drawing
add('fx',noise_sweep(1.0,700,5200,.4,.9),fr(S0)-.06,.34); add('fx',noise_sweep(2.4,2200,320,.3,.7),fr(S0+8),.40); add('lead',bell(84,2.4),fr(S0+3),.22,.1); add('lead',bell(89,2.4),fr(S0+11),.16,-.2); add('fx',noise_sweep(fr(66),260,2400,.55,.7),fr(S0+82),.42)
x=sounds.peel_take(SR); g=np.linspace(0,len(x)-1,int(fr(PEEL1-PEEL0)*SR)); x=np.stack([np.interp(g,np.arange(len(x)),x[:,c]) for c in(0,1)],1); x=flt(x,'high',170,1); x=x-.45*flt(x,'high',7500,1); x/=np.percentile(np.abs(x),99.8); u=np.linspace(0,1,len(x))[:,None]; add('fx',np.clip(x,-1.15,1.15)*(.62+.38*u),fr(S0+PEEL0),.50,.05)
add('fx',flt(slot('page',.35,1.15,.02,.5,1.12),'low',6500,1),fr(S0+PEEL1)+.02,.34)   # it comes free and flaps as it turns over
# the rest start to tremble: handled paper, rattled faster and louder, over a rising rumble
n_=int((BURST-SHAKE0)/30*SR); t=np.arange(n_)/SR; u=t/t[-1]; grow=u**1.7; loud=np.convolve(np.abs(rec['paper']).mean(1),np.ones(SR//10)/(SR//10),'same')
for k in range(7):
    y=np.zeros((n_,2)); at_=0
    while at_<n_-600: a=int(rng.integers(0,len(loud)-SR)); m_=int(rng.uniform(.09,.26)*SR); m_=min(m_,n_-at_); (loud[a+m_//2]>.012) and y.__setitem__(slice(at_,at_+m_),rec['paper'][a:a+m_]/(np.abs(rec['paper'][a:a+m_]).max()+1e-6)*np.sin(np.pi*np.linspace(0,1,m_))[:,None]**.5); at_+=int(m_*.8) if loud[min(a+m_//2,len(loud)-1)]>.012 else 0
    fl_=.35+.65*np.maximum(0,np.sin(2*np.pi*np.cumsum((8+9*u)*rng.uniform(.8,1.25))/SR+rng.uniform(0,6.3)))**2; add('fx',y*(fl_*grow*np.clip((u-.10*k)/.25,0,1))[:,None],fr(S0+SHAKE0),.30,rng.uniform(-.8,.8))
add('fx',np.sin(2*np.pi*np.cumsum(38+34*u)/SR)*grow*(.6+.4*np.sin(2*np.pi*np.cumsum(8+8*u)/SR)),fr(S0+SHAKE0),.55); add('fx',noise_sweep((BURST-SHAKE0)/30,350,9000,.97,.7),fr(S0+SHAKE0),.42)
for k in range(4): add('drum',CLAP,fr(S0+BURST)-.5+k*.125,.18+.12*k)
# burst, slow motion, gone
b_=fr(S0+BURST); u=T(.5); add('fx',np.tanh(flt(rng.normal(size=(len(u),2)),'band',[120,3500],1)*np.exp(-u*15)[:,None]*2.),b_,.34); add('fx',noise_sweep(1.8,6500,300,.06,1.),b_,.55)
add('fx',slot('crumple',.30,.55,.002,.2,1.05),b_-.01,.85); add('fx',slot('page',.40,1.2,.004,.6,1.25),b_+.02,.75,-.3); add('fx',slot('page',.55,1.0,.004,.6,1.5),b_+.05,.60,.4)
for k in range(16): add('fx',slot('page',rng.uniform(.1,1.0),rng.uniform(.18,.34),.03,.14,rng.uniform(1.1,1.9)),b_+rng.uniform(.05,.95)**1.3,.22,rng.uniform(-.9,.9))   # leaves in the air
add('fx',noise_sweep(1.5,240,700,.5,.7),b_+.35,.50); add('fx',noise_sweep(1.35,300,7000,.93,.8),fr(S0+RETURN)-1.15,.80)   # the breath in: everything flies back
on_=[.60+.0,.72,2.02,2.62,3.98]; pk=np.abs(rec['pages']).mean(1); pk=np.convolve(pk,np.ones(480)/480,'same'); on_=[i/SR for i in range(SR//2,len(pk)-SR,SR//4) if pk[i:i+SR//4].max()>.10]
for k in range(24):   # each one slapped back onto the paper
    a=on_[int(rng.integers(len(on_)))]; i=int(a*SR); i+=int(np.argmax(pk[i:i+SR//4])); add('fx',slot('pages',max(0,i/SR-.012),.10,.002,.06,rng.uniform(.95,1.35)),fr(S0+RETURN+RSTEP*k)-.012,.30,.85*np.sin(k*2.4)); u=T(.09); add('fx',np.sin(2*np.pi*rng.uniform(120,190)*u)*np.exp(-u*45),fr(S0+RETURN+RSTEP*k),.12,.85*np.sin(k*2.4))
u=T(.4); add('fx',np.sin(2*np.pi*(58*u+3*(1-np.exp(-22*u))))*np.exp(-u*11),fr(S0+RETURN+RSTEP*23),.55); u=T(.1); add('fx',flt(rng.normal(size=len(u)),'band',[300,5200])*np.exp(-u*48),fr(S0+RETURN+RSTEP*23),.34)   # the last one home
add('fx',noise_sweep(2.7,240,4200,.93,.8),fr(S0+S_LEN)-2.55,.62)
def ding(t_,g):   # struck metal: inharmonic partials
    u=T(2.6); x=sum(a*np.sin(2*np.pi*f*u*(1+.0006*k))*np.exp(-u*d) for k,(f,a,d) in enumerate(((2093,.5,2.2),(2101,.4,2.3),(3951,.34,3.4),(5588,.26,5.),(7459,.18,7.),(9397,.1,9.)))); add('fx',x*np.minimum(1,u/.001),t_,g,.25)
ding(fr(K0),.30); ding(fr(K0+60),.10); ding(fr(K0+154),.18)
add('fx',noise_sweep(2.4,300,2600,.45,.8),fr(K0+106),.45)
for f_ in(K0+165,K0+193,K0+225): add('fx',noise_sweep(.6,900,6000,.5,.9),fr(f_),.34)
ding(fr(J0+104),.16)
add('fx',noise_sweep(2.6,240,2400,.45,.7),fr(J0+96),.55)
for f_,g_,fq,pn in((112,.40,230,.1),(116,.34,260,-.55),(116,.34,300,.5),(122,.30,285,-.8),(122,.30,240,.8),(134,.40,150,.5),(138,.44,120,0.),(142,.40,140,-.5)): t_=fr(J0+f_); add('fx',noise_sweep(.8,300,1800,.85,.8),t_-.70,.14); knock(t_,g_,fq,pn)   # they glide in as the camera sets off
for a,b,g in((104,176,.40),(168,222,.40),(214,262,.36),(286,376,.62)): add('fx',noise_sweep(fr(b-a),260,3000,.5,.8),fr(J0+a),g)   # past the crystal, the column, the stickers, and out
add('lead',bell(93,2.6),fr(J0+180),.14,.4); add('lead',bell(86,2.6),fr(J0+236),.14,0.); add('lead',bell(89,2.6),fr(J0+272),.14,-.4)
add('fx',noise_sweep(1.8,350,8000,.94,.7),fr(TITLE-16)-1.8,.5); add('fx',noise_sweep(1.2,400,3600,.6,.8),fr(THANKS-14)-.4,.24); add('lead',bell(77,3.2),fr(THANKS+8),.22,.1); add('lead',bell(84,3.2),fr(THANKS+28),.18,-.2)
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
dk=duck[:,None]; q_=lambda v,a:1-a+a*v
mix=L('kick')*q_(dk,1.)*.72+L('drum')*q_(dk,1.)*1.0+L('bass')*q_(dk,.8)*sc(.85)*.50+L('pad')*q_(dk,.35)*sc(.6)*.74+(pl+echo(pl)*.75)*q_(dk,.8)*sc(.35)*1.0+(ld+echo(ld)*.8)*sc(.2)*.88+fx*.80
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
