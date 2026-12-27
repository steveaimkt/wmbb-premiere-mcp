#!/usr/bin/env python3
"""완성된 SRT 를 다시 편집된 타임라인으로 옮긴다 (재전사 · 재교정 없이).

쓰는 때: 자막을 다 만든 뒤 사용자가 프리미어에서 컷을 더 잘랐을 때.
옛 타임라인 덤프(자막을 만들 때의 list_sequence_tracks · compact:false)와
지금 덤프를 받아, 큐마다 옛 시각 → 원본 소스 시각 → 새 시각으로 옮긴다.

- 클립을 **타임라인 순서대로** 짝짓는다. 소스 시각만으로 찾으면 콜드오픈처럼
  같은 소스가 두 번 쓰인 곳에서 큐가 엉뚱한 자리로 늘어난다 (실측 · 길이 0 큐 3개).
- 잘린 구간에 들어간 큐는 뺀다 (남은 길이 0.35초 미만 또는 원래의 40% 미만).
- 큐 사이 0.3초 미만 틈과 겹침은 앞 큐 끝을 다음 큐 시작에 붙인다 (공백 0 규격).

사용:
  python3 remap_srt.py <옛SRT> <옛덤프.json> <새덤프.json> <새SRT> [--end <새 길이 초>]
"""
import json, sys


def ts(t):
    h, m, x = t.split(':')
    return int(h) * 3600 + int(m) * 60 + float(x.replace(',', '.'))


def fmt(t):
    ms = round(t * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def v1(path):
    return json.load(open(path))['videoTracks'][0]['clips']


def pair(old, new):
    """옛 클립마다 새 클립 중 (앞 짝 이후) 소스가 겹치는 것들."""
    ov = lambda a, b: b['inPoint'] < a['outPoint'] - 1e-4 and b['outPoint'] > a['inPoint'] + 1e-4
    out, j = [], 0
    for c in old:
        k = j
        while k < len(new) and k < j + 3 and not ov(c, new[k]):
            k += 1
        got = []
        while k < len(new) and ov(c, new[k]):
            got.append(new[k]); k += 1
        if got:
            j = k
        out.append((c, got))
    return out


def main():
    a = sys.argv[1:]
    if len(a) < 4:
        print(__doc__); sys.exit(1)
    src, oldj, newj, dst = a[:4]
    new = v1(newj)
    end = float(a[a.index('--end') + 1]) if '--end' in a else max(c['endTime'] for c in new)
    P = pair(v1(oldj), new)

    def mapspan(s0, e0):
        out = []
        for c, got in P:
            x, y = max(s0, c['startTime']), min(e0, c['endTime'])
            if y - x <= 1e-4:
                continue
            p0, p1 = c['inPoint'] + x - c['startTime'], c['inPoint'] + y - c['startTime']
            for n in got:
                p, q = max(p0, n['inPoint']), min(p1, n['outPoint'])
                if q - p > 1e-4:
                    out.append((n['startTime'] + p - n['inPoint'], n['startTime'] + q - n['inPoint']))
        return out

    blocks = open(src, encoding='utf-8').read().strip().split('\n\n')
    res, drop = [], []
    for b in blocks:
        l = b.split('\n')
        s0, e0 = [ts(x) for x in l[1].split(' --> ')]
        txt = '\n'.join(l[2:])
        sp = mapspan(s0, e0)
        tot = sum(y - x for x, y in sp)
        if tot < .35 or tot < .4 * (e0 - s0):
            drop.append((round(s0, 2), txt)); continue
        res.append([min(x for x, _ in sp), max(y for _, y in sp), txt])
    res.sort()
    for i in range(len(res) - 1):
        if res[i][1] > res[i + 1][0] or res[i + 1][0] - res[i][1] < .3:
            res[i][1] = res[i + 1][0]
    res[-1][1] = min(res[-1][1], end)
    open(dst, 'w', encoding='utf-8').write('\n\n'.join(f"{i+1}\n{fmt(x)} --> {fmt(y)}\n{t}" for i, (x, y, t) in enumerate(res)) + '\n')

    short = [i + 1 for i, (x, y, _) in enumerate(res) if y - x < .3]
    print(f"{len(blocks)} → {len(res)}줄 · 뺀 줄 {len(drop)} · 0.3초 미만 {short} · 끝 {res[-1][1]:.3f} / 길이 {end:.3f}")
    for d in drop:
        print('  뺀 줄', d)
    sys.exit(1 if short or res[-1][1] > end + 1e-3 else 0)


if __name__ == '__main__':
    main()
