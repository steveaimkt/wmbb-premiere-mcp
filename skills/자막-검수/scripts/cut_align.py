#!/usr/bin/env python3
"""컷(화면 바뀜) 기준 자막 검수 · 2026-12-28 인터뷰 편 27초 「못 시키는 거 아닌가 네 반갑습니다」 사고
1) 화면이 바뀌는 컷(원본에서 --skip 초 넘게 건너뛴 곳)을 가로지르는 자막을 찾아
   - 말이 양쪽에 있으면 컷에서 나눈다 (컷 앞 조각이 짧고 앞줄과 합쳐 20자 · 4.5초 안이면 앞줄에 붙인다)
   - 말이 한쪽에만 있으면 경계를 컷으로 옮긴다
2) 클립 끝 · 머리에 걸친 낱말이 실제로 들리는지 원본 소리로 잰다 (Whisper 낱말 시각은 늘어져 있다)
   - 클립 안 부분이 -40dB 아래면 「잘려서 안 들리는 말」 로 보고만 한다 · 확인한 것만 --drop 으로 뺀다
글자는 --drop 한 낱말 말고는 바꾸지 않는다 · 나누기에 실패한 줄은 [확인 필요] 로 남긴다
쓰기: cut_align.py --srt 최종.srt --tracks tracks-live.json --analysis analysis.json --src 원본.mp4 --out 새.srt [--skip 0.3] [--drop 20.1 307.6]
--drop 은 다시 듣기로 「안 들린다」 를 확인한 낱말의 타임라인 초만 준다 (소리 크기만으로는 들리는 말을 안 들린다고 오판한 적이 있다)
"""
import json,sys,argparse,subprocess,re
import numpy as np
P=argparse.ArgumentParser()
for a in ['--srt','--tracks','--analysis','--src','--out']: P.add_argument(a,required=a!='--src')
P.add_argument('--skip',type=float,default=0.3); P.add_argument('--drop',type=float,nargs='*',default=[],metavar='초')
A=P.parse_args()
def ts(x):h,m,s=x.split(':');return int(h)*3600+int(m)*60+float(s.replace(',','.'))
def fm(t):
    ms=round(t*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000);return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'
Q=[]
for b in open(A.srt).read().strip().split('\n\n'):
    L=b.split('\n');a,e=[ts(x) for x in L[1].split(' --> ')];Q.append([a,e,' '.join(L[2:])])
