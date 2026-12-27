# 자막-검수 v2 · 문장 단위 점수 끊기 · 군말 정리 (2026-11-21 · make_srt.py 의 투영 · 교정 · 붙임 규칙을 그대로 쓴다)
# 실행: python3 make_srt2.py --tracks tracks-live.json --analysis analysis.json [--fixes fixes.json] --out "<편>_최종_<길이>.srt"
#   tracks  = list_sequence_tracks(compact:false) 저장본 (premiere scripts/dump_tracks.mjs) · 넣기 직전에 다시 뽑는다
#   fixes   = [["틀린말","고친말"], ...] 그 편 교정표 (여러 낱말 교정 가능)
import json, re, sys, os, argparse
_ap = argparse.ArgumentParser(); _ap.add_argument('--tracks', required=True); _ap.add_argument('--analysis', required=True)
_ap.add_argument('--fixes'); _ap.add_argument('--out', required=True)
_ap.add_argument('--fps', type=float, default=24, help='시퀀스 프레임 속도 · 29.97 이면 29.97 (2026-12-14 인터뷰 편 · 24 고정이라 추가)')
ARGS = _ap.parse_args()
FPS = 30000/1001 if abs(ARGS.fps-29.97)<0.01 else (60000/1001 if abs(ARGS.fps-59.94)<0.01 else (24000/1001 if abs(ARGS.fps-23.976)<0.01 else ARGS.fps))
T = json.load(open(ARGS.tracks))
A = json.load(open(ARGS.analysis))
FIX = json.load(open(ARGS.fixes)) if ARGS.fixes and os.path.exists(ARGS.fixes) else []
RX = [(x[0][3:], x[1]) for x in FIX if x[0].startswith('re:')]   # 정규식 규칙은 따로
FIX = [x for x in FIX if not x[0].startswith('re:')]
FIX = sorted(FIX, key=lambda x: -len(x[0]))   # 긴 교정부터 (여러 낱말 교정이 낱말 교정에 먹히지 않게)
END = T['verify']['measuredEndSec']
v1 = sorted(T['videoTracks'][0]['clips'], key=lambda c: c['startTime'])
NEW = []; acc = 0
for c in v1:
    a, b = round(c['inPoint']*FPS), round(c['outPoint']*FPS)
    assert abs(acc - round(c['startTime']*FPS)) <= 1, ('맵 어긋남', c)
    NEW.append((a, b, acc)); acc += b - a
assert abs(acc/FPS - END) < 1e-4, ('합계 불일치', acc/FPS, END)
for k in ('contiguous', 'avParity'):   # durationMatchesClips 는 자막 트랙이 있으면 false 가 정상
    assert T['verify'][k] is True, k
assert T['verify']['gapCount'] == 0

def fix(s, log):
    for bad, good in FIX:
        n = s.count(bad)
        if n: s = s.replace(bad, good); log[f'{bad}→{good}'] = log.get(f'{bad}→{good}', 0) + n
    return s

LOG1, LOG2 = {}, {}
# 1) 단어를 타임라인으로 투영 (단어 단위 · 겹침 기준 유령 제거)
toks = []
for s in A['segments']:
    for w in s.get('words') or []:
        sa, sb = w['start']*FPS, w['end']*FPS
        if sb <= sa: sb = sa + 1
        for a, b, c in NEW:
            lo, hi = max(sa, a), min(sb, b)
            if hi > lo:
                ov = hi - lo
                if ov/FPS < 0.12 and ov < 0.5*(sb - sa): continue   # 경계 유령
                toks.append([(c + lo - a)/FPS, (c + hi - a)/FPS, w['word'].strip()])
toks.sort()
# 같은 단어가 인접 두 구간에 쪼개져 들어간 것 병합
m = []
for t in toks:
    if m and t[2] == m[-1][2] and t[0] - m[-1][1] < 0.06: m[-1][1] = t[1]
    else: m.append(t)
toks = [t for t in m if t[2]]

NO_START = ("라고","라는","라며","라면","이라고","하면","하고","해서","되니까","되면","때문에","니까","는데",
            "지만","거든요","잖아요","습니다","입니다","거죠","건데","든지","든가","면서","하는","거예요","것 같아요","같아요","있어요","있는")
