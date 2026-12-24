"""timeline shared by shots.py, comp.py, music.py and footage.py (30 fps)"""
import math,json,os
# film segments: (shot, first frame, last frame + 1). B is one continuous take; its first LOCK frames overlap the aerial M6
LOCK=108; B_LEN=1248; S_LEN=480
SEG=[('M1',0,120),('M6',120,300),('B',300,1440),('E',1440,1680),('G',1680,2220),('L',2220,2610),('P',2610,2940),('S',2940,3420),('K',3420,3612),('J',3612,4320)]
AT={s:a for s,a,b in SEG}   # film frame at which each shot starts
RENDER=dict(B=1248,E=240,G=686,L=404,P=350,S=500,K=206,J=528)   # frames rendered per shot; anything past the segment overlaps the next one
TOTAL=4320; TITLE=4020; THANKS=4140   # thanks: the names are read from $PROMO_BUILD/credits.json, they are not part of the repository
B0=300-LOCK    # film frame = B0 + frame of shot B
# the signal stops at three places on its way to Zhanyou square. start frame in shot B, frames of real footage, clip name, map pixel the signal waits at
STOPS=[('南大门','R_gate',190,84,(718,1650)),('教学楼','R_teach',330,82,(718,1330)),('图书馆','R_lib',466,132,(786,1212))]
SQUARE=700; ORB0,ORB1=656,872; DAWN=(796,884); LIFTOFF=1080   # the signal reaches the totem; the wide circle round it, during which day breaks; the climb back to the bare board
CLIPLEN=dict(R_gate=84,R_teach=82,R_lib=98,R_totem=72)   # frames in each clip; a stop longer than its clip plays it slower
IN,HOLD,OUT,BACK=13,24,12,14
def ease(x,p=3.): x=max(0.,min(1.,x)); return x**p/(x**p+(1-x)**p)
def wipe(i,n):
    """i: frame since the stop began -> (left edge of real, right edge of real) as fractions of the width"""
    a=.47*ease(i/IN,2.) if i<IN else .47+.06*(i-IN)/HOLD if i<IN+HOLD else .53+.50*ease((i-IN-HOLD)/OUT,2.)
    b=1.06*ease((i-(n-BACK))/BACK,2.) if i>=n-BACK else 0.
    return b-.02,a-.0 if i<IN+HOLD+OUT else 1.03
# the crest sticker: how far the peel front has run, 0..1, with the little stick-slip jerks of real adhesive
PEEL0,PEEL1=104,222; SHAKE0,BURST=236,300
# after the burst every sticker flies back, the crest among them: when each lands on its own spot (rank in the queue)
RETURN,RSTEP,RFLY=368,.85,28
# stands (shot P): frames at which the three boards land, and the frame of the left stand clicks home; the turn; the move onto the library card
LAND=(92,112,121); CLICK=134; TURN=(142,262); TOLIB=(236,316)
# medal: shot J takes over while the coin is edge-on at full spin, so it slows down and stops under one set of lamps
KJ=192; PRE=108
PEEL=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'peel.json')))   # progress of the peel, read off a recording of real tape (sounds.py)
def peel(f,a=PEEL0,b=PEEL1): x=max(0.,min(1.,(f-a)/(b-a)))*(len(PEEL)-1); i=min(len(PEEL)-2,int(x)); return PEEL[i]+(PEEL[i+1]-PEEL[i])*(x-i)
# ---- totem: an optical illusion. It stands in front of the board from the first frame, and from there it cannot be told from the print. Only the camera moves
# (MOVE0 on); then one full turn, climbing and closing in, until the camera meets the path of the real clip
# (R_totem played backwards, so it climbs from the motto to the dove); x y z pitch yaw at both ends of that path, focal length in px at 1920
DOVE=200.   # the dove on the print is the dove of the model turned by this much; it starts that way and turns to its real heading while the camera circles
MOVE0,INK0,INK1=14,30,74; SWING=(112,186); REAL0,REALN,GEND=382,72,540;   # SWING: the lamp swings aside and back, the shadow leaves the print and closes over it again
REALF=3053.
REAL=(.8001,-8.614,5.8119,-.1240,-.1191),(1.956,-8.2501,5.3026,.1462,-.2596)
def real_pose(i): k=1.02-.84*i/REALN; return [a+(b-a)*k for a,b in zip(*REAL)]
# ---- crystal: the laser climbs layer by layer; above it the stone totem is still there, below it the engraving
LASER0,LASER1=4,132; SPIN=(126,318); MELT=(262,338); LIGHTUP=(300,352); PAPER=(338,376);   # then: the block turns on the table; the glass melts away; the room goes light and the points turn to ink; the board's white comes up round them
CUBE_X=-36.; LIFT=-5+5/1.517   # where the axis of the engraving appears to be, seen through the front face (n=1.517)
def laser_z(f): return 1.0+8.02*max(0.,min(1.,(f-LASER0)/(LASER1-LASER0)))**.96
def crystal_cam(f):
    """camera relative to the cube (10 units = 100 mm): position, target, lens"""
    a=math.radians(-9+7*f/140.); d=31.5-1.0*ease(f/130,1.3); return (d*math.sin(a),-d*math.cos(a),6.3),(0.,0.,5.0),58.
# ---- family: one flight. It starts on the medal, goes in between the cards on the right, passes crystal, totem and stickers, and comes out backwards over the cards on the left
# ---- match cuts: the last thing seen in one shot is the first thing in the next, same place, same size
CROP=5.5,1.52      # crystal -> board: units of the board seen across the frame, and how far above its middle
LIBW=1.04          # board -> sticker: width of the frame in widths of the library
# the camera never stands still across a match cut: both shots read the same curve, so place, size and speed agree on every frame they share
def drawback(t):   # crystal -> board, t = frame of shot P (negative: still in the crystal shot). How much wider the view has become
    return math.exp(.05*(max(0,t+44)/44)**2)
def libcam(t):     # board -> sticker, t = frame of shot S (negative: still among the stands). Distance, sideways, up, in widths of the library: the last of the push, then back over the sheet
    d=LIBW*50/36; e=ease((t-9)/61,1.7); return d*(1+.00018*max(0,9-t)**2)*(58/6.85/d)**e,-5.13/6.85*e,-5.165/6.85*e,e
# ---- names: one line each, nothing else. text, film frame in, out, left edge and baseline (1920 x 1080), dark ink on a light ground?
NAMES=[('PCB 电路板',B0+1194,AT['E']+12,104,930,True),('3D 立体图腾柱',AT['G']+88,AT['G']+216,1232,930,False),('激光内雕水晶',AT['L']+158,AT['L']+270,104,930,False),
       ('3D 打印展示架',AT['P']+140,AT['P']+244,104,930,True),('校园贴纸',AT['S']+56,AT['S']+126,104,930,True),('纪念金币',AT['K']+146,AT['J']+46,104,930,False)]
def aside(f): return -.10*ease((f-142)/40,1.6)*(1-ease((f-258)/58,1.6))   # crystal: the lens shifts, the block stands right of the middle and leaves room for its name
