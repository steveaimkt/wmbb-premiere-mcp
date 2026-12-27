import numpy as np,wave,json,sys
# 쓰기: python3 fix_timing.py <최종.srt>  (같은 폴더에 timeline.wav · align.json)
w=wave.open('timeline.wav');x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768
st=0.02; n=len(x)//320
db=np.array([20*np.log10(np.sqrt((x[i*320:(i+1)*320]**2).mean())+1e-9) for i in range(n)])
sp=db>-40
def speech_at(t,dur=0.12):  # t부터 dur 동안 계속 말소리
    i=int(t/st); k=int(dur/st); return sp[i:i+k].all()
def onset_after(t,lim):
    i=int(t/st)
    while i*st<lim:
        if speech_at(i*st): return i*st
        i+=1
    return None
rows=json.load(open('align.json'))
SRT=sys.argv[1]
def ts(s):
    h,m,se=s.split(':');return int(h)*3600+int(m)*60+float(se.replace(',','.'))
def fm(t):
    ms=round(t*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000);return f'{h:02}:{m:02}:{s:02},{ms:03}'
cues=[]
for b in open(SRT).read().strip().split('\n\n'):
    l=b.split('\n');a,e=l[1].split(' --> ');cues.append([ts(a),ts(e),' '.join(l[2:])])
log=[]
for k in range(1,len(cues)):
    b=cues[k][0]
    if cues[k][2].startswith('(') or cues[k-1][2].startswith('('): continue
    if abs(cues[k-1][1]-b)>1e-3: continue
    # A: 다음 자막이 침묵 중에 먼저 뜸
    bb=b
    if speech_at(b,0.06):   # 앞 말 꼬리가 0.5초 안에 끝나고 0.4초 넘게 조용하면 그 뒤에서 찾는다
        i=int(b/st)
        while i*st<b+0.5 and sp[i]: i+=1
        if i*st<b+0.5 and not sp[i:i+20].any(): bb=i*st
    if not speech_at(bb,0.06):
        o=onset_after(bb,min(bb+3.5,cues[k][1]-0.6))
        if o and o-b>0.4:
            nb=round(max(b,o-0.25),3); log.append((k+1,"A",b,nb,cues[k][2])); cues[k-1][1]=nb; cues[k][0]=nb; continue
    # B: 다음 자막 말이 이미 시작됐는데 늦게 뜸 (medium 시작 시각과 소리 시작이 맞을 때만)
    ms=rows[k][3]
    if ms is not None and b-ms>0.3:
        i=int(b/st); j=i
        while j>i-int(1.6/st) and sp[j-1]: j-=1   # 말 덩어리 시작
        # 그 앞이 0.2초 이상 조용해야 함
        q=(~sp[max(0,j-10):j]).all()
        o=j*st
        if q and abs(o-ms)<0.45 and b-o>0.3 and o>cues[k-1][0]+0.7:
            nb=round(o-0.08,3); log.append((k+1,'B',b,nb,cues[k][2])); cues[k-1][1]=nb; cues[k][0]=nb
json.dump(log,open('timing-log.json','w'),ensure_ascii=False)
open('timing-fixed.srt','w').write('\n\n'.join(f'{i+1}\n{fm(a)} --> {fm(e)}\n{t}' for i,(a,e,t) in enumerate(cues))+'\n')
print('A(일찍 뜸 → 말 시작에 맞춤)',sum(r[1]=='A' for r in log),'B(늦게 뜸)',sum(r[1]=='B' for r in log))
for r in log: print(f'#{r[0]} {r[1]} {r[2]:.2f}→{r[3]:.2f} ({r[3]-r[2]:+.2f}) {r[4]}')
mn=min(e-a for a,e,t in cues); print('최단',round(mn,2),'역순',sum(e<=a for a,e,t in cues),'겹침',sum(cues[i][0]<cues[i-1][1]-1e-3 for i in range(1,len(cues))),'빈칸',sum(cues[i][0]>cues[i-1][1]+1e-3 for i in range(1,len(cues))))