NO_END = {"그","저","좀","뭐","이제","약간","사실","또","그리고","그래서","근데","그런데","그러면","그럼","만약에","예를",
          "왜냐하면","그러니까","아니면","혹은","일단","이런","그런","저런","딱","막","되게","진짜","너무","제가","저는","저도","저희가","저희는","저희도","우리가","내가","나는","많이","잘","안","못","다","계속","바로","다시","엄청","정말","완전","조금","같이","함께","먼저","아직","이미","꼭","제일","특히",
          "어","아","음","뭔가","한","이","그거","이거","저거","가장","더","그냥","되게","이렇게","그렇게","어떤"}
def bare(w): return re.sub(r'[?.!,]', '', w)
# 2) 원자 만들기 (토큰 목록을 같이 들고 다닌다 · 의존명사 앞에서 자르지 않기 위해)
DEP = re.compile(r'^(거|것|수|때|데|줄|적|뿐|듯|만큼|대로|채|척|정도|중)(들|를|을|는|은|가|이|도|만|에|에서|예요|에요|이에요|이죠|죠|고|야|지|라|라고|라는|니까|든|요|로|으로|부터|까지|가지고)*$|^(게|걸|건|걸요|게요|건데|거든요|겁니다|거예요|거죠)$')
def glue(w): return bool(DEP.match(bare(w)))   # 앞말에 붙어야 하는 말 (촬영한 거를 · 할 수 · 같은 것)
AFTER = re.compile(r'^(같아서|같아요|같고|같은데|같은|같습니다|같다|같이|있다|있는|있는데|있어요|있고|있을|있을까|있지|있어서|있습니다|있잖아요|있죠|있으니까|없다|없는|없는데|없어요|없고|없습니다|없잖아요|밖에)')
AUX_GO = re.compile(r'^(있|싶|계시|계신|계세|계셨)')            # 배우고 있습니다 · 만들고 싶었어요
AUX_EO = re.compile(r'^(주|줘|줬|드리|드려|드렸|드릴|놓|놨|두|뒀|버리|버렸|봐|봤|보|있)')  # 써 주다 · 해 봤어요
def gl(prev, w):
    p, b = bare(prev), bare(w)
    if glue(w) or (glue(prev) and AFTER.match(b)): return True   # 쓰시는 것 같아서 · 할 수 있는데
    if p.endswith('고') and len(p) >= 2 and AUX_GO.match(b): return True
    if re.search(r'(아|어|여|해|워|와|줘|봐|써|놔|둬|져|겨|려|셔)$', p) and len(p) >= 2 and AUX_EO.match(b) and p not in NO_END: return True
    return False

# ── v2 ① 여러 낱말 교정을 토큰 열에서 (자막 경계를 넘는 교정도 잡는다)
def apply_multi(toks, log):
    # 토큰을 한 줄로 이어 붙여 글자 단위로 찾는다 (구두점이 붙은 낱말 · 낱말 일부도 잡는다)
    for bad, good in FIX:
        if ' ' not in bad: continue
        while True:
            text = ''; owner = []
            for k, t in enumerate(toks):
                if k: text += ' '; owner.append(None)
                text += t[2]; owner += [k] * len(t[2])
            p = text.find(bad)
            if p < 0: break
            ks = [o for o in owner[p:p+len(bad)] if o is not None]; i, j = ks[0], ks[-1]
            st = text.index(toks[i][2], sum(len(toks[k][2]) + 1 for k in range(i)))
            seg = text[st:st + sum(len(toks[k][2]) + 1 for k in range(i, j + 1)) - 1]
            rel = p - st; new = seg[:rel] + good + seg[rel + len(bad):]
            ws = new.split(); a_, b_ = toks[i][0], toks[j][1]; stp = (b_ - a_) / max(1, len(ws))
            toks[i:j+1] = [[a_ + k*stp, a_ + (k+1)*stp, w] for k, w in enumerate(ws)]
            log[f'{bad}→{good}'] = log.get(f'{bad}→{good}', 0) + 1
            if good.find(bad) >= 0: break
    return toks