d=json.load(open(A.analysis)); d=json.loads(d) if isinstance(d,str) else d
W=[w for s in d['segments'] for w in s.get('words',[])]
t=json.load(open(A.tracks)); C=t['videoTracks'][0]['clips']
cuts=[n['startTime'] for p,n in zip(C,C[1:]) if abs(n['inPoint']-p['outPoint'])>A.skip]
def rms(a,b):
    if not A.src or b-a<0.02: return -99
    raw=subprocess.run(['ffmpeg','-v','error','-ss',f'{a:.3f}','-t',f'{b-a:.3f}','-i',A.src,'-map','0:a','-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout
    x=np.frombuffer(raw,np.int16).astype(float)/32768
    if len(x)<160: return -99
    return max(20*np.log10(np.sqrt((x[i:i+800]**2).mean())+1e-9) for i in range(0,max(1,len(x)-800),400))
# 2) 클립 경계에 걸친 낱말
lost=[]   # (타임라인 시각, 낱말, 클립 안 최대 dB)
for c in C:
    for w in W:
        a,b=w['start'],w['end']
        if a<c['outPoint']<b and (c['outPoint']-a)>0.05:   # 끝에 걸침
            db=rms(a,c['outPoint']); tl=c['startTime']+a-c['inPoint']
            if db<-40: lost.append((tl,w['word'].strip(),round(db)))
        if a<c['inPoint']<b and (b-c['inPoint'])>0.05:     # 머리에 걸침
            db=rms(c['inPoint'],b); tl=c['startTime']
            if db<-40: lost.append((tl,w['word'].strip(),round(db)))
# 투영 낱말 (가운데 시각 기준)
PW=[]
for c in C:
    for w in W:
        m=(w['start']+w['end'])/2
        if c['inPoint']<=m<c['outPoint']: PW.append((c['startTime']+m-c['inPoint'],w['word'].strip()))
PW.sort()
log=[];out=[];check=[]
dropped=[]
if A.drop:
    for i,(a,e,x) in enumerate(Q):
        for tl,wd,db in lost:
            if not any(abs(tl-z)<=0.5 for z in A.drop): continue
            if a-0.3<=tl<=e+0.3:
                tok=x.split(); core=re.sub(r'[?.!,]','',wd)
                hit=[k for k,s in enumerate(tok) if re.sub(r'[?.!,]','',s)==core]
                if len(hit)==1: tok.pop(hit[0]); Q[i][2]=' '.join(tok); dropped.append((round(tl,2),wd,x))
for i,(a,e,x) in enumerate(Q):
    c=next((c for c in cuts if a+0.25<c<e-0.25),None)
    if c is None: out.append([a,e,x]);continue
    B=[w for s,w in PW if a-0.05<=s<c]; Af=[w for s,w in PW if c<=s<e-0.05]
    tok=x.split(); k=None; cl=lambda z: re.sub(r'[?.!,]','',z); TS={cl(z) for z in tok}
    B=[w for w in B if cl(w) in TS]; Af=[w for w in Af if cl(w) in TS]   # 이 줄 글자에 있는 낱말만 센다 (앞뒤 줄 낱말이 창에 섞임)
    nb,na=len(B),len(Af)
    if nb and na:
        if nb+na==len(tok): k=nb
        else:   # 수가 다르면 컷 앞 마지막 낱말을 글자에서 찾아 그 뒤에서 나눈다 (Whisper 시각이 늘어져 컷 뒤 첫 말이 빠지기 쉽다)
            cl=lambda z: re.sub(r'[?.!,]','',z)
            hit=[j+1 for j,s2 in enumerate(tok[:-1]) if cl(s2)==cl(B[-1])]
            if len(hit)!=1:
                hit=[j for j,s2 in enumerate(tok) if j>0 and cl(s2)==cl(Af[0])]
            if len(hit)==1: k=hit[0]
    if k:
        p,n=' '.join(tok[:k]),' '.join(tok[k:])
        if out and abs(out[-1][1]-a)<1e-6 and c-a<1.0 and len(out[-1][2])+1+len(p)<=20 and c-out[-1][0]<=4.5:
            out[-1][2]+=' '+p; out[-1][1]=c; log.append(f'{c:.2f} 앞줄에 붙이고 나눔 「{p}」 / 「{n}」')
        else: out.append([a,c,p]); log.append(f'{c:.2f} 나눔 「{p}」 / 「{n}」')
        out.append([c,e,n])
    elif nb and na:   # 못 나눔
        out.append([a,e,x]); check.append(f'{c:.2f} [확인 필요] 낱말 수가 안 맞아 못 나눔 「{x}」 (컷 앞 {nb} · 뒤 {na})')
    elif na and out:
        out[-1][1]=c; out.append([c,e,x]); log.append(f'{c:.2f} 시작을 컷으로 「{x}」')
    else:
        out.append([a,c,x]); log.append(f'{c:.2f} 끝을 컷으로 「{x}」')
        if i+1<len(Q): Q[i+1][0]=c
out=[q for q in out if q[2].strip()]
for k in range(len(out)-1):
    if out[k+1][0]!=out[k][1]: out[k+1][0]=out[k][1]
bad=[q for q in out if q[1]-q[0]<=0 or len(q[2])>20]
open(A.out,'w').write('\n\n'.join(f'{k+1}\n{fm(a)} --> {fm(e)}\n{x}' for k,(a,e,x) in enumerate(out))+'\n')
print(json.dumps({'cuts':len(cuts),'고친줄':len(log),'확인필요':check,'안들리는말':[(round(a,2),w,db) for a,w,db in lost],'뺀말':dropped,'규격위반':bad,'줄수':[len(Q),len(out)],'최단':round(min(e-a for a,e,_ in out),2)},ensure_ascii=False,indent=1))
print('\n'.join(log))
