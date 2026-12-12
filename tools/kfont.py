# -*- coding: utf-8 -*-
"""한글 글자 칸 만들기 (12-11) — 16×16 4bpp(128 B, 낮은 니블 = 왼쪽 화소).
  원래 글꼴: 몸통 2 · 그림자 1 · 중간 밝기 3~11(안티에일리어싱) · 잉크 x,y = 1~14.
  한글 = 갈무리14 BDF «설계 화소 그대로»(TTF 래스터 금지 — 메모 feedback_pixel_font_use_bdf_not_outline_ttf),
  글자 상자(13×14)를 x=1·y=1 에 놓고 몸통 2 + 오른쪽 아래 1 화소 그림자 1.
  부호·숫자·라틴 = 원래 판에 같은 글자 그림이 있으면 그것을 그대로(모양 통일), 없으면 갈무리14 를 같은 기준선에.
  python tools/kfont.py 가나다「」…!? → work/review/kfont_preview.png"""
import os, sys
import numpy as np
sys.path.insert(0, r'C:\claude\project\kf1-kr-patch\tools')
from bdf import Font

BODY, SHADOW = 2, 1
_F = None


def gfont():
    global _F
    if _F is None: _F = Font('Galmuri14')
    return _F


def ink(ch):
    """16×16 bool (몸통). 한글 상자 (1,1) 기준, 기준선 = 1 + 가 의 (h+oy)."""
    f = gfont(); q = f.g.get(ord(ch))
    if q is None: raise KeyError('갈무리14 에 없는 글자: %r' % ch)
    dw, w, h, ox, oy, rows = q
    ga = f.g[ord('가')]
    base = 1 + ga[2] + ga[4]                       # 기준선 y
    x0 = 1 + ox - ga[3]                            # 한글 상자 왼쪽 = 1
    if not ('가' <= ch <= '힣'):                    # 부호·라틴: 가운데 맞춤(전각 칸)
        x0 = (16 - dw) // 2 + ox
    y0 = base - (h + oy)
    m = np.zeros((16, 16), bool)
    for r, hx in enumerate(rows):
        if not hx: continue
        v = int(hx, 16); nb = len(hx) * 4
        for c in range(w):
            if v >> (nb - 1 - c) & 1:
                y, x = y0 + r, x0 + c
                if 0 <= y < 16 and 0 <= x < 16: m[y, x] = True
    return m


def cell_from_mask(m, body=BODY, shadow=SHADOW):
    """body = 몸통 색 번호 — 스토리·승리 대사·대전 전 글꼴 2, 만드는 파이터 글꼴(EDIT.PAC 0x10B) 몸통 1·그림자 15(12-12 원본 화소 확인 — 15 몸통으로 했다가 실기 «색 반전»)."""
    px = np.zeros((16, 16), np.uint8)
    sh = np.zeros_like(m); sh[1:, 1:] = m[:-1, :-1]
    px[sh & ~m] = shadow; px[m] = body
    flat = px.reshape(-1)
    return bytes((flat[0::2] | (flat[1::2] << 4)).astype(np.uint8))


def cell(ch, body=BODY, shadow=SHADOW):
    return cell_from_mask(ink(ch), body, shadow)


if __name__ == '__main__':
    from PIL import Image
    s = sys.argv[1] if len(sys.argv) > 1 else '가나다라 류켄춘리「」…!?'
    im = Image.new('L', (len(s) * 34, 34), 255)
    for i, ch in enumerate(s):
        if ch == ' ': continue
        a = np.frombuffer(cell(ch), np.uint8); px = np.zeros(256, np.uint8); px[0::2] = a & 15; px[1::2] = a >> 4
        g = np.where(px.reshape(16, 16) == BODY, 0, np.where(px.reshape(16, 16) == SHADOW, 160, 255)).astype(np.uint8)
        im.paste(Image.fromarray(g).resize((32, 32), Image.NEAREST), (i * 34, 1))
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'review', 'kfont_preview.png')
    im.save(out); print(out)
