"""the score, written out note by note and played by recorded instruments: python score.py OUTDIR

Bars of two seconds in 6/8 (72 of them), so every cut of the film falls on a bar or close to one. One tune: over the first aerial the piano asks it and
leaves it hanging; it walks through the night campus, opens out by day, returns with everybody when the stickers fly and when the family comes together,
and only over the last names does it come home.

Needs FluidSynth and the MuseScore General sound font (MIT; its string sections are the VSCO 2 Community Edition recordings, CC0) in $SF2, and the
Salamander Grand Piano by Alexander Holm (CC BY 3.0) as NOTEvLAYER.ogg in $PIANO. Neither is part of this repository."""
import os,sys,subprocess,glob,re,numpy as np
from concurrent.futures import ThreadPoolExecutor
SR=48000; BAR=2.; E8=BAR/6; BARS=72; SF2=os.environ.get('SF2','/usr/share/sounds/sf2/MuseScore_General_Full.sf2'); PIANO=os.environ.get('PIANO','piano')
rng=np.random.default_rng(11)
# ---- harmony: bar -> bass note, chord tones as pitch classes (0 = C)
D,E,Fs,G,A,B,Cs=2,4,6,7,9,11,1; Bb=10
C={'D':(38,[D,Fs,A]),'Dadd9':(38,[D,E,Fs,A]),'D/F#':(42,[D,Fs,A]),'Dmaj7/F#':(42,[Cs,D,Fs,A]),'A/C#':(37,[A,Cs,E]),'Bm':(35,[B,D,Fs]),'Bm7':(35,[A,B,D,Fs]),'Bm9':(35,[A,Cs,D,Fs]),
   'G':(43,[G,B,D]),'Gmaj7':(43,[Fs,G,B,D]),'Gm6':(43,[G,Bb,D,E]),'Em7':(40,[E,G,B,D]),'Em9':(40,[Fs,G,B,D]),'F#m7':(42,[Fs,A,Cs,E]),'Asus':(45,[A,D,E]),'A':(45,[A,Cs,E]),'A7sus':(45,[G,A,D,E]),'G/A':(45,[G,A,B,D]),'G/D':(38,[G,B,D]),'A/D':(38,[A,Cs,E]),'D5':(38,[D,A])}
H='D5 A/C# Bm9 Gmaj7 Asus>A | D A/C# Bm7 F#m7 G D/F# Em9 Asus>A Bm G Em7 A7sus>A | D A/C# Bm7 Gmaj7 D/F# Em7 G/A>A D Bm7 G A | Bm9 Gmaj7 Em9 Em7 F#m7 G D/F# G/A | Dadd9 D/F# G Gm6 D/F# Bm9 Em9 A7sus | D G/D A/D Bm G | D Bm7 G Em7 A | D A/C# Bm7 Gmaj7 D/F# Em7 A7sus>A | D A/C# Bm7 Gmaj7 D/F# Em7>A | D Bm9 Gmaj7 A7sus D'.replace('|','').split()
assert len(H)==BARS,len(H)
def at(b,p=0.): q=H[b].split('>'); return C[q[-1] if p>=3 else q[0]]
# ---- the tune, bar by bar: (eighth, length in eighths, note)
T=[[(0,2,69),(2,1,74),(3,2,76),(5,1,78)],[(0,3,76),(3,2,73),(5,1,69)],[(0,2,71),(2,1,74),(3,3,81)],[(0,1,79),(1,2,78),(3,3,74)],
   [(0,2,69),(2,1,74),(3,2,76),(5,1,78)],[(0,3,79),(3,1,78),(4,2,76)],[(0,2,74),(2,1,71),(3,2,73),(5,1,76)],[(0,6,74)]]
