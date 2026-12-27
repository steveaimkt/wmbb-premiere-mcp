#!/usr/bin/env python3
"""fix_timing.py 준비물 만들기 · timeline.wav (편집본 소리) + align.json (자막 줄마다 실제 말 시각)
쓰기: prep_timing.py --srt 최종.srt --tracks tracks-live.json --src 원본.mp4 --dir <작업 폴더> [--hint "용어"] [--model medium]
그다음: cd <작업 폴더> && python3 <스킬>/scripts/fix_timing.py <최종.srt>   → timing-fixed.srt · timing-log.json
"""
import json,argparse,subprocess,re,os,difflib
P=argparse.ArgumentParser()
for a in ['--srt','--tracks','--src','--dir']: P.add_argument(a,required=True)
P.add_argument('--hint',default=''); P.add_argument('--model',default='medium'); A=P.parse_args()
os.makedirs(A.dir,exist_ok=True); wav=os.path.join(A.dir,'timeline.wav')
T=json.load(open(A.tracks)); C=T['videoTracks'][0]['clips']; end=T['verify']['measuredEndSec']
import wave
R=16000; full=subprocess.run(['ffmpeg','-v','error','-i',A.src,'-map','0:a:0','-ac','1','-ar',str(R),'-f','s16le','-'],capture_output=True,check=True).stdout
buf=bytearray(round(end*R)*2)
for c in C:   # 타임라인 시작 위치에 직접 놓는다 (반올림이 쌓이지 않는다)
    n=round((c['endTime']-c['startTime'])*R); s=round(c['inPoint']*R)*2; p=round(c['startTime']*R)*2
    d=full[s:s+n*2][:len(buf)-p]; buf[p:p+len(d)]=d
w=wave.open(wav,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes(bytes(buf)); w.close()
from faster_whisper import WhisperModel
seg,_=WhisperModel(A.model,device='cpu',compute_type='int8').transcribe(wav,language='ko',word_timestamps=True,initial_prompt=A.hint or None)
W=[(w.word,w.start,w.end) for s in seg for w in s.words]
def ts(x): h,m,s=x.split(':'); return int(h)*3600+int(m)*60+float(s.replace(',','.'))
Q=[]
for b in open(A.srt).read().strip().split('\n\n'):
    l=b.split('\n'); a,e=l[1].split(' --> '); Q.append((int(l[0]),ts(a),ts(e),' '.join(l[2:])))
norm=lambda t:re.sub(r'[^0-9A-Za-z가-힣]','',t)
ws='';wt=[];cs='';cm=[]
for x,a,e in W:
    n=norm(x)
    for k,ch in enumerate(n): ws+=ch; wt.append((a+(e-a)*k/len(n),a+(e-a)*(k+1)/len(n)))
for i,q in enumerate(Q):
    if q[3].startswith('('): continue
    for ch in norm(q[3]): cs+=ch; cm.append(i)
first={};last={};m=0
for bl in difflib.SequenceMatcher(None,cs,ws,autojunk=False).get_matching_blocks():
    for k in range(bl.size):
        i=cm[bl.a+k]; first.setdefault(i,wt[bl.b+k][0]); last[i]=wt[bl.b+k][1]; m+=1
json.dump([(n,a,e,first.get(i),last.get(i),t,'') for i,(n,a,e,t) in enumerate(Q)],open(os.path.join(A.dir,'align.json'),'w'),ensure_ascii=False)
print(f'소리 {len(buf)/2/R:.2f}초 (타임라인 {end:.2f}) · 글자 맞음 {m/len(cs):.1%} · 자막 {len(Q)}줄')