toks = apply_multi(toks, LOG2)   # 여러 낱말 교정 먼저
for t in toks: t[2] = fix(t[2], LOG1)   # 그다음 낱말 하나 교정
# 한 낱말 교정 중 띄어쓰기 생긴 것(캡쳐뜨고→캡처 뜨고)은 토큰을 나눈다
tt = []
for t in toks:
    ws = t[2].split()
    if len(ws) > 1:
        st = (t[1] - t[0]) / len(ws); tt += [[t[0] + k*st, t[0] + (k+1)*st, w] for k, w in enumerate(ws)]
    else: tt.append(t)
toks = tt

# ── v2 ② 군말 정리 (자막만 · 소리는 그대로)
FILL = {'어', '음', '어,', '음,', '어.', '음.'}
DROP = {'filler': 0, 'dup이제': 0, '그/뭐 이제': 0}
clean = []
for i, t in enumerate(toks):
    w = t[2]
    if w in FILL: DROP['filler'] += 1; continue
    nxt = toks[i+1][2] if i + 1 < len(toks) else ''
    if bare(w) in ('그', '뭐') and bare(nxt) == '이제' and toks[i+1][0] - t[1] < 0.5: DROP['그/뭐 이제'] += 1; continue
    if bare(w) == '이제' and clean and (re.search(r'(고|는데|니까|서|면|요|다|죠|[?.!,])$', clean[-1][2]) or bare(clean[-1][2]) in ('그','뭐','좀','막','약간','사실','그래서','그리고','근데','그런데','저도','제가','저희가')) and t[0] - clean[-1][1] < 1.0: DROP['dup이제'] += 1; continue
    if bare(w) == '이제' and any(bare(x[2]) == '이제' and t[0] - x[1] < 2.5 for x in clean[-4:]): DROP['dup이제'] += 1; continue
    clean.append(t)
toks = clean

# ── v2 ③ 끊는 자리 점수 (낮을수록 좋다)
GOOD_END = re.compile(r'(요|다|죠|까)$')
LINK_END = re.compile(r'(고|는데|니까|으니까|어서|아서|해서|면서|지만|는데요|거든요|잖아요|면|며|서|든지)$')
JOSA_END = re.compile(r'(을|를|은|는|이|가|에|에서|로|으로|도|과|와|랑|한테|에게|부터|까지|만)$')
MOD_END = re.compile(r'(한|할|된|될|인|던|하는|되는|있는|없는|같은|쓰는|하던|했던|가장|어떤|이런|그런|저런|모든|다른|여러|큰|좋은|전용|외|의|모르는|아는|원하는|싶은)$')
STICK = {'충분히','매번','거의','어디','몇','각','모든','일요일','확','계속','바로','다시','이렇게','그렇게','어떻게','왜','어쨌든','아무래도','완전','진짜','정말','엄청','되게','너무','많이','잘','다','안','못','같이','함께','특히','한번','먼저','아직','이미','다른','여러','제','우리','저희','내'}
def bcost(i):   # toks[i] 뒤에서 끊을 때
    p, n = toks[i][2], toks[i+1][2]; bp, bn = bare(p), bare(n); gap = toks[i+1][0] - toks[i][1]
    c = 0.0
    if re.search(r'[?.!]$', p): c -= 4
    elif p.endswith(','): c -= 2
    elif GOOD_END.search(bp): c -= 3
    elif LINK_END.search(bp): c -= 2
    elif JOSA_END.search(bp): c += 1.5
    else: c += 3.5
    if bp in NO_END: c += 6
    if bp in STICK: c += 5
    if bn in ('네', '네,'): c -= 3        # 상대의 대답 「네」 는 새 자막으로
    if bp in ('네', '네,') and not re.search(r'[.,]$', p): c += 1
    if gl(p, n): c += 12
    if bn.startswith(NO_START) and bn in NO_START: c += 4
    if MOD_END.search(bp) and not JOSA_END.search(bp): c += 3
    if gap >= 0.4: c -= 1.5
    if gap >= 0.25: c -= 0.5
    return c
