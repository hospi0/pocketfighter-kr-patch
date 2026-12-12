# -*- coding: utf-8 -*-
"""VRAM 글꼴판(세로 먼저 16×16 칸)이 어느 PAC 항목의 어느 칸 구간으로 조립됐는지 찾는다(조사용).
  python tools/sheet_origin.py <스테이트> <판X0> <판Y0> <열수>"""
import numpy as np, glob, os, sys
sys.path.insert(0, 'tools'); from pac import parse
def index():
    src = {}
    for f in glob.glob('work/iso/*.PAC'):
        d = open(f, 'rb').read()
        try: n, t, ents, end = parse(d)
        except Exception: continue
        if end != len(d): continue
        for typ, o, s in ents:
            if s % 128: continue
            for k in range(s // 128):
                c = d[o + 128 * k:o + 128 * k + 128]
                src.setdefault(c, []).append((os.path.basename(f), typ, k))
    return src
if __name__ == '__main__':
    st, x0, y0, nc = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    v = np.frombuffer(open('work/states/x/%s/vram.bin' % st, 'rb').read(), '<u2').reshape(512, 1024)
    src = index()
    cells = []
    for c in range(nc):
        for r in range(16):
            x = x0 + c * 4; y = y0 + r * 16
            cells.append(v[y:y + 16, x:x + 4].tobytes())
    i = 0; out = []
    while i < len(cells):
        if cells[i].count(0) >= 127: out.append((i, i, 'blank')); i += 1; continue
        cand = src.get(cells[i], [])
        best = None
        for f, t, k in cand:
            j = i
            while j < len(cells) and (f, t, k + j - i) in set(src.get(cells[j], [])): j += 1
            if not best or j - i > best[1] - best[0]: best = (i, j, '%s:%X[%d..%d]' % (f, t, k, k + j - i - 1))
        if not best: out.append((i, i, '?')); i += 1; continue
        out.append((best[0], best[1] - 1, best[2])); i = best[1]
    # 빈칸·? 묶어서 출력
    prev = None
    for a, b, s in out:
        if prev and prev[2] == s and s in ('blank', '?') and prev[1] + 1 == a: prev = (prev[0], b, s); continue
        if prev: print('%3d~%3d %s' % prev)
        prev = (a, b, s)
    print('%3d~%3d %s' % prev)
