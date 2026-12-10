# -*- coding: utf-8 -*-
"""깃허브 Actions 에서 실행 (2026-11-28): jobs/*.json (강 하나씩) → audio/<책>_uNN_en.mp3 · _kr.mp3 · .json(단어별 구간)
영어 = Kokoro-82M Heart(af_heart), 한국어 뜻 = MeloTTS Korean. seoro-audio2 tools/tts_free.py 와 같은 엔진·같은 검사.
요청 형식: {"book":"voca0505_4","unit":1,"en":["aback",...],"kr":["뒤로, 후방으로",...]}
시간 한도(기본 270분) 안에서 강마다 끝나는 대로 커밋·푸시하고, 남은 요청이 있으면 스스로 다시 실행을 건다."""
import os,re,json,glob,time,shutil,subprocess,urllib.request
import numpy as np, soundfile as sf
GAP=0.8; T0=time.time(); BUDGET=float(os.environ.get('BUDGET_MIN','270'))*60
KDIR=os.path.expanduser('~/.cache/kokoro'); KURL='https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
KFILES=['kokoro-v1.0.int8.onnx','voices-v1.0.bin']; _E={}
def kokoro():
    if 'k' not in _E:
        os.makedirs(KDIR,exist_ok=True)
        for f in KFILES:
            p=os.path.join(KDIR,f)
            if not os.path.exists(p): urllib.request.urlretrieve(KURL+f,p+'.part'); os.replace(p+'.part',p)
        from kokoro_onnx import Kokoro; _E['k']=Kokoro(*[os.path.join(KDIR,f) for f in KFILES])
    return _E['k']
def melo():
    if 'm' not in _E:
        from melo.api import TTS; m=TTS(language='KR',device='cpu'); _E['m']=(m,m.hps.data.spk2id['KR'])
    return _E['m']
def trim(a,sr):
    nz=np.flatnonzero(np.abs(a)>0.01)
    return a[max(0,nz[0]-int(.03*sr)):min(len(a),nz[-1]+int(.06*sr))] if len(nz) else a
def synth(line,kind):
    if kind=='kr':
        m,spk=melo(); a=m.tts_to_file(line,spk,None,speed=1.0,quiet=True); return trim(np.asarray(a,dtype=np.float32),m.hps.data.sampling_rate),m.hps.data.sampling_rate
    a,sr=kokoro().create(line,voice='af_heart',speed=1.0,lang='en-us'); a=trim(np.asarray(a,dtype=np.float32),sr)
    nl=len(re.sub(r'[^0-9A-Za-z]','',line)); d=len(a)/sr
    if nl>=8 and d>0 and nl/d>20:
        a,sr=kokoro().create(line,voice='af_heart',speed=max(0.8,18/(nl/d)),lang='en-us'); a=trim(np.asarray(a,dtype=np.float32),sr)
    return a,sr
def track(lines,kind,out):
    parts=[];cues=[];t=0.0;sr=None
    for i,ln in enumerate(lines):
        a,r=synth(ln,kind); sr=sr or r
        nch=len(re.sub(r'[^0-9A-Za-z가-힣]','',ln)); d=len(a)/r; rms=float(np.sqrt(np.mean(a**2))) if len(a) else 0
        if (nch>=3 and d<max(0.25,nch/40)) or rms<0.02: raise RuntimeError(f'소리 이상 {kind} {i+1}: {d:.2f}초 rms{rms:.3f} {ln}')
        if i: g=np.zeros(int(GAP*sr),dtype=np.float32); parts.append(g); t+=len(g)/sr
        cues.append([round(t,3),round(t+d,3)]); parts.append(a); t+=d
    wav=out+'.wav'; sf.write(wav,np.concatenate(parts),sr)
    subprocess.run(['ffmpeg','-v','error','-y','-i',wav,'-ac','1','-ar','24000','-b:a','48k',out],check=True); os.remove(wav)
    return cues
def git(*a): subprocess.run(['git',*a],check=True)
def push(msg):
    git('add','-A','audio','jobs')
    if subprocess.run(['git','diff','--cached','--quiet']).returncode:
        git('commit','-q','-m',msg)
        for _ in range(4):
            if subprocess.run(['git','pull','--rebase','-q']).returncode==0 and subprocess.run(['git','push','-q']).returncode==0: return
            time.sleep(5)
if __name__=='__main__':
    os.makedirs('audio',exist_ok=True); os.makedirs('jobs/done',exist_ok=True); bad=0
    for jf in sorted(glob.glob('jobs/*.json')):
        if time.time()-T0>BUDGET: print('시간 한도 — 다음 실행으로'); break
        J=json.load(open(jf,encoding='utf-8')); n=f"{J['book']}_u{int(J['unit']):02d}"; t=time.time()
        try:
            ce=track(J['en'],'en',f'audio/{n}_en.mp3'); ck=track(J['kr'],'kr',f'audio/{n}_kr.mp3')
        except Exception as e:   # 2026-12-10: 못 읽는 글자(+ 등)로 엔진이 멈춰도 그 강만 실패로 기록하고 계속
            print('!!',n,e); bad+=1; shutil.move(jf,'jobs/failed_'+os.path.basename(jf)); push(f'{n} 녹음 실패 기록 [skip ci]'); continue
        words=[{'w':w,'en':ce[i],'kr':ck[i]} for i,w in enumerate(J['en'])]
        json.dump({'book':J['book'],'unit':J['unit'],'engine':'kokoro af_heart / melo KR','words':words},open(f'audio/{n}.json','w',encoding='utf-8'),ensure_ascii=False)
        import chunk; chunk.split(n)   # 2026-12-01: 10단어 조각으로 바로 자름 (첫 소리 빨리)
        shutil.move(jf,'jobs/done/'+os.path.basename(jf)); push(f'{n} 녹음 ({len(words)}단어) [skip ci]')
        print(f'ok {n} {len(words)}단어 영어{ce[-1][1]:.0f}초 뜻{ck[-1][1]:.0f}초 ({time.time()-t:.0f}초 걸림)',flush=True)
    left=glob.glob('jobs/*.json'); print('남은 요청',len(left),'실패',bad)
    open(os.environ.get('GITHUB_OUTPUT','/dev/null'),'a').write(f'left={len(left)}\n')
