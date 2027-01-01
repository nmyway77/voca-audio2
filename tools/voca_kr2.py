# -*- coding: utf-8 -*-
"""깃허브 Actions (2027-01-02): 이미 녹음된 강의 한국어 뜻만 '여자 1' 로 다시 녹음. 영어 소리는 그대로.
jobs_kr2/<책>_uNN.json = {"book","unit","kr":["뜻, 뜻, 뜻",…]} → audio/<책>_uNN_cKK_kr.mp3 덮어쓰기 + audio/<책>_uNN.json 의 kr 구간만 교체
SHARD/SHARDS 로 여러 대가 나눠 한다. 끝난 요청은 지우고, 받아쓰기가 많이 다른 단어는 kr_check/<책>_uNN.json 에 남긴다."""
import os,re,sys,json,glob,time,random,shutil,subprocess,tempfile
import numpy as np, soundfile as sf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import kr_voice as V
T0=time.time(); BUDGET=float(os.environ.get('BUDGET_MIN','270'))*60; SH=int(os.environ.get('SHARD','0')); SN=int(os.environ.get('SHARDS','1')); SR=V.SR; GAP=.8; PRE=.05; POST=.15
def git(*a): return subprocess.run(['git',*a]).returncode
def push(msg):
    git('add','-A','--sparse','audio','jobs_kr2','kr_check')
    if git('diff','--cached','--quiet'): git('commit','-q','-m',msg)
    for i in range(15):
        if git('pull','--rebase','-X','theirs','-q')==0 and git('push','-q')==0: return
        git('rebase','--abort'); time.sleep(random.uniform(2,12))
    sys.exit('푸시 실패')
def unit(J):
    n=f"{J['book']}_u{int(J['unit']):02d}"; jf=f'audio/{n}.json'; A=json.load(open(jf,encoding='utf-8')); W=A['words']; N=A['chunk']; K=J['kr']
    assert len(W)==len(K),f'{n} 단어 수 {len(W)}≠{len(K)}'
    low=[]; cues=[]; files=[]
    for c in range(0,len(K),N):
        P=[np.zeros(int(PRE*SR),np.float32)]; t=len(P[0])
        for i in range(c,min(c+N,len(K))):
            a,_,q=V.synth(K[i])
            if len(a)<.2*SR or float(np.sqrt(np.mean(a**2)))<.02: raise RuntimeError(f'{n} {i+1} 소리 이상 {K[i]}')
            if q<.7: low.append([i+1,W[i]['w'],K[i],q,V.hear(a)])
            if i>c: g=np.zeros(int(GAP*SR),np.float32); P.append(g); t+=len(g)
            cues.append([round(t/SR,3),round((t+len(a))/SR,3)]); P.append(a); t+=len(a)
        P.append(np.zeros(int(POST*SR),np.float32)); w=tempfile.mktemp(suffix='.wav'); sf.write(w,np.concatenate(P),SR); o=tempfile.mktemp(suffix='.mp3'); files.append((o,f'audio/{n}_c{c//N+1:02d}_kr.mp3'))
        subprocess.run(['ffmpeg','-v','error','-y','-i',w,'-ac','1','-ar','24000','-b:a','48k',o],check=True); os.remove(w)
    for o,f in files: shutil.move(o,f)      # 강 전체가 끝난 뒤에만 바꿔 넣는다
    for w,k in zip(W,cues): w['kr']=k
    A['engine']='kokoro af_heart / supertonic3 여자1'; json.dump(A,open(jf,'w',encoding='utf-8'),ensure_ascii=False)
    os.makedirs('kr_check',exist_ok=True); json.dump({'low':low,'n':len(K)},open(f'kr_check/{n}.json','w',encoding='utf-8'),ensure_ascii=False)
    return n,len(K),len(low)
if __name__=='__main__':
    os.makedirs('kr_check',exist_ok=True); bad=0; k=0
    for i,jf in enumerate(sorted(glob.glob('jobs_kr2/*.json'),key=lambda f:('wordmaster_complete' not in f,f))):
        if i%SN!=SH: continue
        if time.time()-T0>BUDGET: break
        t=time.time()
        try: n,c,l=unit(json.load(open(jf,encoding='utf-8')))
        except Exception as e: print('!!',jf,e,flush=True); bad+=1; shutil.move(jf,'kr_check/failed_'+os.path.basename(jf)); continue
        os.remove(jf); k+=1; print(f'ok {n} {c}단어 확인필요 {l} ({time.time()-t:.0f}초)',flush=True)
        if k%4==0: push(f'뜻 다시 녹음 {SH+1}/{SN} ({k}강) [skip ci]')
    push(f'뜻 다시 녹음 {SH+1}/{SN} 끝 ({k}강) [skip ci]'); print('끝',k,'실패',bad)
