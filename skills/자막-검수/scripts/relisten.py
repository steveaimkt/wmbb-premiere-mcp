# 2차 듣기 · 자막 문장을 큰 모델(large-v3) + 용어 힌트로 다시 들어 「다르게 들린 곳」 만 표로 낸다 (2026-11-22)
# 실행 (faster-whisper 가 있는 파이썬 · 프리미어 MCP 의 PYTHON_PATH):
#   python3 relisten.py --src <원본 미디어> --analysis analysis.json --words "의심1,의심2" --prompt "제품 이름, 도구 이름, 사람 이름, …" --out relisten.md
#   --tracks <dump_tracks json> 편집본에 쓰인 원본 구간만 (전 구간 검수 기본 · 15분 편집본 ≈ 20분)
#   --range 70:80 원본 구간만 · --diff 같은 정도가 높아도 다른 낱말이 하나라도 있으면 낸다 (전 구간 검수용 · 2026-12-14 「모셔가는데」 처럼 한 낱말만 다른 곳은 0.85 기준에 안 걸린다)
#   --words 를 빼면 전 구간을 8초씩 나눠 비교한다 (14분 ≈ 15분 · CPU int8)
# 시각은 그대로 두고 글자 후보만 낸다 · 자동으로 바꾸지 않는다 · 고칠 것은 fixes.json 에 넣고 make_srt2.py 를 다시 돌린다
# ⚠️ 용어 힌트에 없는 낱말로 바뀐 곳이 더 믿을 만하다 (힌트에 끌려간 결과일 수 있음 · 예: 「클로드 앱」 은 힌트에 없는데 나왔다)
import json, sys, subprocess, argparse, difflib, re, tempfile, os
ap = argparse.ArgumentParser()
ap.add_argument('--src', required=True); ap.add_argument('--analysis', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--words', default=''); ap.add_argument('--range', default=''); ap.add_argument('--diff', action='store_true'); ap.add_argument('--tracks', default=''); ap.add_argument('--prompt', default=''); ap.add_argument('--model', default='large-v3')
a = ap.parse_args()
A = json.load(open(a.analysis)); A = json.loads(A) if isinstance(A, str) else A
w = [x for s in A['segments'] for x in (s.get('words') or [])]
if a.tracks:
    D = json.load(open(a.tracks)); C = [(c['inPoint'], c['outPoint']) for c in D['videoTracks'][0]['clips']]
    w = [x for x in w if any(i0 - 0.05 <= x['start'] <= o0 for i0, o0 in C)]
if a.range:
    r0, r1 = [float(x) for x in a.range.split(':')]
    w = [x for x in w if r0 <= x['start'] <= r1]
spans = []
if a.words:
    for k in [x.strip() for x in a.words.split(',') if x.strip()]:
        for i, x in enumerate(w):
            if k in x['word']:
                spans.append((k, w[max(0, i-5)]['start'], w[min(len(w)-1, i+5)]['end'], ' '.join(y['word'] for y in w[max(0, i-5):i+6])))
else:
    i = 0
    while i < len(w):
        j = i
        while j + 1 < len(w) and w[j+1]['end'] - w[i]['start'] < 8: j += 1
        spans.append(('', w[i]['start'], w[j]['end'], ' '.join(y['word'] for y in w[i:j+1]))); i = j + 1
from faster_whisper import WhisperModel
m = WhisperModel(a.model, device='cpu', compute_type='int8')
norm = lambda s: re.sub(r'[\s.,?!]', '', s)
rows = []
WAV = os.path.join(tempfile.mkdtemp(), 'relisten.wav')
def wdiff(old, new):
    A_, B_ = old.split(), new.split()
    sm = difflib.SequenceMatcher(None, [norm(x) for x in A_], [norm(x) for x in B_])
    return ' / '.join(f"{' '.join(A_[i1:i2]) or '∅'} → {' '.join(B_[j1:j2]) or '∅'}" for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal')
for k, s0, s1, old in spans:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{max(0, s0-0.3):.2f}', '-to', f'{s1+0.3:.2f}', '-i', a.src, '-map', '0:a', '-ac', '1', '-ar', '16000', WAV])
    segs, _ = m.transcribe(WAV, language='ko', initial_prompt=a.prompt or None, beam_size=5)
    new = ' '.join(x.text.strip() for x in segs)
    r = difflib.SequenceMatcher(None, norm(old), norm(new)).ratio()
    d = wdiff(old, new) if a.diff else ''
    if a.words or r < 0.85 or (a.diff and d): rows.append((s0, k, round(r, 2), old, new, d))
with open(a.out, 'w') as f:
    f.write(f'# 2차 듣기 ({a.model}) · 다르게 들린 곳 {len(rows)} / {len(spans)}\n\n| 원본 초 | 찾은 말 | 같은 정도 | 지금 (small) | 다시 들음 | 다른 낱말 |\n|---|---|---|---|---|---|\n')
    for s0, k, r, old, new, d in rows: f.write(f'| {s0:.1f} | {k} | {r} | {old} | {new} | {d} |\n')
print(len(rows), '/', len(spans), '→', a.out)
