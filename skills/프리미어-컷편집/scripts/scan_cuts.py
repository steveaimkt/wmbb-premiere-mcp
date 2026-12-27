# 컷 지점 전수 점검 · 앞뒤 프레임 차이 + 원본에서 건너뛴 길이 + 경계 소리 크기 + 앞뒤 말 (2026-11-21)
# 실행: python3 scan_cuts.py --src <원본.mp4> --tracks tracks.json --analysis analysis.json --out cuts.json
#   V1 클립이 모두 한 원본 파일일 때 쓴다 · 판정 기준은 SKILL.md STEP 3.7
import json, subprocess, sys, os, math, struct, argparse
ap = argparse.ArgumentParser(); [ap.add_argument(k, required=True) for k in ('--src', '--tracks', '--analysis', '--out')]; ARGS = ap.parse_args()
SRC = ARGS.src
T = json.load(open(ARGS.tracks))
cl = sorted(T['videoTracks'][0]['clips'], key=lambda c: c['startTime'])
W, Hh = 160, 90
def frame(t):
    r = subprocess.run(['ffmpeg','-v','error','-ss',f'{t:.3f}','-i',SRC,'-frames:v','1','-vf',f'scale={W}:{Hh},format=gray','-f','rawvideo','-'],capture_output=True)
    return r.stdout
def diff(a, b, x0=0, x1=W):
    s = n = 0
    for y in range(Hh):
        for x in range(x0, x1):
            s += abs(a[y*W+x] - b[y*W+x]); n += 1
    return s / n
def rms(t):
    r = subprocess.run(['ffmpeg','-v','error','-ss',f'{max(0,t-0.06):.3f}','-t','0.12','-i',SRC,'-map','0:a','-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout
    v = struct.unpack(f'<{len(r)//2}h', r[:len(r)//2*2]) or [0]
    m = math.sqrt(sum(x*x for x in v)/len(v)) or 1
    return round(20*math.log10(m/32768), 1)
A = json.load(open(ARGS.analysis))
words = [(w['start'], w['end'], w['word']) for s in A['segments'] for w in s.get('words') or []]
def ctx(a, b):
    return ' '.join(w for s, e, w in words if s >= a - 1e-3 and e <= b + 1e-3)
out = []
for i in range(len(cl) - 1):
    A_, B_ = cl[i], cl[i+1]
    fa, fb = frame(A_['outPoint'] - 1/24), frame(B_['inPoint'])
    out.append(dict(n=i+1, tl=round(B_['startTime'], 3), srcOut=round(A_['outPoint'], 3), srcIn=round(B_['inPoint'], 3),
        skip=round(B_['inPoint'] - A_['outPoint'], 2), dAll=round(diff(fa, fb), 1), dL=round(diff(fa, fb, 0, W//2), 1), dR=round(diff(fa, fb, W//2, W), 1),
        rmsOut=rms(A_['outPoint']), rmsIn=rms(B_['inPoint']),
        before=ctx(A_['outPoint'] - 2.5, A_['outPoint']), after=ctx(B_['inPoint'], B_['inPoint'] + 2.5),
        lenA=round(A_['duration'], 2), lenB=round(B_['duration'], 2)))
json.dump(out, open(ARGS.out, 'w'), ensure_ascii=False, indent=1)
print(len(out))
