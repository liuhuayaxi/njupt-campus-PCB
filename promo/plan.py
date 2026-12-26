"""timeline shared by shots.py, comp.py, music.py and footage.py (30 fps)"""
import math,json,os
# film segments: (shot, first frame, last frame + 1). B is one continuous take; its first LOCK frames overlap the aerial M6
LOCK=108; B_LEN=1248; S_LEN=480
SEG=[('M1',0,120),('M6',120,300),('B',300,1440),('E',1440,1680),('G',1680,2160),('L',2160,2610),('P',2610,2940),('S',2940,3420),('K',3420,3612),('J',3612,4320)]
AT={s:a for s,a,b in SEG}   # film frame at which each shot starts
RENDER=dict(B=1248,E=240,G=626,L=440,P=404,S=500,K=206,J=528)   # frames rendered per shot; anything past the segment overlaps the next one
TOTAL=4320; TITLE=4020; THANKS=4140   # thanks: the names are read from $PROMO_BUILD/credits.json, they are not part of the repository
B0=300-LOCK    # film frame = B0 + frame of shot B
# the signal stops at two places on its way to Zhanyou square; between them the camera flies over teaching blocks 4 and 5 with it (OVER: first and last frame of that). start frame in shot B, frames of real footage, clip name, map pixel the signal waits at
STOPS=[('南大门','R_gate',190,84,(718,1650)),('图书馆','R_lib',410,128,(786,1212))]; OVER=(332,364)
SQUARE=640; ORB0,ORB1=596,800; DAWN=(736,824); LIFTOFF=1080   # the signal reaches the totem; the wide circle round it, during which day breaks; a flight east, close to two rows of dormitories; the climb from there back to the bare board
DAYNAMES=[('新体育馆',598,600,.285,828,878,.165),('体育馆',690,545,.145,862,914,.165),('南三食堂',905,600,.145,910,968,.165),('桃苑',942,732,.162,964,1026,.150),('李苑',1042,660,.162,1026,1078,.150)]   # place names by day, one at a time: text, map pixel, height, in, out, size
CLIPLEN=dict(R_gate=84,R_lib=98,R_totem=72)   # frames in each clip; a stop longer than its clip plays it slower
IN,HOLD,OUT,BACK=13,22,15,19; PACE=dict(R_lib=(18,36,16,19)); LEAD=dict(P=54)   # LEAD: shot P is rendered from 54 frames before its cut, the crystal dissolves into it
def ease(x,p=3.): x=max(0.,min(1.,x)); return x**p/(x**p+(1-x)**p)
def steps(j): return (916-.137*(j+1))/1920   # where the middle of the rainbow steps stands in frame j of the clip R_lib, as a fraction of the width
def wipe(i,n,clip='',j=0):
    """i: frame since the stop began -> (left edge of real, right edge of real) as fractions of the width"""
    H=lambda s,p,q,u,v,h: p*(2*s**3-3*s*s+1)+u*h*(s**3-2*s*s+s)+q*(3*s*s-2*s**3)+v*h*(s**3-s*s); w=.0075   # one curve: it slows down in the middle of the picture without ever stopping
    a=H(i/IN,0.,.42,.018,w,IN) if i<IN else .42+(i-IN)*(.16/HOLD) if i<IN+HOLD else H(min(1.,(i-IN-HOLD)/OUT),.58,1.03,w,.0,OUT)
    b=1.06*ease((i-(n-BACK))/BACK,1.9) if i>=n-BACK else 0.
    if clip=='R_lib':   # one full comparison: the line comes to rest on the middle of the rainbow steps, which is the same line in both pictures, stays on it, then opens the rest
        I,Q,O,B=PACE[clip]; c=steps(j); a=H(i/I,0.,c,.034,0.,I) if i<I else c if i<I+Q else H(min(1.,(i-I-Q)/O),c,1.03,0.,.0,O); return (1.06*ease((i-(n-B))/B,1.9) if i>=n-B else 0.)-.02,a if i<I+Q+O else 1.03
    return b-.02,a if i<IN+HOLD+OUT else 1.03
