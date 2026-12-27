# 3자 병합 · python3 merge3.py <base.srt> <ours.srt> <theirs.srt> <out.srt>
# base = 프리미어에 넣었던 SRT · ours = 이번에 고친 SRT · theirs = 사용자이 프리미어에서 고친 뒤 내보낸 SRT
# 사용자이 고친 줄은 그대로 두고, 안 건드린 줄에만 교정을 얹는다 · 줄은 가장 가까운 시작 시각(±0.15초)으로 맞춘다 · 둘 다 고친 줄은 사용자 것

import re, sys
def rd(p):
    out=[]
    for b in re.split(r'\n\s*\n', open(p,encoding='utf-8-sig').read().strip()):
        L=b.strip().splitlines()
        if len(L)<2: continue
        i=1 if '-->' in L[1] else 0
        a,z=[x.strip() for x in L[i].split('-->')]
        f=lambda s:(lambda h,m,r:int(h)*3600+int(m)*60+float(r.replace(',','.')))(*s.split(':'))
        out.append([f(a),f(z),' '.join(L[i+1:]).strip()])
    return out
def ts(t):
    ms=round(t*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'
base,ours,theirs,out=[rd(p) for p in sys.argv[1:4]]+[sys.argv[4]]
key=lambda c:round(c[0],1)
def near(L,t,tol=0.15):
    m=min(L,key=lambda c:abs(c[0]-t)); return m if abs(m[0]-t)<=tol else None

res=[];mine=[];typo=[];conf=[]
for c in theirs:
    b=near(base,c[0]); o=near(ours,c[0])
    if b is None: mine.append(('시각·나누기 변경',c)); res.append(c); continue
    if c[2]!=b[2]:
        mine.append((b[2],c))
        if o and o[2]!=b[2] and o[2]!=c[2]: conf.append((b[2],o[2],c[2],c[0]))
        res.append(c)
    elif o and o[2]!=b[2]:
        typo.append((b[2],o[2],c[0])); res.append([o[0],o[1],o[2]])
    else: res.append(c)
with open(out,'w',encoding='utf-8') as f:
    for i,c in enumerate(res,1): f.write(f'{i}\n{ts(c[0])} --> {ts(c[1])}\n{c[2]}\n\n')
fm=lambda t:f'{int(t//60)}:{t%60:04.1f}'
print(f'사용자 수정 {len(mine)} · 얹은 오타 교정 {len(typo)} · 겹침 {len(conf)} · 총 {len(res)}줄')
for b,c in mine: print('[사용자]',fm(c[0]),b,'→',c[2])
for b,o,t in typo: print('[오타]',fm(t),b,'→',o)
for b,o,c,t in conf: print('[겹침·사용자 것 유지]',fm(t),'원',b,'| 교정',o,'| 사용자',c)
