# -*- coding: utf-8 -*-
"""표 없는 글자 그림 → 일본어 글꼴(MS 고딕) 모양 대조 후보 3개. JIS X 0208 전체(cp932 2바이트)."""
import json, os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from glyphs import all_lines, h, blank
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def body(cell):
    a = np.frombuffer(cell, np.uint8); px = np.zeros(256, np.uint8); px[0::2] = a & 15; px[1::2] = a >> 4
    return (px.reshape(16, 16) >= 2).astype(float)
def norm(m):
    m = m - m.mean(); s = np.sqrt((m * m).sum()); return m / s if s else m
chars = []
for b1 in list(range(0x81, 0xA0)) + list(range(0xE0, 0xEB)):
    for b2 in range(0x40, 0xFD):
        try: c = bytes([b1, b2]).decode('cp932')
        except UnicodeDecodeError: continue
        if len(c) == 1: chars.append(c)
font = ImageFont.truetype('C:/Windows/Fonts/msgothic.ttc', 14)
tmpl = []
for c in chars:
    im = Image.new('L', (16, 16), 0); ImageDraw.Draw(im).text((1, 1), c, fill=255, font=font)
    a = (np.array(im) > 100).astype(float)
    if a.sum() == 0: continue
    tmpl.append((c, norm(a)))
T = np.stack([t for _, t in tmpl]).reshape(len(tmpl), -1); C = [c for c, _ in tmpl]
votes = json.load(open(os.path.join(ROOT, 'work', 'glyphs', 'ocr_votes.json'), encoding='utf-8'))
cells = {}
for _, line, f in all_lines():
    for x in line:
        if x < len(f) and not blank(f[x]): cells[h(f[x])] = f[x]
out = {}
for k, cell in cells.items():
    v = norm(body(cell)).ravel()
    best = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            vv = norm(np.roll(np.roll(body(cell), dy, 0), dx, 1)).ravel()
            sc = T @ vv; best.append(sc)
    sc = np.max(best, 0); top = np.argsort(-sc)[:5]
    out[k] = [(C[i], round(float(sc[i]), 3)) for i in top]
json.dump(out, open(os.path.join(ROOT, 'work', 'glyphs', 'shape.json'), 'w', encoding='utf-8'), ensure_ascii=False)
agree = sum(1 for k, v in votes.items() if k in out and max(v, key=v.get) == out[k][0][0])
print('모양 대조', len(out), '· OCR 1등과 일치', agree, '/', len(votes))
