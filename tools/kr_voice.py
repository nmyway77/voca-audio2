# -*- coding: utf-8 -*-
"""한국어 뜻 목소리 '여자 1' (2027-01-02, 사용자 선택) — Supertonic 3 (sherpa-onnx, 무료). 뜻 사이 쉼을 0.4초로 고르게 맞추고, 받아쓰기로 확인해 틀리면 다시 만든다.
synth('무시하다, 게을리하다, 부주의') → (24000Hz 소리, 24000, 받아쓰기 일치도)"""
import os,re,glob,subprocess,difflib
import numpy as np, librosa, sherpa_onnx as so
MD=os.path.expanduser('~/.cache/krvoice'); URL='https://github.com/k2-fsa/sherpa-onnx/releases/download/'
TTS='sherpa-onnx-supertonic-3-tts-int8-2026-05-11'; ASR='sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17'
SID=0; GAP=.40; SR=24000; NT=os.cpu_count() or 2; _E={}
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
def raw(t,steps=8):
    g=so.GenerationConfig(); g.sid=SID; g.speed=1.0; g.num_steps=steps; g.extra={'lang':'ko'}
    a=tts().generate(t,g); return trim(np.array(a.samples,dtype=np.float32),a.sample_rate),a.sample_rate
def trim(a,sr):
    nz=np.flatnonzero(np.abs(a)>0.01); return a[max(0,nz[0]-int(.03*sr)):nz[-1]+int(.06*sr)] if len(nz) else a
def spans(a,sr):
    h=int(.01*sr); q=[np.sqrt(np.mean(a[i:i+h]**2))<0.012 for i in range(0,len(a)-h,h)]+[False]; o=[]; r=0
    for i,v in enumerate(q):
        if v: r+=1
        else:
            if r>=6: o.append((r,(i-r)*h,i*h))
            r=0
    return o
def line(L,steps=8,apart=False):
    syl=[max(1,len(han(m))) for m in L]; seg=None; n=len(L)-1
    if not apart:
        a,sr=raw(', '.join(L)+'.',steps); p=sorted(sorted(spans(a,sr),reverse=True)[:n],key=lambda x:x[1])
        if len(p)==n:      # 쉼표 자리에서 잘라 쉼 길이를 똑같이
            seg=[]; s=0
            for _,x,y in p: seg.append(a[s:x+int(.03*sr)]); s=y-int(.02*sr)
            seg.append(a[s:])
            if not all(.07<len(x)/sr/k<.65 for x,k in zip(seg,syl)): seg=None
    if seg is None:
        seg=[]
        for m in L: a,sr=raw(m+'.',steps); seg.append(a)
    g=np.zeros(int(GAP*sr),np.float32); out=[]
    for i,x in enumerate(seg): out+=([g] if i else [])+[x]
    a=np.concatenate(out); v=a[np.abs(a)>.01]; a=np.clip(a*(0.09/max(1e-4,float(np.sqrt(np.mean(v**2))) if len(v) else 1)),-.98,.98)
    return librosa.resample(a,orig_sr=sr,target_sr=SR).astype(np.float32)
def synth(t):
    L=[x.strip() for x in t.split(',') if x.strip()]; best=None
    for k in range(4):
        a=line(L,8 if k<2 else 16,apart=k in(1,3)); d=len(a)/SR-GAP*(len(L)-1); q=score(t,a)
        if d<.06*len(han(t)): q-=.5
        if best is None or q>best[1]: best=(a,q)
        if q>=.85: break
    return best[0],SR,round(best[1],3)