up=lambda L,n:[(p,d,k+n) for p,d,k in L]
S={}   # stem -> list of (time in s, length in s, note, velocity 0..1)
CCS={}  # stem -> list of (time, value 0..1): how hard it is played, moment by moment
def rub(t): return t+.022*np.sin(np.pi*t/2.)*(1 if 4<t<134 else 1.6)   # it leans a little inside the bar and is on time where the bar begins
EARLY=dict(vn=.10,v2=.10,vn2=.20,va=.20,vc=.20,cb=.18,solo=.16,hn=.12,fl=.03,vnt=.10,vat=.12,vct=.10,cbz=.03,vaz=.04)   # a bow needs time to make a string speak: players start before the beat
def put(st,b,L,v=.6,leg=1.02,late=0.,arc=True):
    """one bar for one player: the line breathes (louder towards its middle and its highest note), nobody is exactly on the grid"""
    if not L: return
    top=max(k for _,_,k in L)
    for p,d,k in L:
        x=(p/6-.45); sh=(1-.35*x*x*2+.05*(k==top)) if arc else 1.; t=rub(b*BAR+p*E8)+late-EARLY.get(st,0.)+rng.normal(0,.007); S.setdefault(st,[]).append((max(0.,t),max(.08,d*E8*leg),k,float(np.clip(v*sh*(1+rng.normal(0,.035)),.05,1))))
def swell(st,pts): CCS.setdefault(st,[]).extend(pts)
def near(pcs,ref,lo,hi):   # the chord tone closest to where the voice was
    c=[k for k in range(lo,hi+1) if k%12 in pcs] or [k for k in range(lo-8,hi+9) if k%12 in pcs]; return min(c,key=lambda k:(abs(k-ref),k))
# ---- string pads: four real parts that move as little as they can
PADS=[]
def strings(b0,b1,v,parts=('vn2','va','vc','cb')): PADS.append((b0,b1,v,parts))
def pads():
    tunes=[(t,d,k) for st in('vn','v2','fl','cl','hn','solo','pno','ce') for t,d,k,_ in S.get(st,[]) if k>=55 and (d>.6 or st in('vn','solo','hn'))]
    for b0,b1,v,parts in sorted(PADS,key=lambda q:q[0]):
        ref=dict(vn2=69,va=64,vc=54); prev={}
        for b in range(b0,b1):
            halves=[(0,6)] if '>' not in H[b] else [(0,3),(3,3)]
            for p0,n in halves:
                bass,pcs=at(b,p0); used=[]; t0=b*BAR+p0*E8; near_=[k for t,d,k in tunes if t<t0+n*E8-.12 and t+d>t0+.12]
                for q in parts:
                    if q=='cb': k=bass
                    elif q=='vc': k=bass+12 if bass<43 else bass
                    else:
                        lo,hi=dict(vn2=(62,76),va=(55,69))[q]; c=[k for k in range(lo,hi+1) if k%12 in pcs and k%12 not in used and not any(abs(k-m) in(1,13) for m in near_)] or [k for k in range(lo,hi+1) if k%12 in pcs]; k=min(c,key=lambda k:(abs(k-ref[q]),k)); used.append(k%12); ref[q]=k
                    if prev.get(q)==k: t,d,m,vv=S[q].pop(); S[q].append((t,d+n*E8,m,vv))   # a common tone is held over, not struck again
                    else: put(q,b,[(p0,n,k)],v*(.9 if q=='cb' else 1.),1.06,arc=False)
                    prev[q]=k
# ---- piano hands
def left(b,style,v):
    bass,pcs=at(b); p2=at(b,3)[1]; f=near([x for x in pcs if x in((bass+7)%12,(bass+8)%12,(bass+3)%12)] or pcs,bass+7,bass+3,bass+9); m=[near(pcs if '>' not in H[b] else [x for x in pcs if x in p2],57,54,60),near(p2,62,60,66)]; m[1]=m[1] if m[1]!=m[0] else near(p2,66,64,69)
    if style=='bare': put('pno',b,[(0,6,bass),(0,6,f)],v,1.4)
    elif style=='low': put('pno',b,[(0,6,bass-12 if bass>=40 else bass),(1,5,f),(3,3,m[0])],v,1.2)
    elif style=='sway': put('pno',b,[(0,3,bass),(1,2,f),(2,1,m[0]),(3,3,bass+12 if bass<43 else bass),(4,2,m[0]),(5,1,m[1])],v,1.15)
    elif style=='open': put('pno',b,[(0,3,bass),(1,5,f),(2,4,m[0]),(4,2,m[1])],v,1.2)
