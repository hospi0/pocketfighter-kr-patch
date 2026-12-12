# -*- coding: utf-8 -*-
"""OCR 결과(.txt) → 글자 그림 해시별 득표 → work/glyphs/ocr_votes.json"""
import json, os, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OCR = os.path.join(ROOT, 'work', 'ocr')
L = json.load(open(os.path.join(OCR, 'layout.json'), encoding='utf-8'))
P, RH, X0, Y0 = L['PITCH'], L['ROWH'], L['X0'], L['Y0']
votes = collections.defaultdict(collections.Counter)
for page in L['pages']:
    t = os.path.join(OCR, page['file'].replace('.png', '.txt'))
    if not os.path.exists(t): continue
    for ln in open(t, encoding='utf-8').read().splitlines():
        if not ln.strip(): continue
        txt, x, y, w, hh = ln.split('\t'); x, y, w, hh = map(float, (x, y, w, hh))
        r = int((y + hh / 2 - Y0) // RH)
        if not (0 <= r < len(page['rows'])): continue
        hs = page['rows'][r]['hs']
        n = len(txt)
        for i, ch in enumerate(txt):
            cx = x + w * (i + 0.5) / n
            c = int(round((cx - X0 - 4 - 32) / P))
            if 0 <= c < len(hs) and hs[c]: votes[hs[c]][ch] += 1
os.makedirs(os.path.join(ROOT, 'work', 'glyphs'), exist_ok=True)
json.dump({k: dict(v) for k, v in votes.items()}, open(os.path.join(ROOT, 'work', 'glyphs', 'ocr_votes.json'), 'w', encoding='utf-8'), ensure_ascii=False)
allh = set(h for p in L['pages'] for r in p['rows'] for h in r['hs'] if h)
amb = sum(1 for v in votes.values() if v.most_common(1)[0][1] < 0.6 * sum(v.values()))
print('글자 그림', len(allh), '· 표 받은', len(votes), '· 표 없음', len(allh - set(votes)), '· 1등 60% 미만', amb)
