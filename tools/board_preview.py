# -*- coding: utf-8 -*-
"""이름 입력판 미리보기 (12-12) — 원본 | 빌드(work/build) 의 0·1·3쪽 판과 특수 이름·쪽 이름표를 실제 글꼴 칸으로 그림
  → work/review/board_preview.png      python tools/board_preview.py"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from pac import parse
import board_kr as bk

def rd(n, build):
    p = os.path.join(ROOT, 'work', 'build' if build else 'iso', n)
    if build and not os.path.exists(p): p = os.path.join(ROOT, 'work', 'iso', n)
    return open(p, 'rb').read()

def font(build):
    d = rd('PLAYER_EDIT.PAC', build)
    for t, o, s in parse(d)[2]:
        if t == 0x10B: return [d[o + 128 * k:o + 128 * k + 128] for k in range(s // 128)]

PAL = np.array([[40, 70, 190], [255, 250, 240]] + [[230 - 8 * i, 150 - 6 * i, 70] for i in range(13)] + [[30, 25, 35]], np.uint8)   # 0 바탕 · 1 몸통(흰) · 2~14 테두리 · 15 그림자(0x10B, 12-12 확인)
def cell_img(c):
    a = np.frombuffer(c, np.uint8); px = np.zeros(256, np.uint8); px[0::2] = a & 15; px[1::2] = a >> 4
    return PAL[px.reshape(16, 16)]

FNT = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 13)
TAG = {0xF0: '진행', 0xF1: '뒤로', 0xF2: '끝', 0xF3: '영숫', 0xF4: '→1쪽', 0xF5: '→0쪽', 0xF7: '취소'}

def page_img(d, f, page):
    base = bk.PAGE0 + bk.PAGE_STRIDE * page
    S = 3; im = Image.new('RGB', (15 * 18 * S, 6 * 18 * S), (20, 30, 90)); dr = ImageDraw.Draw(im)
    for r in range(6):
        for c in range(15):
            v = d[base + 15 * r + c]; x, y = c * 18 * S, r * 18 * S
            if 0 < v < 0xF0:
                g = Image.fromarray(cell_img(f[v])).resize((16 * S, 16 * S), Image.NEAREST); im.paste(g, (x, y))
            elif v >= 0xF0:
                dr.text((x + 2, y + 14), TAG.get(v, hex(v)), fill=(255, 220, 90), font=ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 22))
    return im

def strings(d):
    hw = struct.unpack_from('<%dH' % (len(d) // 2), d, 0)
    offs = hw[0x12558 // 2:0x12558 // 2 + 822]
    out = {}
    for o in offs:
        a = 0xDBF0 + 2 * o; k = a // 2; w = []
        while hw[k] != 0xFFFF: w.append(hw[k]); k += 1
        out.setdefault(a, w)
    return out, offs

def line_img(w, f, S=2):
    im = np.full((16, max(1, len(w)) * 16, 3), 20, np.uint8)
    for i, v in enumerate(w):
        if 0 < v < len(f): im[:, i * 16:i * 16 + 16] = cell_img(f[v])
    return Image.fromarray(im).resize((im.shape[1] * S, 32), Image.NEAREST)

def main():
    od, bd = rd('MDL_EDITS.MDL', False), rd('MDL_EDITS.MDL', True)
    of, bf = font(False), font(True)
    blocks = []
    for page, name in ((0, '0쪽(히라가나 → ㄱ~ㅅ)'), (1, '1쪽(가타카나 → ㅇ~ㅎ)'), (3, '3쪽 암호(그대로)')):
        blocks.append((name, page_img(od, of, page), page_img(bd, bf, page)))
    os_, ooffs = strings(od); bs, boffs = strings(bd)
    rows = []
    for i, (oo, bo) in enumerate(zip(ooffs, boffs)):
        a = 0xDBF0 + 2 * oo
        if bk.SPECIAL[0] <= a < bk.SPECIAL[1] or a in (0xDDA6, 0xDDAE, 0xDDB6, 0xDDD6):
            rows.append((hex(a), line_img(os_[a], of), line_img(bs[0xDBF0 + 2 * bo], bf)))
    W = max(b[1].width for b in blocks) * 2 + 60
    H = sum(b[1].height + 40 for b in blocks) + len(rows) * 38 + 60
    out = Image.new('RGB', (W, H), (12, 12, 16)); dr = ImageDraw.Draw(out); y = 10
    dr.text((10, y), '원본', fill='white', font=FNT); dr.text((W // 2 + 10, y), '한글', fill='white', font=FNT); y += 20
    for name, a, b in blocks:
        dr.text((10, y), name, fill=(180, 220, 255), font=FNT); y += 18
        out.paste(a, (10, y)); out.paste(b, (W // 2 + 10, y)); y += a.height + 22
    dr.text((10, y), '특수 이름·쪽 이름표', fill=(180, 220, 255), font=FNT); y += 22
    for a, x, z in rows:
        dr.text((10, y + 8), a, fill='gray', font=FNT); out.paste(x, (90, y)); out.paste(z, (W // 2 + 10, y)); y += 38
    p = os.path.join(ROOT, 'work', 'review', 'board_preview.png'); out.save(p); print(p)

if __name__ == '__main__':
    main()
