"""real recordings used in the score. python sounds.py  -> fetches them and rebuilds peel.json

BigSoundBank (Joseph SARDIN, https://bigsoundbank.com/licenses.html): free to use, adapt and redistribute, credit appreciated.
peel.json is the loudness of the tape recording, integrated: the sticker on screen moves exactly when the glue is heard to give."""
import os,sys,json,subprocess,urllib.request,warnings,numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
H=os.path.dirname(os.path.abspath(__file__)); D=os.path.join(os.environ.get('PROMO_BUILD',os.path.join(H,'build')),'snd')
IDS=dict(tape='0297',page='0362',pages='0493',paper='0785',crumple='1225')   # adhesive tape, a large page turned, pages turned, paper handled, a page torn and creased
def load(name,sr):
    p=os.path.join(D,IDS[name]+'.wav'); os.makedirs(D,exist_ok=True)
    if not os.path.exists(p):
        r=urllib.request.Request(f'https://bigsoundbank.com/UPLOAD/bwf-en/{IDS[name]}.wav',headers={'User-Agent':'Mozilla/5.0 (compatible; generic-media-fetch/1.0)'}); b=urllib.request.urlopen(r,timeout=60).read(); assert b[:4]==b'RIFF',name; open(p,'wb').write(b)
    with warnings.catch_warnings(): warnings.simplefilter('ignore'); s,x=wavfile.read(p)
    x=x.astype(np.float64)/np.iinfo(x.dtype).max; x=x if x.ndim==2 else np.c_[x,x]; g=np.gcd(s,sr); return resample_poly(x,sr//g,s//g,axis=0)
CUT=((1.09,2.85),(5.03,7.22))   # seconds of the tape recording: the first hesitant pulls, then the long one
def peel_take(sr):
    x=load('tape',sr); a,b=[x[int(p*sr):int(q*sr)].copy() for p,q in CUT]; n=int(.03*sr); w=np.linspace(0,1,n)[:,None]; return np.r_[a[:-n],a[-n:]*(1-w)+b[:n]*w,b[n:]]
if __name__=='__main__':
    sr=48000; x=np.abs(peel_take(sr).mean(1)); h=sr//120; e=np.array([np.sqrt((x[i:i+h]**2).mean()) for i in range(0,len(x)-h,h)]); e=np.maximum(0,e-.006); u=np.linspace(0,1,len(e)); c=np.r_[0,np.cumsum(e**.9*(.45+1.1*u))]; c/=c[-1]
    json.dump([round(float(v),4) for v in c],open(os.path.join(H,'peel.json'),'w'),separators=(',',':')); print('seconds',len(x)/sr,'steps',len(c),'progress at 25/50/75%',[round(float(c[int(len(c)*q)]),2) for q in(.25,.5,.75)])