def harp(b,v,lo=50,hi=88,per=2,down=False):
    n=6*per; L=[]; last=None
    for j in range(n):
        p=j/per; x=j/(n-1); x=1-x if down else x; ref=lo+(hi-lo)*x; k=near(at(b,p)[1],ref,int(ref)-7,int(ref)+7); k=k if k!=last else near([q for q in at(b,p)[1] if q!=k%12],ref,int(ref)-7,int(ref)+7); last=k; L.append((p,min(2.5,6.3-p),k))
    put('hp',b,L,v)
def walk(b,v):   # plucked: low string on one, answer off the beat
    bass,pcs=at(b); a,c=near(pcs,59,55,63),near(pcs,64,61,69); put('cbz',b,[(0,1,bass)],v); put('vcz',b,[(3,1,near(pcs,bass+7,bass+4,bass+12))],v*.8); put('vaz',b,[(2,1,a),(5,1,a)],v*.62); put('vnz',b,[(2,1,c),(5,1,c)],v*.55)

# ==== 0-4 the question, and the golden lines
put('pno',0,T[0],.44,1.5); left(0,'bare',.32); put('pno',1,[(0,2,76),(2,1,78),(3,3,83)],.46,1.6); left(1,'bare',.30)
put('pno',2,[(1,2,85),(3,3,83)],.28,2.); left(2,'low',.30); put('pno',3,[(2,2,81),(4,2,78)],.26,2.); left(3,'low',.32); left(4,'low',.38)
strings(2,5,.5,('va','vc','cb')); put('vn',3,[(0,6,78)],.4); put('vn',4,[(0,3,76),(3,3,73)],.5)
harp(3,.34,43,86,2); harp(4,.42,45,88,2)
# ==== 5-9 through the gate, past the teaching blocks: plucked strings, the tune low in the piano
for b in range(5,10): walk(b,.50 if b in(6,7) else .58)
for b,L in zip(range(5,10),(up(T[0],-12),up(T[1],-12),up(T[2],-12),[(0,2,64),(2,1,66),(3,3,61)],[(0,2,59),(2,1,62),(3,2,64),(5,1,66)])): put('pno',b,L,.50,1.12)
strings(7,10,.42,('va','vc')); put('cl',8,[(0,3,69),(3,3,64)],.42); put('cl',9,[(0,3,67),(3,2,71),(5,1,73)],.48)
# ==== 10-12 the library
for b,i in((10,4),(11,5)): put('vn',b,T[i],.62); put('pno',b,up(T[i],12),.34,1.2); left(b,'open',.42)
put('vn',12,[(0,2,74),(2,1,76),(3,3,73)],.60); left(12,'open',.40); strings(10,13,.56); harp(10,.36,54,90,2); put('hn',11,[(0,6,59)],.4); put('hn',12,[(0,3,62),(3,3,64)],.42)
# ==== 13-16 round the square, night into day: the cello sings
for b,L in zip(range(13,17),([(0,3,59),(3,2,62),(5,1,61)],[(0,3,59),(3,3,55)],[(0,2,52),(2,1,55),(3,2,59),(5,1,62)],[(0,3,62),(3,3,61)])): put('solo',b,L,.66,1.06)
for b in range(13,17): left(b,'sway',.30+.05*(b-13))
strings(13,17,.32); put('hn',15,[(0,6,59)],.42); put('hn',16,[(0,3,64),(3,3,64)],.55); put('vn',15,[(0,6,71)],.42); put('vn',16,[(0,3,74),(3,1,73),(4,1,74),(5,1,76)],.62)
# ==== 17-23 daylight: everybody
def tutti(b,i,v,oct_=0):
    put('vn',b,up(T[i],oct_),v); put('v2',b,up(T[i],oct_-12),v*.85); put('pno',b,up(T[i],12 if not oct_ else 0),v*.62,1.15); left(b,'sway',v*.62)
