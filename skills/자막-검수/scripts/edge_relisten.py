#!/usr/bin/env python3
"""클립 끝 · 머리 다시 듣기 · 2026-12-28 인터뷰 편 「관리자가 되었다고」(실제 「되었다」 · 「라고」가 컷에서 잘림) · 「맞아요」(컷 밖) 사고
원본 전사(small)는 클립을 모르고 받아 적었다. 컷이 낱말 중간을 자르면 자막에는 잘린 말 전체가 남는다.
클립마다 끝 2.5초 · 머리 2.5초를 「클립 안 소리만」 잘라 large-v3 로 다시 듣고, 자막(SRT)의 그 시각 글자와 끝 · 첫 낱말을 비교한다.
쓰기: edge_relisten.py --srt 최종.srt --tracks tracks-live.json --src 원본.mp4 --out 끝머리-대조.md [--hint "출연자 이름, 제품 이름"]
결과: 다른 곳만 표로 · 판정은 사람이 한다 (자막 고침은 fixes 나 직접 수정)
"""
import json,argparse,subprocess,re,os,tempfile
from faster_whisper import WhisperModel
P=argparse.ArgumentParser()
for a in ['--srt','--tracks','--src','--out']: P.add_argument(a,required=True)
P.add_argument('--hint',default=''); P.add_argument('--len',type=float,default=2.5)
A=P.parse_args()
def ts(x):h,m,s=x.split(':');return int(h)*3600+int(m)*60+float(s.replace(',','.'))
Q=[]
for b in open(A.srt).read().strip().split('\n\n'):
    L=b.split('\n');a,e=[ts(x) for x in L[1].split(' --> ')];Q.append((a,e,' '.join(L[2:])))
C=json.load(open(A.tracks))['videoTracks'][0]['clips']
M=None
# 들은 결과를 클립마다 바로 적는다 · 중간에 끊겨도 같은 명령으로 이어서 한다 (자막만 바뀌면 다시 듣지 않는다)
CF=A.out+'.cache.jsonl'; K={}
if os.path.exists(CF):
    for l in open(CF):
        z=json.loads(l); K[z['k']]=z['w']
tmp=tempfile.mkdtemp()
def hear(a,b):
    global M
    key=f'{os.path.basename(A.src)}|{a:.3f}|{b:.3f}|{A.hint}'
    if key in K: return K[key]
    if M is None: M=WhisperModel('large-v3',device='cpu',compute_type='int8')
    f=os.path.join(tmp,'s.wav')
    subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{a:.3f}','-t',f'{b-a:.3f}','-i',A.src,'-ac','1','-ar','16000',f])
    seg,_=M.transcribe(f,language='ko',word_timestamps=True,initial_prompt=A.hint or None,vad_filter=False)
    K[key]=[re.sub(r'[?.!,]','',w.word.strip()) for s in seg for w in s.words if w.word.strip()]
    with open(CF,'a') as o: o.write(json.dumps({'k':key,'w':K[key]},ensure_ascii=False)+'\n')
    return K[key]
def cue_text(t0,t1):
    return ' '.join(x for a,e,x in Q if e>t0 and a<t1)
def norm(s): return re.sub(r'[?.!,\s]','',s)
rows=[]
for i,c in enumerate(C):
    d=c['outPoint']-c['inPoint']
    if d<0.4: continue
    joined=lambda p,n: abs(n['inPoint']-p['outPoint'])<0.05   # 원본이 그대로 이어지면 잘린 말이 없다
    if i+1<len(C) and not joined(c,C[i+1]):   # 끝
        a=max(c['inPoint'],c['outPoint']-A.len); W=hear(a,c['outPoint'])
        txt=cue_text(c['endTime']-1.2,c['endTime']); tw=txt.split()
        last=W[-1] if W else ''
        # 자막에서 컷 직전 낱말: 컷을 넘는 줄이면 정확하지 않으니 큰 모델 마지막 낱말이 자막에 그대로 있는지만 본다
        if last and not any(norm(t)==norm(last) for t in tw):
            rows.append((c['endTime'],'끝',' '.join(W[-4:]),txt))
    if i>0 and not joined(C[i-1],c):          # 머리
        b=min(c['outPoint'],c['inPoint']+A.len); W=hear(c['inPoint'],b)
        txt=cue_text(c['startTime'],c['startTime']+1.2); tw=txt.split()
        first=W[0] if W else ''
        if first and not any(norm(t)==norm(first) for t in tw):
            rows.append((c['startTime'],'머리',' '.join(W[:4]),txt))
def tc(t): m,s=divmod(t,60); return f'{int(m):02d}:{s:05.2f}'
out=['| 시각 | 곳 | 클립 안에서 들리는 말 (large-v3) | 그 시각 자막 |','|---|---|---|---|']
out+= [f'| {tc(t)} | {k} | {w} | {x} |' for t,k,w,x in rows]
open(A.out,'w').write('\n'.join(out)+'\n')
print(f'클립 {len(C)} · 다른 곳 {len(rows)} → {A.out}')
