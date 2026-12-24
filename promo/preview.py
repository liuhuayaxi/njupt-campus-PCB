"""one-picture-per-second preview from comp.py --still 1fps: preview.mp4 (each picture held for a second, with the score) and preview.jpg"""
import os,glob,subprocess,cv2,numpy as np
B=os.environ['PROMO_BUILD']; fs=sorted(glob.glob(os.path.join(B,'still_*.png'))); lst=os.path.join(B,'preview.txt'); open(lst,'w',encoding='utf-8').write(''.join(f"file '{f.replace(os.sep,'/')}'\nduration 1\n" for f in fs))
subprocess.run([os.environ.get('FFMPEG','ffmpeg'),'-v','error','-y','-f','concat','-safe','0','-i',lst,'-i',os.path.join(B,'music.wav'),'-vf','fps=30,format=yuv420p','-c:v','libx264','-crf','19','-c:a','aac','-b:a','256k','-shortest','-movflags','+faststart',os.path.join(B,'preview.mp4')],check=True)
T=[]
for f in fs: i=cv2.resize(cv2.imread(f),(384,216),interpolation=cv2.INTER_AREA); s=(int(os.path.basename(f)[6:10])-15)//30; cv2.putText(i,f'{s//60}:{s%60:02d}',(8,206),0,.55,(0,0,0),3,cv2.LINE_AA); cv2.putText(i,f'{s//60}:{s%60:02d}',(8,206),0,.55,(255,255,255),1,cv2.LINE_AA); T.append(i)
while len(T)%8: T.append(np.zeros_like(T[0]))
cv2.imwrite(os.path.join(B,'preview.jpg'),np.vstack([np.hstack(T[k:k+8]) for k in range(0,len(T),8)]),[1,86]); print(len(fs),'pictures')
