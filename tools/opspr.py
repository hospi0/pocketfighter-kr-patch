# -*- coding: utf-8 -*-
"""STAGE/OP.PAC 그림(타이틀·오프닝) — 종류 0x1E = 배치 기록·칸 목록(VSSEL 종류 8 과 같은 형식), 0x1F = 칸 압축 모음(cellz)."""
import os, struct
import numpy as np
from cellz import unpack
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O8, S8, O7, S7 = 0x76800, 0xFE08, 0x86800, 0x436E6


def load(path=None):
    d = open(path or os.path.join(ROOT, 'work', 'iso', 'STAGE_OP.PAC'), 'rb').read()
    return d, d[O8:O8 + S8], d[O7:O7 + S7]


def rec(t8, r):
    a, w, h, pw, ph, n, z = struct.unpack_from('<HBBHHHH', t8, 12 * r)
    bits = [(b >> k) & 1 for b in t8[4 * a:4 * a + (w * h + 7) // 8] for k in range(7, -1, -1)]
    lst = struct.unpack_from('<%dI' % n, t8, 4 * a + 4)
    return dict(a=a, w=w, h=h, pw=pw, ph=ph, n=n, bits=bits[:w * h], lst=list(lst))


def canvas(t8, t7, r):
    R = rec(t8, r); w, h = R['w'], R['h']
    cv = np.zeros((h * 16, w * 16), np.uint8); j = 0
    for p in range(w * h):
        if R['bits'][p]:
            c, _ = unpack(t7, R['lst'][j] & 0xFFFFFF); j += 1
            x = np.frombuffer(c, np.uint8); px = np.zeros(256, np.uint8); px[0::2] = x & 15; px[1::2] = x >> 4
            cv[(p % h) * 16:(p % h) * 16 + 16, (p // h) * 16:(p // h) * 16 + 16] = px.reshape(16, 16)
    return cv, R
