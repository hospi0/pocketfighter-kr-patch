# -*- coding: utf-8 -*-
"""글자 그림(128 B 칸) 전체 사전 + 세 출처 글을 «칸 해시 줄»로 푼다.
출처
  스토리  MDL/ENDING.MDL — 포인터 표 0xE8D8(오프닝)·0xE9FC(엔딩), 0 으로 묶음 구분, 묶음 i → 캐릭터 i 글꼴(STAGE/OPENxx.PAC 0x10D).
          쪽 = 머리 1칸 + 19칸 줄들. 적재 0x8015D000. 표 0xE8D8·0xE9FC, 묶음 i = 캐릭터 i.
  승리 대사 MDL/SELMES.MDL — 포인터 0x2D50~ 237개, 글꼴 STAGE/SELECT.PAC 0x10D. 적재 0x8015D000.
  만드는 파이터 MDL/EDITS.MDL — 고정 글꼴 PLAYER/EDIT.PAC 0x10B(859칸). 구조 미확정 → 0·범위 밖 값으로 끊은 조각.
"""
import struct, hashlib, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pac import parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = os.path.join(ROOT, 'work', 'iso')
B = 0x8015D000

def rd(n): return open(os.path.join(ISO, n), 'rb').read()

def font(pacname, typ):
    d = rd(pacname)
    for t, o, s in parse(d)[2]:
        if t == typ: return [d[o + 128 * k:o + 128 * k + 128] for k in range(s // 128)]
    raise KeyError((pacname, typ))

def h(cell): return hashlib.sha1(cell).hexdigest()[:10]

def blank(cell): return cell.count(0) >= 126

def story():
    d = rd('MDL_ENDING.MDL')
    def groups(t0, t1):
        gs, cur = [], []
        for o in range(t0, t1, 4):
            v = struct.unpack_from('<I', d, o)[0]
            if v == 0:
                if cur: gs.append(cur); cur = []
            else: cur.append(v - B)
        if cur: gs.append(cur)
        return gs
    op, en = groups(0xE8D8, 0xE9C8), groups(0xE9FC, 0xEBB0)
    ptrs = sorted(set(p for g in op + en for p in g)) + [0x13766]
    out = []
    for kind, gs in (('op', op), ('en', en)):
        for gi, g in enumerate(gs):
            f = font('STAGE_OPEN%02X.PAC' % gi, 0x10D)
            for p in g:
                n = (ptrs[ptrs.index(p) + 1] - p) // 2
                w = struct.unpack_from('<%dH' % n, d, p)
                body = w[1:1 + w[0]]          # 12-11: 머리 = 글자 수(19의 배수) — 화자 코드 아님
                for li in range(0, len(body), 19):
                    line = body[li:li + 19]
                    if any(line): out.append(('story:%s%02d:%X+%d' % (kind, gi + 1, p, li), line, f))
    return out

def selmes():
    d = rd('MDL_SELMES.MDL'); f = font('STAGE_SELECT.PAC', 0x10D)
    raw = [struct.unpack_from('<I', d, o)[0] for o in range(0x2D50, len(d) - 3, 4)]
    ps = [v - B for v in raw if B <= v < B + 0x2D50]
    ends = sorted(set(ps)) + [0x2D50]
    out = []
    for i, p in enumerate(ps):
        n = (ends[ends.index(p) + 1] - p) // 2
        w = struct.unpack_from('<%dH' % n, d, p)
        # 12-11: (글자 수, 글자들) × 줄 + 끝 0x16. 줄 사이 = 0xFFFF(글꼴 밖 → 빈칸)
        line, j = [], 0
        while j < len(w) and w[j] != 0x16:
            c = w[j]; line += list(w[j + 1:j + 1 + c]) + [0xFFFF]; j += 1 + c
        out.append(('selmes:%03d:%X' % (i, p), tuple(line[:-1]), f))
    return out

def edits():
    """만드는 파이터 — MDL/EDITS.MDL · 고정 글꼴 PLAYER/EDIT.PAC 0x10B(859칸).
    문자열 끝 0xFFFF · 줄바꿈 0xFF00 · 빈칸 0. 0xFFFF 로 끝나고 모든 값이 글꼴 칸/0xFF00 인 조각만."""
    d = rd('MDL_EDITS.MDL'); f = font('PLAYER_EDIT.PAC', 0x10B)
    w = struct.unpack_from('<%dH' % (len(d) // 2), d, 0)
    out = []; start = 0
    for k, x in enumerate(w):
        if x == 0xFFFF:
            seg = w[start:k]
            ok = seg and all(v < len(f) or v == 0xFF00 for v in seg)
            real = [v for v in seg if 0 < v < len(f)]
            if ok and len(real) >= 1 and (len(real) >= 2 or len(seg) <= 4):
                for li, part in enumerate(_split(seg, 0xFF00)):
                    out.append(('edits:%X.%d' % (2 * start, li), part, f))
            start = k + 1
    return out

def _split(seg, sep):
    parts, cur = [], []
    for v in seg:
        if v == sep: parts.append(tuple(cur)); cur = []
        else: cur.append(v)
    parts.append(tuple(cur)); return parts

PL_START = {0: 0xfdc0, 1: 0xfd74, 2: 0x12530, 3: 0x10388, 4: 0x12450, 5: 0x149f8, 6: 0x1248c,
            7: 0x13a60, 8: 0x14478, 9: 0xfa74, 0xA: 0x13a20, 0xB: 0x14b90}

def pldlg():
    """대전 전 대화 — MDL/PLxxA.MDL(B·FA·FB 같은 글, 앞 포인터 표만 다름) · 글꼴 PLAYER/BMESxx.PAC 0x10C.
    12-11: 기록 = u16 글자 수(19의 배수) + 글자들, 다음 기록은 4 B 맞춤. 글자 수가 0·19의 배수 아님·글꼴 밖이면 끝. 19칸 줄."""
    out = []
    for i, st in PL_START.items():
        d = rd('MDL_PL%02XA.MDL' % i); f = font('PLAYER_BMES%02X.PAC' % i, 0x10C)
        o = st
        while o + 2 <= len(d):
            n = struct.unpack_from('<H', d, o)[0]
            if n == 0 or n % 19 or n > 19 * 8: break
            w = struct.unpack_from('<%dH' % n, d, o + 2)
            if any(x >= len(f) for x in w): break
            for li in range(0, n, 19):
                line = w[li:li + 19]
                if any(line): out.append(('pl%02X:%X+%d' % (i, o, li), line, f))
            o += 2 + 2 * n
            o = (o + 3) & ~3
    return out

def all_lines():
    return story() + selmes() + edits() + pldlg()

if __name__ == '__main__':
    for name, fn in (('스토리', story), ('승리 대사', selmes), ('만드는 파이터', edits), ('대전 전 대화', pldlg)):
        L = fn(); hs = set()
        for _, line, f in L:
            for x in line:
                if x < len(f) and not blank(f[x]): hs.add(h(f[x]))
        print('%s 줄 %d · 칸 %d · 글자 그림 종류 %d' % (name, len(L), sum(len(l) for _, l, _ in L), len(hs)))
