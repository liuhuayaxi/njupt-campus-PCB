"""build everything the shots need into $PROMO_BUILD: python prepare.py
needs numpy scipy opencv-python-headless skia-python pyclipper mapbox_earcut pypdfium2 pillow, plus ffmpeg (or $FFMPEG)"""
import os,sys,subprocess,urllib.request
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(H); B=os.environ['PROMO_BUILD']; os.makedirs(B,exist_ok=True); j=os.path.join
def run(*a): print('>>',os.path.basename(a[0]),flush=True); subprocess.run([sys.executable,*a],check=True)
if not os.path.exists(j(B,'heavy.otf')): urllib.request.urlretrieve('https://github.com/adobe-fonts/source-han-sans/raw/release/OTF/SimplifiedChinese/SourceHanSansSC-Heavy.otf',j(B,'heavy.otf'))
if not os.path.exists(j(B,'medium.otf')): urllib.request.urlretrieve('https://github.com/adobe-fonts/source-han-sans/raw/release/OTF/SimplifiedChinese/SourceHanSansSC-Medium.otf',j(B,'medium.otf'))
os.makedirs(j(B,'crystal'),exist_ok=True)
run(j(H,'mesh.py'),j(B,'mesh.npz')); run(j(R,'coin','design.py'),'--maps',j(B,'coin')); run(j(R,'crystal','points.py'),'--out',j(B,'crystal')); run(j(H,'stickers.py'),j(R,'stickers','college-b5-print.pdf'),j(B,'stickers')); run(j(H,'footage.py'),j(B,'foot')); run(j(H,'music.py'),j(B,'music.wav')); print('READY',flush=True)
