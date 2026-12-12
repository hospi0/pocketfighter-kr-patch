# -*- coding: utf-8 -*-
"""스프라이트 칸 압축(16×16 4bpp 128 B) 풀개·묶개 — 풀개 0x80192C34(본체 SLPS) 그대로 (12-12 대전 스테이지 이름 조사).
  플래그 바이트(낮은 비트부터 8개): 0 = 바이트 그대로 · 1 = 바이트 b:
     b>>4 ≠ 0 → 거리 b>>4(1~15)에서 길이 b&15 복사(0 이면 아무것도 안 함)
     b>>4 = 0 → 다음 바이트를 (b&15)+1 번 반복
  출력 128 B 가 차면 끝."""


def unpack(src, pos=0):
    out = bytearray(); flags = 0; n = 0
    while len(out) < 0x80:
        if n == 0:
            flags = src[pos]; pos += 1; n = 8
        if flags & 1:
            b = src[pos]; pos += 1; hi, lo = b >> 4, b & 15
            if hi:
                for _ in range(lo): out.append(out[len(out) - hi])
            else:
                v = src[pos]; pos += 1
                out += bytes([v]) * (lo + 1)
        else:
            out.append(src[pos]); pos += 1
        flags >>= 1; n -= 1
    return bytes(out[:0x80]), pos


def pack(cell):
    """128 B → 압축(풀개와 왕복 같음). 욕심쟁이: 반복(2~16) · 거리 1~15 길이 2~15 복사 · 낱바이트."""
    assert len(cell) == 0x80
    toks = []; i = 0
    while i < 0x80:
        run = 1
        while i + run < 0x80 and run < 16 and cell[i + run] == cell[i]: run += 1
        best = (0, 0)
        for dist in range(1, min(15, i) + 1):
            ln = 0
            while ln < 15 and i + ln < 0x80 and cell[i + ln - dist] == cell[i + ln]: ln += 1
            if ln > best[0]: best = (ln, dist)
        if best[0] >= 2 and best[0] >= run:
            toks.append((1, bytes([(best[1] << 4) | best[0]]))); i += best[0]
        elif run >= 3:
            toks.append((1, bytes([run - 1, cell[i]]))); i += run
        else:
            toks.append((0, bytes([cell[i]]))); i += 1
    out = bytearray()
    for k in range(0, len(toks), 8):
        grp = toks[k:k + 8]; f = 0
        for j, (isref, _) in enumerate(grp):
            if isref: f |= 1 << j
        out.append(f)
        for _, b in grp: out += b
    return bytes(out)