for b,i in zip(range(17,24),range(7)): tutti(b,i,.70+.02*(b-17))
strings(17,24,.60,('va','vc','cb'))
for b in range(17,24): put('cbz',b,[(0,1,at(b)[0]),(3,1,at(b)[0])],.45)
for b,L in zip(range(17,24),([(0,6,62)],[(0,6,64)],[(0,3,66),(3,3,62)],[(0,6,62)],[(0,6,62)],[(0,3,64),(3,3,67)],[(0,3,62),(3,3,64)])): put('hn',b,L,.52)
harp(17,.42,50,88,2); harp(20,.36,55,91,2); harp(23,.40,45,88,2)
# ==== 24-27 four boards turn over, one to a bar
for b,L in zip(range(24,28),([(1,1,81),(2,1,83),(3,3,78)],[(1,1,78),(2,1,81),(3,3,74)],[(1,1,74),(2,1,76),(3,3,71)],[(1,1,73),(2,1,76),(3,3,81)])):
    walk(b,.62); put('fl',b,L,.50,.95); put('ce',b,[(0,2,up(L,0)[-1][2]+12)]+[(p,1,k+12) for p,_,k in L[:2]],.36); left(b,'bare',.34)
strings(24,28,.40,('vn2','va','vc'))
# ==== 28-30 the board and its shadow: cello and a few notes of piano
for b,L in zip((28,29,30),([(0,3,54),(3,3,61)],[(0,3,59),(3,2,57),(5,1,54)],[(0,4,55),(4,2,52)])): put('solo',b,L,.58,1.08)
for b,L in zip((28,29,30),([(2,4,78)],[(2,2,79),(4,2,74)],[(2,1,78),(3,3,79)])): put('pno',b,L,.30,1.8); left(b,'low',.30)
strings(28,31,.34,('va','vc','cb')); put('vn',30,[(0,6,83)],.30)
# ==== 31-35 round the column, climbing; the real one in the sun
for b in(31,32,33):
    bass,pcs=at(b); a=near(pcs,55,52,60); c=near(pcs,59,57,64); put('vcf',b,[(p,.8,k) for p,k in zip(range(6),(bass+12 if bass<43 else bass,a,c,a,c,a))],.42+.08*(b-31),.9); left(b,'sway',.36+.05*(b-31))
put('va',31,[(0,3,64),(3,3,67)],.55); put('vn',32,[(0,3,69),(3,3,73)],.60); put('v2',32,[(0,6,61)],.5); put('vn',33,[(0,2,71),(2,4,74)],.72); put('v2',33,[(0,6,62)],.6); strings(31,34,.46,('cb',))
put('vn',34,[(0,3,78),(3,3,81)],.76); put('hn',33,[(2,4,62)],.55); put('hn',34,[(0,3,66),(3,3,69)],.62); put('hn',35,[(0,3,67),(3,3,64)],.50); put('vn',35,[(0,3,79),(3,2,78),(5,1,76)],.62); strings(34,36,.58,('vn2','va','vc','cb')); left(34,'sway',.46); left(35,'open',.40); harp(34,.40,54,90,2)
# ==== 36-43 the crystal
for b in range(36,44):
    bass,pcs=at(b); ks=[k for k in range(74,99) if k%12 in pcs]; i=b%2; put('ce',b,[(p,min(2,6-p),ks[q%len(ks)]) for p,q in zip(range(6),((0,2,4,5,4,2),(1,3,5,4,3,1))[i])],.30 if b<38 else .26); left(b,'bare' if b<38 else 'open',.30)
