#!/usr/bin/env python3
"""대기 화면 빈칸 처리 (2026-12-19 · 시연 편 두 편에서 정립)

시연 영상은 컷편집에서 대기 구간을 자를 때 「말 끝 1.2초 + 다시 말하기 전 4초」를 남긴다.
그 5초 동안 앞 문장 자막이 길게 남거나(줄이면) 자막 없는 빈칸이 된다. 이 스크립트가 세 단계를 한다.

  1) trim   : 4.5초 넘는 말 자막의 끝을 실제 소리가 끝난 곳 + 0.5초로 당긴다 (글자는 안 바꿈)
              낱말 시각은 대기 구간까지 늘어져 있어 믿지 않고, 원본 소리(-38dB)로 잰다
  2) gaps   : 자막 없는 구간(기본 2초 이상)을 찾고 구간마다 끝 1초 전 원본 화면을 뽑아 모음 그림을 만든다
              → 사람이(에이전트가) 그림을 보고 무엇을 하는 중인지 문구를 쓴다
  3) insert : gaps.json 의 "text" 를 채운 뒤 빈칸에 괄호 설명 자막 「(GPT가 첫 카드를 그리는 중)」 을 넣는다

  python3 wait_gaps.py trim   --srt in.srt --tracks tracks-live.json --wav cut.wav --out out.srt
  python3 wait_gaps.py gaps   --srt out.srt --tracks tracks-live.json --src 원본.mp4 --dir desc [--min 2.0]
  python3 wait_gaps.py insert --srt out.srt --gaps desc/gaps.json --out 설명.srt

규칙: 설명은 괄호 · 20자 이내 · 「~하는 중」 · 화면에 보이는 일만 (지어내지 않음) · 앞 여백 · 끝 여백은 넣지 않는다
      insert 뒤 말 자막 글자가 그대로인지 스크립트가 확인한다
"""
import argparse, json, subprocess, sys, wave
import numpy as np

def pt(s):
    h, m, r = s.split(':'); a, b = r.split(','); return int(h)*3600 + int(m)*60 + int(a) + int(b)/1000
def ts(x):
    ms = round(x*1000); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"
def read(p):
    out = []
    for b in open(p, encoding='utf-8').read().strip().split('\n\n'):
        l = b.split('\n'); a, e = [pt(x) for x in l[1].split(' --> ')]; out.append([a, e, '\n'.join(l[2:])])
    return out
def write(p, cues):
    open(p, 'w', encoding='utf-8').write('\n\n'.join(f"{k+1}\n{ts(a)} --> {ts(b)}\n{t}" for k, (a, b, t) in enumerate(cues)) + '\n')
def clips(p):
    return json.load(open(p))['videoTracks'][0]['clips']
def to_src(C, t):
    for c in C:
        if c['startTime'] - 1e-3 <= t < c['endTime']: return c['inPoint'] + (t - c['startTime'])

ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=['trim', 'gaps', 'insert'])
ap.add_argument('--srt', required=True); ap.add_argument('--tracks'); ap.add_argument('--wav'); ap.add_argument('--src')
ap.add_argument('--dir', default='desc'); ap.add_argument('--gaps'); ap.add_argument('--out'); ap.add_argument('--min', type=float, default=2.0)
a = ap.parse_args(); cues = read(a.srt)

if a.mode == 'trim':
    C = clips(a.tracks); w = wave.open(a.wav); sr = w.getframerate()
    A = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    def db(t):
        s = to_src(C, t)
        if s is None: return -99
        x = A[int(s*sr):int((s+.05)*sr)]; return 20*np.log10(np.sqrt((x**2).mean()) + 1e-9)
    n = 0
    for c in cues:
        s, e, t = c
        if e - s <= 4.5 or t.startswith('('): continue
        last, run = s + .8, 0
        for x in np.arange(s, e, .05):
            if db(x) > -38: last, run = x, 0
            else:
                run += .05
                if run >= 1.0 and x > s + .8: break
        ne = min(e, last + .5)
        if ne < e - .3: c[1] = max(ne, s + .8); n += 1; print(f"줄임 {t} {e-s:.1f}s → {c[1]-s:.1f}s")
    write(a.out, cues); print('줄인 줄', n)

elif a.mode == 'gaps':
    import os; os.makedirs(a.dir, exist_ok=True); C = clips(a.tracks)
    G = [(cues[i][1], cues[i+1][0]) for i in range(len(cues)-1) if cues[i+1][0] - cues[i][1] >= a.min]
    out = []
    for i, (s, e) in enumerate(G):
        f = f'{a.dir}/g{i:02d}.png'; src = to_src(C, e - 1.0)
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(src), '-i', a.src, '-frames:v', '1', '-vf', 'scale=960:-1', f])
        out.append({'i': i, 'start': round(s, 3), 'end': round(e, 3), 'frame': f, 'text': ''})
    for k in range(0, len(out), 6):
        grp = out[k:k+6]; args = []
        for g in grp: args += ['-i', g['frame']]
        lay = '|'.join(f'{(j%2)*960}_{(j//2)*540}' for j in range(len(grp)))
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y'] + args + ['-filter_complex',
            ''.join(f'[{j}:v]' for j in range(len(grp))) + f'xstack=inputs={len(grp)}:layout={lay}:fill=white', f'{a.dir}/sheet{k//6}.png'])
    json.dump(out, open(f'{a.dir}/gaps.json', 'w'), ensure_ascii=False, indent=1)
    for g in out: print(f"{g['i']:02d} {int(g['start']//60)}:{g['start']%60:05.2f} {g['end']-g['start']:.1f}s")
    print(f'빈칸 {len(out)}곳 · 모음 그림 {a.dir}/sheet*.png · 문구는 {a.dir}/gaps.json 의 text 에')

else:
    G = json.load(open(a.gaps)); before = [t for _, _, t in cues]
    for g in G:
        t = g['text'].strip()
        if not t: continue
        if not t.startswith('('): t = f'({t})'
        if len(t) > 20: sys.exit(f'20자 넘음: {t}')
        cues.append([g['start'], g['end'], t])
    cues.sort(key=lambda c: c[0])
    bad = [i for i in range(len(cues)-1) if cues[i][1] > cues[i+1][0] + 1e-3]
    if bad: sys.exit(f'겹침 {bad}')
    if [t for _, _, t in cues if not (t.startswith('(') and t not in before)] != before: sys.exit('말 자막 글자가 달라짐')
    write(a.out, cues); print('넣은 설명', sum(1 for g in G if g['text'].strip()), '· 전체', len(cues))
