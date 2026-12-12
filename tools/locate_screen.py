# -*- coding: utf-8 -*-
"""받은 화면마다: 프레임 버퍼 글자 → 글꼴판 칸 번호(색 1 몸통 모양 완전 대조) → 줄별 번호 나열 → 디스크·RAM 검색.
  python tools/locate_screen.py <스테이트> <판X0> <판Y0> <열수>"""
import sys, glob, os, struct, numpy as np

def fftconvolve(a, k, mode='valid'):
    H, W = a.shape; h, w = k.shape
    sh = (H + h - 1, W + w - 1)
    r = np.fft.irfft2(np.fft.rfft2(a, sh) * np.fft.rfft2(k, sh), sh)
    return r[h - 1:H, w - 1:W]
sys.path.insert(0, 'tools')
from render_text import sheet_cells

def find(st, x0, y0, nc, thr=9, col=1, lumthr=80):
    vp = 'work/states/x/%s/vram.bin' % st
    v = np.frombuffer(open(vp, 'rb').read(), '<u2').reshape(512, 1024)
    lum = ((v & 31) + ((v >> 5) & 31) + ((v >> 10) & 31))[0:240, 0:384].astype(float)
    B = (lum >= lumthr).astype(float)
    box = fftconvolve(B, np.ones((16, 16)), 'valid')
    hits = []
    for idx, c in sheet_cells(vp, x0, y0, nc).items():
        m = (c == col).astype(float)
        if m.sum() < 10: continue
        ov = fftconvolve(B, m[::-1, ::-1], 'valid')
        mis = box + m.sum() - 2 * ov
        for y, x in zip(*np.nonzero(mis < thr - 0.5)):
            hits.append((int(y), int(x), idx, float(mis[y, x])))
    # 같은 자리 겹침 → 오차 작은 것
    best = {}
    for y, x, i, e in hits:
        k = (y, x)
        if k not in best or e < best[k][1]: best[k] = (i, e)
    rows = {}
    for (y, x), (i, e) in best.items(): rows.setdefault(y, []).append((x, i))
    return {y: sorted(v) for y, v in rows.items()}

def lines(rows):
    """16칸 간격으로 이어지는 글자 줄만(같은 번호만 반복되는 무늬 줄은 버림). 빈칸 = 0."""
    out = []
    for y in sorted(rows):
        r = rows[y]; used = set()
        for a in range(len(r)):
            if a in used: continue
            seq = [r[a]]; x = r[a][0]
            for b in range(a + 1, len(r)):
                if (r[b][0] - x) % 16 == 0 and r[b][0] - x <= 48 and r[b][0] > x:
                    gap = (r[b][0] - x) // 16 - 1
                    seq += [(None, 0)] * gap + [r[b]]; x = r[b][0]; used.add(b)
            codes = [i for _, i in seq]
            real = [c for c in codes if c]
            if len(real) >= 3 and len(set(real)) >= 3: out.append((y, seq[0][0], codes))
    return out

if __name__ == '__main__':
    st, x0, y0, nc = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    rows = find(st, x0, y0, nc)
    files = {os.path.basename(f): open(f, 'rb').read() for f in glob.glob('work/iso/*')}
    ram = open('work/states/x/%s/ram.bin' % st, 'rb').read()
    for y, x, codes in lines(rows):
        k = next(j for j, c in enumerate(codes) if c)
        b = b''.join(struct.pack('<H', i) for i in codes[k:k + 4])
        h = [n + '@%X' % d.find(b) for n, d in files.items() if b in d][:3]
        rr = ram.find(b)
        print('y%3d x%3d %s  → %s ram %s' % (y, x, ' '.join('%X' % i for i in codes), h, hex(0x80000000 + rr) if rr >= 0 else '-'))