# the crest sticker: how far the peel front has run, 0..1, with the little stick-slip jerks of real adhesive
PEEL0,PEEL1=144,240; SHAKE0,BURST=240,300
# pulling the crest off is what sets the others loose. The sheet is dragged along, snaps back when the last corner lets go, and from the empty place rings run out over the paper,
# soft swells, each a little stronger than the one before; then the stickers let go, the nearest first. frame, strength
WAVES=((240,.24),(260,.28),(280,.34)); WSPEED=1.05   # units of the sheet (10 mm) a ring runs in a frame
# and all the while everything that is still stuck trembles, finely and fast, faster towards the end: TREM from, to (times a second)
TREM=(5.5,9.5); TSPEED=1.9   # the tremor too runs outwards from the empty place
# after the burst every sticker flies back, the crest among them: when each lands on its own spot (rank in the queue)
RETURN,RSTEP,RFLY=358,.70,25; HOME=352   # HOME: the camera sets off towards the crest
# stands (shot P): frames at which the three boards land, and the frame of the left stand clicks home; the turn; the move onto the library card
LAND=(92,112,121); CLICK=134; TURN=(138,276); TOLIB=(244,316)
# medal: shot J takes over while the coin is edge-on at full spin, so it slows down and stops under one set of lamps
KJ=192; PRE=108
PEEL=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'peel.json')))   # progress of the peel, read off a recording of real tape (sounds.py)
def peel(f,a=PEEL0,b=PEEL1): x=max(0.,min(1.,(f-a)/(b-a)))*(len(PEEL)-1); i=min(len(PEEL)-2,int(x)); return PEEL[i]+(PEEL[i+1]-PEEL[i])*(x-i)
# ---- totem: an optical illusion. It stands in front of the board from the first frame, and from there it cannot be told from the print. Only the camera moves
# (MOVE0 on); then one full turn, climbing and closing in, until the camera meets the path of the real clip
# (R_totem played backwards, so it climbs from the motto to the dove); x y z pitch yaw at both ends of that path, focal length in px at 1920
DOVE=200.   # the dove on the print is the dove of the model turned by this much; it starts that way and turns to its real heading while the camera circles
MOVE0,INK0,INK1=14,30,74; SWING=(100,164); REAL0,REALN,GEND=322,100,480;   # SWING: the lamp swings aside and back, the shadow leaves the print and closes over it again
REALF=3053.
REAL=(.8001,-8.614,5.8119,-.1240,-.1191),(1.956,-8.2501,5.3026,.1462,-.2596)
def real_pose(i): k=1.02-.84*i/REALN; return [a+(b-a)*k for a,b in zip(*REAL)]
# ---- crystal: the laser climbs layer by layer; above it the stone totem is still there, below it the engraving
LASER0,LASER1=4,132; SPIN=(126,396); MELT=(318,384); FACE=400; WAVE=(402,438)   # then: the block turns on the table; the glass melts away; at FACE the engraving is seen exactly as it is printed; light spreads from it and what it leaves behind is the board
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
    return math.exp(.055*(max(0,t+34)/34)**2)
def libcam(t):     # board -> sticker, t = frame of shot S (negative: still among the stands). Distance, sideways, up, in widths of the library: the last of the push, then back over the sheet
    d=LIBW*50/36; e=ease((t-9)/63,2.1); return d*(1+.00018*max(0,9-t)**2)*(71/6.85/d)**e,-4.53/6.85*e,-5.565/6.85*e,e
# ---- names: one line each, nothing else. text, film frame in, out, left edge and baseline (1920 x 1080), dark ink on a light ground?
NAMES=[('PCB 电路板',B0+1180,AT['E']+9,95,572,True),('3D 立体图腾柱',AT['G']+84,AT['G']+200,1232,930,False),('激光内雕水晶',AT['L']+174,AT['L']+306,96,930,False),
       ('3D 打印展示架',AT['P']+138,AT['P']+246,104,930,True),('校园贴纸',AT['S']+50,AT['S']+140,104,930,True),('纪念金币',AT['K']+150,AT['J']+80,104,930,False)]
# the one question the film asks, over the first aerial. It is gone long before the golden lines begin (film frame 166)
ASK=[('从南门到图书馆，',6,118,104,872,76),('这条路你走过多少次？',26,118,104,972,76)]   # text, in, out, left edge, baseline, size
def aside(f): return -.13*ease((f-142)/44,1.6)*(1-ease((f-300)/80,1.6))   # crystal: the lens shifts, the block stands right of the middle and leaves room for its name