def seg_cost(a, b):   # toks[a..b] 한 자막
    txt = ' '.join(t[2] for t in toks[a:b+1]); L = len(txt); d = toks[b][1] - toks[a][0]
    if L > 20: return None
    for k in range(a, b):
        if toks[k+1][0] - toks[k][1] >= 1.0: return None      # 1초 넘는 쉼은 반드시 끊는다
    c = 0.0
    if L <= 6: c += 8
    elif L <= 9: c += 2
    if d < 0.9: c += 6
    if d > 4.0: c += 4 + (d - 4.0) * 2
    nchar = len(txt.replace(' ', ''))
    if d > 0 and nchar / max(d, 0.3) > 9: c += 3
    c += abs(15 - L) * 0.05
    return c
INF = float('inf'); N = len(toks)
best = [INF] * (N + 1); prv = [-1] * (N + 1); best[0] = 0
for j in range(1, N + 1):          # 자막이 toks[j-1] 에서 끝남
    for i in range(j - 1, -1, -1):  # toks[i..j-1]
        if len(' '.join(t[2] for t in toks[i:j])) > 20: break
        sc = seg_cost(i, j - 1)
        if sc is None: continue
        bc = bcost(j - 1) if j < N else 0
        v = best[i] + sc + bc
        if v < best[j]: best[j] = v; prv[j] = i
cuts = []; j = N
while j > 0:
    i = prv[j]; assert i >= 0, ('분할 실패', j)
    cuts.append([toks[i][0], toks[j-1][1], ' '.join(t[2] for t in toks[i:j])]); j = i
cues = cuts[::-1]
for q in cues:
    for pat, rep in RX:   # 교정표의 "re:" 규칙 · 줄 단위 정규식 (예: ["re:홍길(?!동)", "홍길동"] · 이름 뒤 글자가 잘린 경우)
        t0 = q[2]; q[2] = re.sub(pat, rep, q[2])
        if q[2] != t0: LOG2[f're:{pat}→{rep}'] = LOG2.get(f're:{pat}→{rep}', 0) + 1
    q[2] = re.sub(r'[.,]$', '', q[2]).strip()
# 한 낱말 교정은 이미 토큰에서 했다 · 줄 끝 마침표 · 쉼표 제거
# 4) 공백 0 · 시퀀스 끝 제한
for i in range(len(cues) - 1):
    cues[i][1] = cues[i+1][0]
cues[-1][1] = min(max(cues[-1][1], cues[-1][0] + 1.2), END)
def tc(x):
    ms = round(x*1000); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'
# 5) QC
qc = dict(겹침=0, 역순=0, 길이0=0, 시퀀스초과=0, 여러줄=0, 초과20자=0, 짧음07=0)
for i, q in enumerate(cues):
    if q[1] <= q[0]: qc['길이0'] += 1
    if q[1] > END + 1e-6: qc['시퀀스초과'] += 1
    if '\n' in q[2]: qc['여러줄'] += 1
    if len(q[2]) > 20: qc['초과20자'] += 1
    if q[1] - q[0] < 0.7: qc['짧음07'] += 1
    if i and q[0] < cues[i-1][1] - 1e-6: qc['겹침'] += 1
    if i and q[0] < cues[i-1][0]: qc['역순'] += 1
gaps = sum(1 for i in range(len(cues)-1) if cues[i+1][0] - cues[i][1] > 1e-6)
name = ARGS.out
with open(name, 'w') as f:
    for i, q in enumerate(cues, 1): f.write(f'{i}\n{tc(q[0])} --> {tc(q[1])}\n{q[2]}\n\n')
with open(name + '.txt', 'w') as f:
    for q in cues: f.write(f'({int(q[0]//60)}:{q[0]%60:05.2f}) {q[2]}\n')
print(json.dumps(dict(큐=len(cues), 끝=cues[-1][1], 시퀀스=END, qc=qc, 쉼구간=gaps,
      평균=round(sum(q[1]-q[0] for q in cues)/len(cues), 2), 교정1=LOG1, 교정2=LOG2), ensure_ascii=False))
