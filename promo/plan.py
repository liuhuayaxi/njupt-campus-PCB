"""timeline shared by shots.py, comp.py, music.py and footage.py (30 fps)"""
import math,json,os
# film segments: (shot, first frame, last frame + 1). B is one continuous take; its first LOCK frames overlap the aerial M6
LOCK=108; B_LEN=1128; S_LEN=480
SEG=[('M1',0,120),('M6',120,300),('B',300,1320),('E',1320,1560),('G',1560,1920),('L',1920,2340),('S',2340,2820),('K',2820,3012),('J',3012,3540)]
AT={s:a for s,a,b in SEG}   # film frame at which each shot starts
RENDER=dict(B=1128,E=240,G=376,L=425,S=500,K=206,J=528)   # frames rendered per shot; anything past the segment overlaps the next one
TOTAL=3540; TITLE=3412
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
# after the burst every sticker flies back: when it lands on its own spot (rank in the queue), the crest last
RETURN,RSTEP,RHERO,RFLY=370,.85,396,28
# stands: frames of shot L at which the three boards land, and the frame of the left stand clicks home
LAND=(225,240,247); CLICK=255
# medal: shot J takes over while the coin is edge-on at full spin, so it slows down and stops under one set of lamps
KJ=192; PRE=108
PEEL=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'peel.json')))   # progress of the peel, read off a recording of real tape (sounds.py)
def peel(f,a=PEEL0,b=PEEL1): x=max(0.,min(1.,(f-a)/(b-a)))*(len(PEEL)-1); i=min(len(PEEL)-2,int(x)); return PEEL[i]+(PEEL[i+1]-PEEL[i])*(x-i)
# ---- totem: rises out of its own printed picture (UP0..UP1), then one orbit upwards. Half way round the camera flies the path of a real drone clip:
# x y z pitch yaw roll at its first, middle and last frame, solved against the outline of the column and the dove; focal length in px at 1920
UP0,UP1=12,82; AIR0,AIRN,GEND=190,79,360; AIRF=4732.5
AIR=[[-20.7664, 32.5954, 14.5683, 0.2173, 2.6279, 0.011], [-18.5273, 27.8924, 14.3737, 0.2443, 2.6289, 0.0171], [-16.3727, 23.4306, 14.2044, 0.2792, 2.6309, 0.0103]]
def air_pose(k): u=k/39.; w=((u-1)*(u-2)/2,-u*(u-2),u*(u-1)/2); return [sum(a*b for a,b in zip(w,c)) for c in zip(*AIR)]
# ---- crystal: the clear block is there first (GLASS frames to fade in), then the laser climbs layer by layer and turns the stone inside it into engraving
GLASS=16; LASER0,LASER1=20,92; CUBE_X=-36.; LIFT=-5+5/1.517   # where the axis of the engraving appears to be, seen through the front face (n=1.517)
def laser_z(f): return 1.0+8.02*max(0.,min(1.,(f-LASER0)/(LASER1-LASER0)))**.96
def crystal_cam(f):
    """camera relative to the cube (10 units = 100 mm): position, target, lens"""
    a=math.radians(-9+7*f/96. if f<=96 else -2+34*ease((f-96)/86,1.6)); d=31.5-1.0*ease(f/90,1.3)+7.5*ease((f-88)/70,1.5); return (d*math.sin(a),-d*math.cos(a),6.3+5.2*ease((f-90)/80,1.6)),(0.,0.,5.0-.25*ease((f-90)/80)),58.
# ---- the sticker sheet sweeps past the lens at the end of L and settles at the start of S. offset in camera space at frame f (0 = first frame of S)
def sheet_in(f):
    x=1.2-1.05*f if f<=0 else (1.2-6.3*(1-math.exp(-f/6.)))*(1-ease((f-4)/54,1.5))
    D=15*(70/15)**ease(f/66,1.45) if f>0 else 15.; return x,-.6*(1-ease(f/50,1.5)),D,-16*(1-ease((f+10)/70,1.4))
