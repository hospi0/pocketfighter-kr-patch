# -*- coding: utf-8 -*-
"""u16 칸 번호 글을 스테이트 VRAM 글꼴판으로 그려 본다(조사용).
글꼴판: VRAM 4bpp, 16×16 칸, «세로 먼저»(칸 번호 = 열*16 + 행), 판 왼쪽 위 = 16bpp (X0, Y0).
  python tools/render_text.py <파일> <시작hex> <u16개수> <스테이트이름> <출력png> [줄칸=20] [X0=736] [Y0=0]
"""
import sys, struct, numpy as np
from PIL import Image

def sheet_cells(vram_path, x0=736, y0=0, ncol=34):
    v = np.frombuffer(open(vram_path, 'rb').read(), '<u2').reshape(512, 1024)
    n = np.zeros((512, 4096), np.uint8)
    for k in range(4): n[:, k::4] = (v >> (4 * k)) & 15
    cells = {}
    for c in range(ncol):
        for r in range(16):
            x = x0 * 4 + c * 16; y = y0 + r * 16
            cells[c * 16 + r] = n[y:y + 16, x:x + 16]
    return cells

def render(words, cells, per=20):
    rows = (len(words) + per - 1) // per
    img = np.zeros((rows * 18, per * 16), np.uint8)
    for i, w in enumerate(words):
        r, c = divmod(i, per)
        g = cells.get(w)
        if g is None: g = np.full((16, 16), 8, np.uint8)
        img[r * 18:r * 18 + 16, c * 16:c * 16 + 16] = g
    return Image.fromarray(img * 17)

if __name__ == '__main__':
    f, st, cnt, state, out = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3]), sys.argv[4], sys.argv[5]
    per = int(sys.argv[6]) if len(sys.argv) > 6 else 20
    x0 = int(sys.argv[7]) if len(sys.argv) > 7 else 736
    y0 = int(sys.argv[8]) if len(sys.argv) > 8 else 0
    d = open(f, 'rb').read()
    w = struct.unpack_from('<%dH' % cnt, d, st)
    cells = sheet_cells('work/states/x/%s/vram.bin' % state, x0, y0)
    im = render(w, cells, per); im = im.resize((im.width * 2, im.height * 2), Image.NEAREST); im.save(out)
