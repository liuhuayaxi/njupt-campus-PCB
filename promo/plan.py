"""timeline shared by shots.py, comp.py, music.py and footage.py (30 fps)"""
import math
# film segments: (shot, first frame, last frame + 1). B is one continuous take; its first LOCK frames overlap the aerial M6
LOCK=108; B_LEN=1128; S_LEN=480
SEG=[('M1',0,120),('M6',120,300),('B',300,1320),('E',1320,1560),('F',1560,1605),('G',1605,1860),('L',1860,2280),('S',2280,2760),('K',2760,3060),('J',3060,3840)]
RENDER=dict(B=1128,E=240,G=345,L=425,S=494,K=316,J=660)   # frames rendered per shot; anything past the segment overlaps the next one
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
PEEL0,PEEL1=104,222; SHAKE0,BURST=236,300
def peel(f,a=PEEL0,b=PEEL1,jerk=1.):
    x=max(0.,min(1.,(f-a)/(b-a))); y=.30*x+.70*x**2.1; s=y*26; k=math.floor(s); u=s-k; return min(1.,(k+(1-jerk*.75)*u+jerk*.75*(u**3))/26) if y<1 else 1.

# ---- crystal: the laser climbs layer by layer; above it the stone totem is still there, below it the engraving
LASER0,LASER1=4,88; CUBE_X=-36.; LIFT=-5+5/1.517   # where the axis of the engraving appears to be, seen through the front face (n=1.517)
def laser_z(f): return 1.0+8.02*max(0.,min(1.,(f-LASER0)/(LASER1-LASER0)))**.96
def crystal_cam(f):
    """camera relative to the cube (10 units = 100 mm): position, target, lens"""
    a=math.radians(-9+7*f/96. if f<=96 else -2+34*ease((f-96)/86,1.6)); d=31.5-1.0*ease(f/90,1.3)+7.5*ease((f-88)/70,1.5); return (d*math.sin(a),-d*math.cos(a),6.3+5.2*ease((f-90)/80,1.6)),(0.,0.,5.0-.25*ease((f-90)/80)),58.
# ---- the sticker sheet sweeps past the lens at the end of L and settles at the start of S. offset in camera space at frame f (0 = first frame of S)
def sheet_in(f):
    x=1.2-1.05*f if f<=0 else (1.2-6.3*(1-math.exp(-f/6.)))*(1-ease((f-4)/54,1.5))
    D=15*(70/15)**ease(f/66,1.45) if f>0 else 15.; return x,-.6*(1-ease(f/50,1.5)),D,-16*(1-ease((f+10)/70,1.4))
