# -*- coding: utf-8 -*-
"""화면(VRAM 프레임 버퍼)의 글자 → 글꼴판 칸 번호(모양 대조). 조사용.
  python tools/screen_codes.py <스테이트> [판X0=736] [판Y0=0] [열수=34]"""
import sys, numpy as np
sys.path.insert(0, 'tools')
from render_text import sheet_cells
st = sys.argv[1]; x0 = int(sys.argv[2]) if len(sys.argv) > 2 else 736
y0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0; nc = int(sys.argv[4]) if len(sys.argv) > 4 else 34
vp = 'work/states/x/%s/vram.bin' % st
v = np.frombuffer(open(vp, 'rb').read(), '<u2').reshape(512, 1024)
r = (v & 31); g = (v >> 5) & 31; b = (v >> 10) & 31
lum = (r + g + b)[0:256, 0:384]
cells = sheet_cells(vp, x0, y0, nc)
# 글자 몸통 = 판에서 가장 많이 쓰인 비영 색 둘을 뺀 «밝은 색» — 단순히 비영 전체로 모양 비교
bright = lum >= 75
hits = []
for idx, c in cells.items():
    m = c >= 3                       # 그림자(1·2) 뺀 몸통
    if m.sum() < 8: continue
    H, W = bright.shape
    from numpy.lib.stride_tricks import sliding_window_view
    win = sliding_window_view(bright, (16, 16))
    score = (win == m).all(axis=(2, 3))
    for y, x in zip(*np.nonzero(score)):
        hits.append((y, x, idx))
hits.sort()
rows = {}
for y, x, idx in hits: rows.setdefault(y, []).append((x, idx))
for y in sorted(rows):
    print(y, ' '.join('%d:%X' % (x, i) for x, i in sorted(rows[y])))
