# -*- coding: utf-8 -*-
"""미판독(손 확정·OCR 표 없음) 글자 그림 → 판독 시트 work/glyphs/review_NN.png + review.tsv(번호·해시·문맥)"""
import os, sys, collections, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from glyphs import all_lines, h, blank
from decode import votes, man, shape, ch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, 'work', 'glyphs')
ctx = {}; cells = {}; cnt = collections.Counter()
for name, line, f in all_lines():
    for i, x in enumerate(line):
        if x < len(f) and not blank(f[x]):
            k = h(f[x]); cells[k] = f[x]; cnt[k] += 1
            if k not in ctx:
                s = ''.join('　' if (y >= len(f) or blank(f[y])) else ('◆' if j == i else ch(h(f[y]))) for j, y in enumerate(line))
                ctx[k] = s
todo = [k for k in cells if k not in man and k not in votes]
todo.sort(key=lambda k: -cnt[k])
font = ImageFont.truetype('C:/Windows/Fonts/meiryo.ttc', 15)
def img(cell):
    a = np.frombuffer(cell, np.uint8); px = np.zeros(256, np.uint8); px[0::2] = a & 15; px[1::2] = a >> 4
    m = px.reshape(16, 16); g = np.where(m >= 2, 0, np.where(m == 1, 170, 255)).astype(np.uint8)
    return Image.fromarray(g).resize((64, 64), Image.NEAREST)
with open(os.path.join(G, 'review.tsv'), 'w', encoding='utf-8') as o:
    for n in range(0, len(todo), 40):
        sh = Image.new('L', (5 * 330, 8 * 100), 255); d = ImageDraw.Draw(sh)
        for j, k in enumerate(todo[n:n + 40]):
            x, y = (j % 5) * 330, (j // 5) * 100
            sh.paste(img(cells[k]), (x + 4, y + 4))
            no = n + j
            d.text((x + 74, y + 2), '#%d ×%d  %s' % (no, cnt[k], ' '.join(c for c, _ in shape[k][:3])), fill=0, font=font)
            d.text((x + 74, y + 26), ctx[k][:16], fill=0, font=font)
            d.text((x + 74, y + 48), ctx[k][16:32], fill=0, font=font)
            o.write('%d\t%s\t%s\n' % (no, k, ctx[k]))
        sh.save(os.path.join(G, 'review_%02d.png' % (n // 40)))
print('미판독', len(todo), '시트', (len(todo) + 39) // 40)