strings(36,44,.36,('vn2','va','vc')); harp(36,.30,62,98,2); put('vn',36,[(0,6,86)],.26); put('vn',37,[(0,6,81)],.28)
for b,L in zip(range(38,44),([(0,3,83),(3,3,81)],[(0,3,82),(3,3,79)],[(0,4,81),(4,2,78)],[(0,3,78),(3,3,74)],[(0,2,76),(2,1,78),(3,3,79)],[(0,3,76),(3,3,74)])): put('fl',b,L,.52,1.02)
put('pno',40,[(1,2,86),(3,3,90)],.26,1.8); put('pno',42,[(1,2,83),(3,3,86)],.26,1.8); put('solo',42,[(0,6,55)],.42); put('solo',43,[(0,6,57)],.42)
# ==== 44-48 the stands: light on its feet
for b,L in zip(range(44,49),([(0,1,74),(2,1,78),(3,1,81),(5,1,78)],[(0,1,79),(2,1,83),(3,2,79)],[(0,1,76),(2,1,81),(3,1,85),(5,1,81)],[(0,1,78),(2,1,83),(3,2,78)],[(0,1,79),(1,1,78),(2,1,76),(3,3,74)])):
    walk(b,.62); put('vnz',b,L,.58); put('mb',b,up(L,-12),.42)
for b,L in zip((45,46,47,48),([(3,3,71)],[(0,3,69),(3,3,73)],[(0,6,74)],[(0,3,71),(3,3,69)])): put('cl',b,L,.46)
strings(46,49,.36,('va','vc'))
# ==== 49-53 the sheet; the peel; they begin to tremble
put('cl',49,T[0],.52); put('cl',50,[(0,3,78),(3,3,74)],.50); walk(49,.50); walk(50,.44); left(49,'open',.34); left(50,'open',.32); strings(49,51,.36,('va','vc'))
put('pno',51,[(1,5,79)],.26,1.6); put('pno',52,[(1,5,76)],.24,1.6); strings(51,53,.26,('vc',))
put('vnt',53,[(0,2,69),(2,2,73),(4,2,76)],.55,1.04); put('vat',53,[(0,3,61),(3,3,64)],.55,1.04); put('vct',53,[(0,6,45)],.55); put('hn',53,[(3,3,64)],.55)
# ==== 54-59 burst; and the medal
for b,i in((54,0),(55,1),(56,2)): tutti(b,i,.86,12); put('hn',b,([(0,3,62),(3,3,66)],[(0,3,64),(3,3,69)],[(0,3,66),(3,3,62)])[i],.68)
strings(54,57,.72,('va','vc','cb')); harp(54,.50,50,94,3); harp(56,.42,59,95,2,True)
put('vn',57,T[3],.66); strings(57,61,.54,('vn2','va','vc','cb')); left(57,'open',.42); left(58,'open',.40); left(59,'open',.42); left(60,'sway',.46)
put('hn',57,[(0,6,62)],.5); put('hn',58,[(0,3,66),(3,3,69)],.62); put('hn',59,[(0,3,71),(3,3,67)],.62); put('vn',58,[(0,6,78)],.45); put('vn',59,[(0,6,79)],.48); put('vn',60,[(0,3,69),(3,1,71),(4,1,73),(5,1,76)],.66); put('hn',60,[(0,6,64)],.55); put('ce',58,[(1,2,90),(3,3,93)],.30)
# ==== 61-66 the family: the tune once more, with everybody
for b,i in zip(range(61,66),range(5)): tutti(b,i,.88+.015*(b-61))
put('vn',66,[(0,2,79),(2,1,78),(3,2,76),(5,1,73)],.92); put('v2',66,[(0,2,67),(2,1,66),(3,2,64),(5,1,61)],.70); put('pno',66,[(0,2,91),(2,1,90),(3,2,88),(5,1,85)],.5); left(66,'sway',.52)
strings(61,67,.80,('va','vc','cb')); harp(61,.46,50,88,2); harp(64,.42,55,91,2)
for b,L in zip(range(61,67),([(0,3,62),(3,3,66)],[(0,6,64)],[(0,3,66),(3,3,69)],[(0,3,71),(3,3,67)],[(0,3,69),(3,3,66)],[(0,3,67),(3,3,64)])): put('hn',b,L,.74)
for b in range(61,67): put('cbz',b,[(0,1,at(b)[0]),(3,1,at(b)[0])],.50)
# ==== 67-71 the name; the thanks; the tune comes home
put('vn',67,[(0,6,74)],.62,1.5); strings(67,69,.50,('vn2','va','vc','cb')); left(67,'low',.46); put('pno',67,[(1,1,78),(2,1,81),(3,3,86)],.36,1.8); put('hn',67,[(0,6,66)],.45); harp(67,.38,50,90,2)
left(68,'low',.32); put('pno',68,T[0],.40,1.4); left(69,'low',.32); put('pno',69,[(0,3,78),(3,2,76),(5,1,74)],.38,1.4); strings(69,71,.30,('va','vc')); left(70,'low',.30); put('pno',70,[(0,2,71),(2,1,74),(3,3,76)],.36,1.4)
put('pno',71,[(0,6,38),(.04,6,50),(.08,6,57),(.12,6,62),(.18,6,74)],.34,3.,arc=False); put('pno',71,[(2.4,4,86)],.18,3.); put('vc',71,[(0,5,50)],.26); put('va',71,[(0,5,57)],.24); put('solo',70,[(3,3,55)],.34); put('solo',71,[(0,5,54)],.36)
# ==== drums of an orchestra, sparingly
tim=lambda b,L,v:put('tim',b,L,v,1.,arc=False)
roll=lambda b,k,v0,v1,p0=0.:[tim(b,[(p0+j*(6-p0)/22,.4,k)],v0+(v1-v0)*(j/22)**1.6) for j in range(22)]
roll(4,45,.08,.34); tim(5,[(0,3,38)],.36); roll(16,45,.12,.55); tim(17,[(0,3,38)],.60); tim(21,[(0,2,42)],.40); tim(23,[(3,1,45),(5,1,45)],.42); tim(24,[(0,2,38)],.42); roll(33,43,.10,.42,2.); tim(34,[(0,3,42)],.50); [tim(53,[(p,1.6,k)],v) for p,v,k in((0,.30,45),(2,.32,45),(4,.36,45))]; roll(53,45,.05,.30); tim(54,[(0,3,38)],.80); tim(56,[(0,2,47),(3,2,42)],.45); tim(58,[(0,3,42)],.36); roll(60,45,.12,.62); tim(61,[(0,3,38)],.70); tim(64,[(0,2,43)],.46); tim(66,[(3,1,45),(5,1,45)],.52); tim(67,[(0,4,38)],.58)
cym=lambda b,p,k,v:put('per',b,[(p,6,k)],v,1.,arc=False)
cym(17,0,49,.34); cym(54,0,49,.52); cym(61,0,49,.42); cym(67,0,49,.26)
for b in(24,25,26,27): cym(b,0,81,.30)
cym(57,0,81,.42); cym(59,3.4,81,.30)   # the coin: a real triangle
put('ce',10,[(1.8,3,86),(2.1,3,90)],.34)   # the two halves of the rainbow meet

