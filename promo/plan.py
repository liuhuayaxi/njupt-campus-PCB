"""timeline shared by shots.py, comp.py, music.py and footage.py (30 fps)"""
import math
# film segments: (shot, first frame, last frame + 1). B is one continuous take; its first LOCK frames overlap the aerial M6
LOCK=108; B_LEN=1128; S_LEN=480
SEG=[('M1',0,120),('M6',120,300),('B',300,1320),('E',1320,1560),('F',1560,1605),('G1',1605,1680),('G2',1680,1740),('G3',1740,1800),('G4',1800,1860),('L',1860,2040),('P',2040,2280),('S',2280,2760),('K1',2760,2880),('K2',2880,3060),('J',3060,3840)]
TOTAL=3840; TITLE=3724
B0=300-LOCK    # film frame = B0 + frame of shot B
# the signal stops at four places. start frame in shot B, frames of real footage, clip name, map pixel the signal waits at
STOPS=[('南大门','R_gate',190,84,(718,1650)),('教学楼','R_teach',330,82,(718,1330)),('图书馆','R_lib',466,84,(786,1212)),('战邮广场','R_totem',616,72,(866,862))]
IN,HOLD,OUT,BACK=13,24,12,14
def ease(x,p=3.): x=max(0.,min(1.,x)); return x**p/(x**p+(1-x)**p)
def wipe(i,n):
    """i: frame since the stop began -> (left edge of real, right edge of real) as fractions of the width"""
    a=.47*ease(i/IN,2.) if i<IN else .47+.06*(i-IN)/HOLD if i<IN+HOLD else .53+.50*ease((i-IN-HOLD)/OUT,2.)
    b=1.06*ease((i-(n-BACK))/BACK,2.) if i>=n-BACK else 0.
    return b-.02,a-.0 if i<IN+HOLD+OUT else 1.03
# the crest sticker: how far the peel front has run, 0..1, with the little stick-slip jerks of real adhesive
PEEL0,PEEL1=104,222; BURST=386
def peel(f,a=PEEL0,b=PEEL1,jerk=1.):
    x=max(0.,min(1.,(f-a)/(b-a))); y=.30*x+.70*x**2.1; s=y*26; k=math.floor(s); u=s-k; return min(1.,(k+(1-jerk*.75)*u+jerk*.75*(u**3))/26) if y<1 else 1.
