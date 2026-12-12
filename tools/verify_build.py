# -*- coding: utf-8 -*-
"""빌드 결과 되읽기 그림 (12-11) — work/build 파일을 원래 해석기(glyphs)로 읽어 새 글꼴로 그림 → work/review/verify_<출처>.png
  python tools/verify_build.py"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import glyphs
_rd = glyphs.rd
def rd_build(n):
    p = os.path.join(ROOT, 'work', 'build', n)
    return open(p, 'rb').read() if os.path.exists(p) else _rd(n)
glyphs.rd = rd_build


def img(cell):
    a = np.frombuffer(cell, np.uint8); px = np.zeros(256, np.uint8); px[0::2] = a & 15; px[1::2] = a >> 4
    m = px.reshape(16, 16)
    return np.where(m == 0, 40, np.where(m == 1, 90, np.where(m == 2, 255, 200))).astype(np.uint8)


def draw(lines, name, maxw=19):
    H = len(lines) * 18 + 4; W = maxw * 16 + 4
    im = np.full((H, W), 20, np.uint8)
    for r, (line, f) in enumerate(lines):
        for i, x in enumerate(line[:maxw]):
            if x < len(f): im[2 + r * 18:2 + r * 18 + 16, 2 + i * 16:2 + i * 16 + 16] = img(f[x])
    Image.fromarray(im).resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(ROOT, 'work', 'review', 'verify_%s.png' % name))


if __name__ == '__main__':
    st = [(l, f) for n, l, f in glyphs.story()]
    draw(st[:30], 'story_a'); draw(st[300:330], 'story_b')
    sm = []
    for n, l, f in glyphs.selmes()[:12]:
        cur = []
        for x in l:
            if x == 0xFFFF: sm.append((cur, f)); cur = []
            else: cur.append(x)
        sm.append((cur, f))
    draw(sm, 'selmes', 17)
    draw([(l, f) for n, l, f in glyphs.pldlg()][:24], 'pldlg')
    ed = [(l, f) for n, l, f in glyphs.edits()]
    draw(ed[0:40], 'edits_a', 24); draw(ed[300:340], 'edits_b', 24); draw(ed[700:740], 'edits_c', 24)
    print('ok')