pads()
# ---- who plays: bank and preset, where they sit (-1 left .. 1 right), loudness when they play (dB), how much hall
WHO=dict(vn=(21,48,-.45,-19.5,.34),v2=(26,48,-.28,-22.5,.34),vn2=(26,49,-.25,-25.,.34),va=(31,49,.20,-25.,.34),vc=(41,49,.42,-24.,.30),cb=(51,49,.55,-25.,.26),solo=(17,42,.16,-17.5,.28),
  vnz=(20,45,-.35,-22.5,.30),vaz=(30,45,.18,-21.5,.30),vcz=(40,45,.38,-21.,.28),cbz=(50,45,.48,-19.5,.24),vcf=(41,48,.34,-26.,.26),vnt=(21,44,-.35,-22.,.34),vat=(31,44,.20,-24.,.34),vct=(41,44,.38,-23.,.30),
  hp=(0,46,-.55,-24.,.34),ce=(0,8,.30,-28.,.40),fl=(17,73,-.12,-25.,.36),cl=(17,71,.12,-25.,.34),hn=(17,60,.30,-23.5,.40),mb=(0,12,.25,-27.,.30),tim=(0,47,.10,-24.,.40),per=(128,48,-.05,-29.,.36))
def fluid(st,tmp):
    """one part through FluidSynth, dry. Bowed and blown parts get a hand on the volume: every note swells and relaxes"""
    import mido
    bank,prog,*_=WHO[st]; ch=9 if bank==128 else 0; TPB=960; tk=lambda t:int(round(t*TPB*2)); ev=[]; notes=sorted(S[st]); bowed=bank in(17,21,26,31,41,51)
    for t,d,k,v in notes: ev+=[(tk(t),1,mido.Message('note_on',channel=ch,note=int(k),velocity=int(np.clip((v**.9)*118+6,8,122)))),(tk(t+d),0,mido.Message('note_off',channel=ch,note=int(k),velocity=40))]
    if bowed:
        for t,d,k,v in notes:
            n=max(2,int(d/.06)); short=st in('vcf',)
            for j in range(n):
                u=j/(n-1); s=1. if short else .80+.20*np.sin(np.pi*min(1.,u*1.15)**.8)-.10*max(0,u-.8)/.2*(d>1.); s*=1+.02*np.sin(2*np.pi*t*.37); ev.append((tk(t+u*d*.98),2,mido.Message('control_change',channel=ch,control=2,value=int(np.clip((.16+.84*v)*s*127,6,127)))))
    ev.sort(key=lambda e:(e[0],e[1])); m=mido.MidiFile(ticks_per_beat=TPB); tr=mido.MidiTrack(); m.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo',tempo=500000))
    if bank!=128: tr.append(mido.Message('control_change',channel=ch,control=0,value=bank))
    tr.append(mido.Message('program_change',channel=ch,program=prog)); last=0
    for t,_,x in ev: tr.append(x.copy(time=t-last)); last=t
    tr.append(mido.MetaMessage('end_of_track',time=TPB*8)); p=os.path.join(tmp,st); m.save(p+'.mid')
    subprocess.run(['fluidsynth','-ni','-q','-g','0.5','-R','0','-C','0','-r',str(SR),'-o','synth.midi-bank-select=gs','-o','synth.dynamic-sample-loading=1','-O','float','-T','wav','-F',p+'.wav',SF2,p+'.mid'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    import soundfile as sf
    return sf.read(p+'.wav',dtype='float32',always_2d=True)[0]
_pc={}
def pianos():
    """the Salamander grand: a recording every minor third in several strengths; the pedal goes down with every bar"""
    import soundfile as sf
    from scipy.signal import resample_poly
    from fractions import Fraction
    names=dict(C=0); names.update({'D#':3,'F#':6,'A':9}); F={}
    for f in glob.glob(os.path.join(PIANO,'**','*.ogg'),recursive=True):
        m=re.match(r'([A-G]#?)(\d)v(\d+)\.ogg$',os.path.basename(f))
        if m and m[1] in names: F.setdefault(int(m[3]),{})[12*(int(m[2])+1)+names[m[1]]]=f
    lay=sorted(F); out=np.zeros((int((BARS*BAR+8)*SR),2),np.float32); fade=np.exp(-np.arange(int(.9*SR))/(.17*SR))
    def smp(l,k):
        r=min(F[l],key=lambda q:(abs(q-k),q)); key=(l,k)
        if key not in _pc:
            x,sr=sf.read(F[l][r],dtype='float32',always_2d=True); x=x if x.shape[1]==2 else np.repeat(x,2,1); q=Fraction(2**((r-k)/12)*SR/sr).limit_denominator(400); x=resample_poly(x,q.numerator,q.denominator,axis=0) if q!=1 else x
            a=np.abs(x).max(1); on=int(np.argmax(a>.02*a.max())); _pc[key]=x[max(0,on-int(.004*SR)):]
        return _pc[key]
    for t,d,k,v in sorted(S['pno']):
        w=np.interp(v,[.12,.26,.42,.58,.75],lay[:5]) if len(lay)>=5 else lay[0]; hi=min((l for l in lay if l>=w),default=lay[-1]); x=smp(hi,int(k)); g=.16+1.05*v**1.35; ref=np.abs(x[:int(.4*SR)]).max(); g=g/(ref+1e-6)*.5
        end=np.ceil((t+.05)/BAR)*BAR if t%BAR<BAR-.05 else (np.floor(t/BAR)+2)*BAR; stop=(end+.05 if k<62 else min(max(t+d,end if k<72 else t+d),end+.22)) if t<142 else t+d   # the pedal keeps the low notes until the harmony changes, and no longer
        n=min(len(x),int((stop-t)*SR)+len(fade)); y=x[:n].copy(); m=n-len(fade); y[max(0,m):]*=fade[-(n-max(0,m)):][:,None] if m<0 else fade[:n-m][:,None]; pan=np.clip((k-64)/60,-.45,.45); i=int(t*SR); y*=np.array([1-max(0,pan)*.5,1+min(0,pan)*.5],np.float32)*g; out[i:i+n]+=y[:len(out)-i]
    return out
def hall(x,seed=3,rt=2.3,pre=.022):
    """a mid-sized hall: a handful of early reflections, then a tail whose treble dies first"""
    from scipy.signal import fftconvolve,butter,sosfilt
    g=np.random.default_rng(seed); n=int(rt*1.25*SR); t=np.arange(n)/SR; ir=np.zeros((n,2))
    for lo,hi,r in((120,500,1.10),(500,1500,1.),(1500,4000,.72),(4000,9000,.42)): b=sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),g.normal(size=(n,2)),axis=0); ir+=b/np.sqrt((b**2).mean())*np.exp(-6.9*t/(rt*r))[:,None]*(1. if lo<1500 else .7)
    ir*=np.minimum(1,t/.030)[:,None]; ir/=np.sqrt((ir**2).sum(0));
    for k in range(9): i=int((pre+.006+.052*g.random())*SR); ir[i,g.integers(0,2)]+=.22*g.choice([-1,1])*np.exp(-k*.12)
    p=int(pre*SR); return np.stack([np.r_[np.zeros(p),fftconvolve(x[:,c],ir[:,c])[:len(x)-p]] for c in(0,1)],1)
