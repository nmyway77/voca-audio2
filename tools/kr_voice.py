# -*- coding: utf-8 -*-
"""한국어 뜻 목소리 '여자 1' (2027-01-02, 사용자 선택) — Supertonic 3 (sherpa-onnx, 무료). 뜻을 하나씩 따로 녹음해 잇는다(중간을 자르면 끊김). 받아쓰기로 확인해 틀리면 다시 만든다.
synth('무시하다, 게을리하다, 부주의') → (24000Hz 소리, 24000, 받아쓰기 일치도)"""
import os,re,glob,subprocess,difflib
import numpy as np, librosa, sherpa_onnx as so
MD=os.path.expanduser('~/.cache/krvoice'); URL='https://github.com/k2-fsa/sherpa-onnx/releases/download/'
TTS='sherpa-onnx-supertonic-3-tts-int8-2026-05-11'; ASR='sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17'
SID=0; GAP=.30; SR=24000; NT=os.cpu_count() or 2; _E={}
def get(kind,name):
    d=os.path.join(MD,name)
    if not os.path.isdir(d):
        os.makedirs(MD,exist_ok=True); t=d+'.tar.bz2'
        subprocess.run(['curl','-sSfL','--retry','5','-o',t,URL+kind+'/'+name+'.tar.bz2'],check=True); subprocess.run(['tar','xjf',t,'-C',MD],check=True); os.remove(t)
    return d+'/'
def tts():
    if 't' not in _E:
        D=get('tts-models',TTS); m=so.OfflineTtsSupertonicModelConfig(*[D+x for x in('duration_predictor.int8.onnx','text_encoder.int8.onnx','vector_estimator.int8.onnx','vocoder.int8.onnx','tts.json','unicode_indexer.bin','voice.bin')])
        _E['t']=so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=m,num_threads=NT)))
    return _E['t']
def asr():
    if 'a' not in _E:
        D=get('asr-models',ASR); _E['a']=so.OfflineRecognizer.from_sense_voice(model=D+'model.int8.onnx',tokens=D+'tokens.txt',language='ko',use_itn=False,num_threads=NT)
    return _E['a']
def hear(a,sr=SR):
    s=asr().create_stream(); s.accept_waveform(16000,librosa.resample(a,orig_sr=sr,target_sr=16000)); asr().decode_stream(s); return s.result.text
han=lambda s:re.sub('[^가-힣]','',s)
def jamo(s):
    o=''
    for c in han(s): n=ord(c)-0xAC00; o+=chr(0x1100+n//588)+chr(0x1161+n%588//28)+(chr(0x11A7+n%28) if n%28 else '')
    return o
def score(t,a): return difflib.SequenceMatcher(None,jamo(t),jamo(hear(a)),autojunk=False).ratio()
def soft(a,sr):      # 앞뒤 소리를 넉넉히 남기고 부드럽게
    nz=np.flatnonzero(np.abs(a)>0.003)
    if not len(nz): return a
    a=a[max(0,nz[0]-int(.06*sr)):nz[-1]+int(.12*sr)].copy(); f=int(.01*sr); a[:f]*=np.linspace(0,1,f); a[-f*3:]*=np.linspace(1,0,f*3); return a
def hole(a,sr):      # 소리 안쪽에서 가장 긴 무음(ms)
    h=int(.01*sr); r=m=0
    for i in range(0,len(a)-h,h):
        r=r+1 if np.sqrt(np.mean(a[i:i+h]**2))<0.012 else 0
        if r and i+h<len(a)-int(.15*sr) and i-r*h>int(.07*sr): m=max(m,r)
    return m*10
_M={}
def one(m):
    """뜻 하나를 통째로 녹음한다(중간을 자르지 않음). 받아쓰기가 틀리거나 안에서 끊기면 다시, 가장 나은 것을 고른다."""
    if m in _M: return _M[m]
    best=None
    for k in range(5):
        g=so.GenerationConfig(); g.sid=SID; g.speed=.95; g.num_steps=12 if k<2 else 16; g.extra={'lang':'ko'}
        r=tts().generate(m+'.',g); a=soft(np.array(r.samples,dtype=np.float32),r.sample_rate); a=librosa.resample(a,orig_sr=r.sample_rate,target_sr=SR).astype(np.float32)
        q=score(m,a) if len(a)>.15*SR else 0; w=q-(.15 if hole(a,SR)>(150 if ' ' not in m else 260) else 0)
        if len(a)/SR<.07*len(han(m)): w-=.5
        if best is None or w>best[1]: best=(a,w)
        if w>=.95 or (k>=2 and w>=.88): break
    a=best[0]; v=a[np.abs(a)>.01]; a=np.clip(a*(.09/max(1e-4,float(np.sqrt(np.mean(v**2))) if len(v) else 1)),-.98,.98); _M[m]=(a,best[1]); return _M[m]
def synth(t):
    L=[x.strip() for x in t.split(',') if x.strip()]; z=np.zeros(int(GAP*SR),np.float32); o=[]; q=1
    for i,m in enumerate(L): a,w=one(m); q=min(q,w); o+=([z] if i else [])+[a]
    return np.concatenate(o),SR,round(q,3)
