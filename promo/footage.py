"""fetch the few seconds of aerial footage used in the opening (needs ffmpeg): python footage.py OUTDIR

Source: official videos on https://www.njupt.edu.cn/17227/list.htm (NJUPT media centre). The footage is the university's,
is not part of this repository or its licence, and needs the university's permission before the film is published."""
import subprocess,sys,os
V='https://www.njupt.edu.cn/_upload/article/videos/'; E=V+'e7/70/30b256e141b78b7d5530ea3bca17/8ea2db86-d23b-4e1e-a5e6-334b0298b3b0.mp4'; D=V+'d9/25/7c7f31a9477a8fe13bafd2a3bcb0/ae1400cd-98b5-4048-8b0a-92697149df11.mp4'; C=V+'cc/d2/94ca0a934b179365e9acb5ece9b5/ff482072-d9c4-4ea2-a396-bc42e78bcd78.mp4'
CLIPS=dict(M1=(E,620.72,102),M6=(D,179.95,160),R_gate=(E,564.60,84),R_teach=(C,7.46,82),R_lib=(E,466.40,84),R_totem=(E,524.00,72),R_air=(D,144.95,79))
if __name__=='__main__':
    P=[]
    for k,(u,t,n) in CLIPS.items():
        d=os.path.join(sys.argv[1],k); os.makedirs(d,exist_ok=True); s=os.environ.get('FOOTAGE_'+k,u); P.append(subprocess.Popen([os.environ.get('FFMPEG','ffmpeg'),'-v','error','-y','-ss',str(t),'-i',s,'-frames:v',str(n),'-fps_mode','passthrough','-vf','scale=1920:1080:flags=lanczos','-q:v','2',d+'/%04d.jpg']))
    print([p.wait() for p in P],{k:len(os.listdir(os.path.join(sys.argv[1],k))) for k in CLIPS})