def play(tmp,only=None):
    """-> dict of stems, each with its place and level, dry, and the sum of what goes to the hall"""
    os.makedirs(tmp,exist_ok=True); N=int(BARS*BAR*SR)+4*SR; st=[s for s in S if s in WHO and (only is None or s in only)]; R={}
    with ThreadPoolExecutor(4) as ex:
        for s,x in zip(st,ex.map(lambda s:fluid(s,tmp),st)):
            y=np.zeros((N,2),np.float32); y[:min(N,len(x))]=x[:N]; R[s]=y
    if only is None or 'pno' in only: y=pianos(); R['pno']=np.r_[y,np.zeros((max(0,N-len(y)),2),np.float32)][:N]
    wet=np.zeros((N,2),np.float32); out={}
    for s,y in R.items():
        pan,db,w=(WHO[s][2:] if s in WHO else (0.,-19.,.20)); e=(y**2).mean(1); h=SR//5; f=np.sqrt(np.add.reduceat(e,np.arange(0,len(e),h))/h); lv=np.sqrt(np.mean(np.sort(f[f>f.max()*.05])[-max(4,len(f[f>f.max()*.05])//2):]**2)); y=y*(10**(db/20)/lv)
        if s!='pno': m=y.mean(1); wd=.45; y=np.stack([(m*(1-wd)+y[:,0]*wd)*np.sqrt(.5*(1-pan)),(m*(1-wd)+y[:,1]*wd)*np.sqrt(.5*(1+pan))],1)*1.41
        out[s]=y.astype(np.float32); wet+=(y*w).astype(np.float32)
    out['hall']=(hall(wet)*.42).astype(np.float32); return out
if __name__=='__main__':
    import soundfile as sf
    d=sys.argv[1]; R=play(os.path.join(d,'parts')); x=sum(R.values()); print('parts',len(R),'notes',sum(map(len,S.values())),'peak',float(np.abs(x).max()))
    for s,y in R.items(): print('%-5s peak %6.1f dB'%(s,20*np.log10(np.abs(y).max()+1e-9)))
    sf.write(os.path.join(d,'score.wav'),x/max(1.,np.abs(x).max()*1.02),SR,subtype='PCM_24')
