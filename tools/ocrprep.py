# -*- coding: utf-8 -*-
"""OCR 그림: 글 줄을 게임 글꼴(몸통 = 색 2 이상, 색 1 은 그림자) 4배로 흰 바탕에 그린다 → work/ocr/img_NNNN.png + layout.json"""
import os, json, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from glyphs import all_lines, h, blank
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'work', 'ocr'); os.makedirs(OUT, exist_ok=True)
S, PITCH, ROWH, MAXC, ROWS = 4, 72, 96, 28, 100
def glyph_img(cell):
    a = np.frombuffer(cell, np.uint8)
    px = np.zeros(256, np.uint8); px[0::2] = a & 15; px[1::2] = a >> 4
    return (px.reshape(16, 16) >= 2)
rows = []
for name, line, f in all_lines():
    cells = [f[x] if x < len(f) else None for x in line]
    for k in range(0, len(cells), MAXC):
        part = cells[k:k + MAXC]
        if sum(1 for c in part if c is not None and not blank(c)) >= 2: rows.append((name, part))
layout = []
for ii in range(0, len(rows), ROWS):
    chunk = rows[ii:ii + ROWS]
    img = np.full((ROWH * len(chunk) + 40, PITCH * MAXC + 80), 255, np.uint8)
    lay = []
    for r, (name, part) in enumerate(chunk):
        hs = []
        for c, cell in enumerate(part):
            if cell is None or blank(cell): hs.append(None); continue
            g = np.kron(glyph_img(cell), np.ones((S, S), bool))
            y = 20 + r * ROWH; x = 40 + c * PITCH + 4
            img[y:y + 64, x:x + 64][g] = 0
            hs.append(h(cell))
        lay.append({'name': name, 'hs': hs})
    fn = 'img_%04d.png' % (ii // ROWS)
    Image.fromarray(img).save(os.path.join(OUT, fn))
    layout.append({'file': fn, 'rows': lay})
json.dump({'S': S, 'PITCH': PITCH, 'ROWH': ROWH, 'X0': 40, 'Y0': 20, 'pages': layout}, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('줄', len(rows), '그림', len(layout))
