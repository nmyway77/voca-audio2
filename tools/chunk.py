# -*- coding: utf-8 -*-
"""강 음원을 10단어 조각으로 자르기 (2026-12-01) — 다시 녹음하지 않음.
강 하나를 통째로(영어 0.9MB + 뜻 4MB) 받은 뒤에야 첫 소리가 나던 것을, 지금 단어가 든 조각(영어 약 90KB)만 받으면 바로 나게.
  audio/<책>_uNN_en.mp3 · _kr.mp3  →  audio/<책>_uNN_cKK_en.mp3 · _cKK_kr.mp3 (KK = 01, 02 …)
  audio/<책>_uNN.json 에 "chunk":10 을 넣고 단어 구간을 조각 안의 초로 바꿈. 통 파일은 지움.
단어장 쪽(REC)은 json 에 chunk 가 있으면 조각을, 없으면 예전 통 파일을 쓴다.
python3 tools/chunk.py            # 아직 안 자른 강 전부 (20강마다 커밋·푸시)
python3 tools/chunk.py <이름…>     # 예) voca0505_4_u01  (커밋 안 함)"""
import os,sys,json,glob,subprocess,tempfile
import numpy as np, soundfile as sf
N=10; PRE=0.05; POST=0.15; SR=24000

def read(mp3):
    w=tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg','-v','error','-y','-i',mp3,'-ac','1','-ar',str(SR),w],check=True)
    a,_=sf.read(w,dtype='float32'); os.remove(w); return a

def write(a,mp3):
    w=tempfile.mktemp(suffix='.wav'); sf.write(w,a,SR)
    subprocess.run(['ffmpeg','-v','error','-y','-i',w,'-ac','1','-ar',str(SR),'-b:a','48k',mp3],check=True); os.remove(w)

def split(n):
    jf=f'audio/{n}.json'; J=json.load(open(jf,encoding='utf-8'))
    if J.get('chunk'): return False
    W=J['words']
    for kind in ('en','kr'):
        src=f'audio/{n}_{kind}.mp3'; a=read(src); dur=len(a)/SR
        for k in range(0,len(W),N):
            part=W[k:k+N]; s=max(0.0,part[0][kind][0]-PRE); e=min(dur,part[-1][kind][1]+POST)
            write(a[int(s*SR):int(e*SR)],f'audio/{n}_c{k//N+1:02d}_{kind}.mp3')
            for w in part: w[kind]=[round(w[kind][0]-s,3),round(w[kind][1]-s,3)]
        os.remove(src)
    J['chunk']=N; json.dump(J,open(jf,'w',encoding='utf-8'),ensure_ascii=False); return True

def git(*a): return subprocess.run(['git',*a]).returncode
def push(msg):
    git('add','-A','audio')
    if git('diff','--cached','--quiet'):
        git('commit','-q','-m',msg)
        for _ in range(4):
            if git('pull','--rebase','-q')==0 and git('push','-q')==0: return
if __name__=='__main__':
    if sys.argv[1:]:
        for n in sys.argv[1:]: print(n,split(n))
        sys.exit()
    todo=[os.path.basename(f)[:-5] for f in sorted(glob.glob('audio/*_u[0-9][0-9].json'))]
    done=0
    for i,n in enumerate(todo,1):
        if split(n): done+=1; print('ok',n,flush=True)
        if done and done%20==0: push(f'음원 10단어 조각으로 자르기 ({done}강) [skip ci]')
    push(f'음원 10단어 조각으로 자르기 끝 ({done}강) [skip ci]'); print('끝',done,'강')
