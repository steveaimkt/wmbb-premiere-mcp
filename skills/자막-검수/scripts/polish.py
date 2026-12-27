# 자막 마무리 다듬기 · python3 polish.py <in.srt> <out.srt> [--max 20] [--cps 9] [--shift 0.35]
# make_srt2 다음에 돌린다 · 글자는 바꾸지 않고 줄 나누기 · 경계 시각만 고친다 · 1줄 · 20자 · 빈틈 0 은 그대로
# ① 6자 이하 줄은 앞이나 뒤 줄과 합친다 (합쳐 20자 이하 · 문장 끝 쪽으로)
# ② 초당 9자를 넘는 줄은 여유 있는 이웃 쪽으로 경계를 최대 0.35초 옮긴다 (이웃도 0.9초 · 초당 9자 안에서)
# ①-2 (꺼 둠) 짧은 줄 다시 끊기 · 시험에서 더 나빠짐
# ③ 4초 넘는 줄은 낱말 두 덩이로 나눈다 (각 6자 초과일 때만 · 시간은 글자 비율)
import re, sys, argparse
ap=argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out')
ap.add_argument('--max',type=int,default=20); ap.add_argument('--cps',type=float,default=9); ap.add_argument('--shift',type=float,default=0.35)
a=ap.parse_args()
def f(s): h,m,r=s.split(':'); return int(h)*3600+int(m)*60+float(r.replace(',','.'))
def ts(t):
    ms=round(t*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000); return f'{h:02}:{m:02}:{s:02},{ms:03}'
C=[]
for b in re.split(r'\n\s*\n',open(a.inp,encoding='utf-8-sig').read().strip()):
    L=b.splitlines(); x,y=L[1].split(' --> '); C.append([f(x),f(y),' '.join(L[2:]).strip()])
n=lambda s:len(s.replace(' ',''))
ln=lambda s:len(s)
cps=lambda c:n(c[2])/max(c[1]-c[0],.01)
SENT=('.','?','!','요','다','죠','니다')
log={'합침':0,'경계이동':0,'나눔':0}
# ①
i=0
while i<len(C):
    c=C[i]
    if n(c[2])<=6:
        cand=[]
        ok=lambda j:ln(C[j][2]+' '+C[j+1][2])<=a.max and C[j+1][1]-C[j][0]<=4.0
        if i>0 and ok(i-1): cand.append(i-1)
        if i+1<len(C) and ok(i): cand.append(i)
        if cand:
            # 문장이 이어지는 쪽 먼저 (앞 줄이 문장 끝이 아닌 쪽) · 같으면 짧아지는 쪽
            j=min(cand,key=lambda k:(C[k][2].endswith(SENT), ln(C[k][2])+ln(C[k+1][2])))
            C[j]=[C[j][0],C[j+1][1],C[j][2]+' '+C[j+1][2]]; del C[j+1]; log['합침']+=1; i=max(j-1,0); continue
    i+=1
# ①-2 못 합친 짧은 줄은 이웃 줄과 이어 붙인 뒤 끊는 자리를 다시 고른다 (두 줄 다 6자 초과 · 20자 이하 · 시간은 글자 비율)
GOOD=(',','.','?','고','데','서','면','니까','요','다','죠','는데','도','은','는','이','가','을','를','에')
def resplit(j):
    w=(C[j][2]+' '+C[j+1][2]).split(); t0,t1=C[j][0],C[j+1][1]; best=None
    for k in range(1,len(w)):
        l,r=' '.join(w[:k]),' '.join(w[k:])
        if n(l)>6 and n(r)>6 and ln(l)<=a.max and ln(r)<=a.max:
            sc=abs(n(l)-n(r))*0.3-(6 if l.endswith((',','.','?','요','다','죠')) else 3 if l.endswith(GOOD) else 0)
            if best is None or sc<best[0]: best=(sc,l,r)
    if not best: return False
    m=t0+(t1-t0)*n(best[1])/(n(best[1])+n(best[2]))
    C[j]=[t0,m,best[1]]; C[j+1]=[m,t1,best[2]]; return True
USE_RESPLIT=False   # 2026-11-22 시험: 「막 쓴단 말이죠 그러면」 「세팅을 / 했는데」 처럼 더 나빠져 끔 · 짧아도 말 한 덩이면 둔다
for i in range(len(C) if USE_RESPLIT else 0):
    if n(C[i][2])<=6:
        for j in ((i,i-1) if C[i][2].endswith(SENT) else (i-1,i)):   # 문장이 이어지는 쪽 먼저
            if 0<=j<len(C)-1 and resplit(j): log['다시끊음']=log.get('다시끊음',0)+1; break
# ②
for _ in range(1):   # 한 번만 · 반복하면 경계가 0.57초까지 쌓여 말과 어긋남
    for i,c in enumerate(C):
        if cps(c)<=a.cps: continue
        need=n(c[2])/a.cps-(c[1]-c[0])
        for k,side in ((i+1,'뒤'),(i-1,'앞')):
            if need<=0 or not(0<=k<len(C)): continue
            nb=C[k]; room=min(a.shift,(nb[1]-nb[0])-max(.9,n(nb[2])/a.cps))
            d=min(need,room)
            if d<=0.02: continue
            if side=='뒤': c[1]+=d; nb[0]+=d
            else: c[0]-=d; nb[1]-=d
            need-=d; log['경계이동']+=1
# ③
out=[]
for c in C:
    w=c[2].split()
    if c[1]-c[0]>4 and len(w)>=3:
        best=None
        for k in range(1,len(w)):
            l,r=' '.join(w[:k]),' '.join(w[k:])
            if n(l)>6 and n(r)>6:
                sc=abs(n(l)-n(r))-(8 if l.endswith((',','.','요','다','고','데','서','면')) else 0)
                if best is None or sc<best[0]: best=(sc,l,r)
        if best:
            m=c[0]+(c[1]-c[0])*n(best[1])/n(c[2]); out+= [[c[0],m,best[1]],[m,c[1],best[2]]]; log['나눔']+=1; continue
    out.append(c)
C=out
for i in range(len(C)-1): C[i][1]=C[i+1][0]   # 빈틈 0
bad={'20자초과':sum(ln(c[2])>a.max for c in C),'6자이하':sum(n(c[2])<=6 for c in C),'초당초과':sum(cps(c)>a.cps+0.05 for c in C),'4초초과':sum(c[1]-c[0]>4 for c in C),'0.7초미만':sum(c[1]-c[0]<.7 for c in C),'역순':sum(C[i][0]>=C[i][1] for i in range(len(C)))}
with open(a.out,'w',encoding='utf-8') as fo:
    for i,c in enumerate(C,1): fo.write(f'{i}\n{ts(c[0])} --> {ts(c[1])}\n{c[2]}\n\n')
print(len(C),'줄',log,bad)
