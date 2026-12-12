# -*- coding: utf-8 -*-
"""대전 모드 스테이지 고르기 화면의 스테이지 이름 그림 (12-12 하스피 «포켓파이터 스테이지 찾아»)

출처 STAGE/VSSEL.PAC (RAM 에 통째로 올라옴):
  종류 8 (0x800, 0xCA4) = 12 B 기록 81개 (u16 a, w, h, pw, ph, n, 0) + 칸 목록. 기록 0~8 = 스테이지 이름 9개.
    목록 = [배치 표시 4 B][칸 n개 u32 (오프셋 24비트 | 상위 바이트 = 팔레트 등)], 위치 4*a.
    배치 = w×h 격자(16px 칸)를 «열 먼저» 훑고, 표시 바이트 윗비트부터 1 인 자리에만 칸. 안 쓰는 표시 바이트 0xCD.
  종류 7 (0x1800, 0x87C2) = 칸 압축 모음(tools/cellz.py, 풀개 0x80192C34). 이름 칸 = 앞 0x1093 B 만(다른 그림과 안 겹침).
  화면: 칸을 RAM 0x80010900 에 풀어 VRAM (396,256) 세로줄로 올림 → 격자대로 그림.
바꾸기: 격자 w×h 는 그대로, 한글 줄을 그려 16px 칸으로 잘라 빈 칸 빼고 표시·목록 다시 씀, 종류 7 앞 0x1093 B 에 새 칸.
  python tools/stage_names.py   → work/review/stage_names_preview.png (원본 | 한글)
  build(pac_bytes) → 새 VSSEL.PAC bytes (build_kr 가 부름)
"""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from cellz import unpack, pack
from pac import parse
import kfont

NAME_END = 0x1093
# 줄마다: 정수 = 원본 그 줄 그대로(라틴) · 문자열 = 한글로 그림(「」 는 원본 괄호 그림)
KR = [
    [0, '「맥시멈」'],                 # BAR「マキシマム」
    ['장난감 가게', '「달시임」'],     # おもちゃ屋「ダルシーム」
    ['스키 리조트', 1],                # スキーリゾート「La Menkoi」
    ['튜브 대여', '「사프릴」'],       # 貸し浮輪屋「サフリル」
    ['원반점 대번성'],                 # 元飯店大繁盛
    ['천재 은둔방'],                   # 天才隠遁部屋
    ['문라이트', '다크 캐슬'],         # ムーンライト / ダークキャッスル
    ['마왕의 이사'],                   # 魔王の引越し
    ['랜덤 선택'],                     # おまかせセレクト
]
SPACE = 5


def entries(pac):
    e = {t: (o, s) for t, o, s in parse(pac)[2]}
    o8, s8 = e[8]; o7, s7 = e[7]
    return bytearray(pac[o8:o8 + s8]), bytearray(pac[o7:o7 + s7]), e


def cell_px(c):
    a = np.frombuffer(c, np.uint8); px = np.zeros(256, np.uint8); px[0::2] = a & 15; px[1::2] = a >> 4
    return px.reshape(16, 16)


def px_cell(m):
    f = m.reshape(-1).astype(np.uint8); return bytes(f[0::2] | (f[1::2] << 4))


def records(t8):
    out = []
    for r in range(81):
        a, w, h, pw, ph, n, z = struct.unpack_from('<HBBHHHH', t8, 12 * r)
        out.append([a, w, h, pw, ph, n, z])
    return out


def canvas(t8, t7, rec):
    a, w, h, pw, ph, n, z = rec
    bits = [(b >> k) & 1 for b in t8[4 * a:4 * a + 4] for k in range(7, -1, -1)]
    lst = struct.unpack_from('<%dI' % n, t8, 4 * a + 4)
    cv = np.zeros((h * 16, w * 16), np.uint8); j = 0
    for p in range(w * h):
        if bits[p]:
            cv[(p % h) * 16:(p % h) * 16 + 16, (p // h) * 16:(p // h) * 16 + 16] = cell_px(unpack(t7, lst[j] & 0xFFFFFF)[0]); j += 1
    assert j == n
    return cv, lst[0] >> 24


def ink_cols(m):
    xs = np.nonzero(m.any(0))[0]; return (xs[0], xs[-1] + 1) if len(xs) else (0, 0)


def render_row(text, width, brackets):
    """한 줄(16px) — 몸통 2 + 오른쪽 아래 그림자 1, 「」 는 원본 그림. 가운데 맞춤."""
    parts = []
    for ch in text:
        if ch == ' ': parts.append(('sp', None, SPACE)); continue
        if ch in brackets:
            g = brackets[ch]; x0, x1 = ink_cols(g > 0); parts.append(('img', g[:, x0:x1], x1 - x0)); continue
        m = kfont.ink(ch); x0, x1 = ink_cols(m); parts.append(('ink', m[:, x0:x1], x1 - x0))
    for gap in (4, 3, 2, 1):                                   # 원본처럼 글자 사이를 띄우되 칸 폭 안에서
        tot = sum(p[2] for p in parts) + gap * (len(parts) - 1) + 1
        if tot <= width - 2: break
    assert tot <= width, ('줄 넘침', text, tot, width)
    body = np.zeros((16, width), bool); img = np.zeros((16, width), np.uint8)
    x = (width - tot) // 2
    for k, (kind, g, wd) in enumerate(parts):
        if kind == 'ink': body[:, x:x + wd] |= g
        elif kind == 'img': img[:, x:x + wd] = np.where(g > 0, g, img[:, x:x + wd])
        x += wd + gap
    sh = np.zeros_like(body); sh[1:, 1:] = body[:-1, :-1]
    out = img.copy(); out[sh & ~body] = kfont.SHADOW; out[body] = kfont.BODY
    return out


def build(pac):
    t8, t7, ent = entries(pac); recs = records(t8)
    o7 = ent[7][0]
    base0, _ = canvas(t8, t7, recs[0])
    brackets = {'「': base0[16:32, 0:16], '」': base0[16:32, 96:112]}
    cells = []; cmap = {}; newlists = {}; previews = []
    for r, spec in enumerate(KR):
        a, w, h, pw, ph, n, z = recs[r]
        orig, pal = canvas(t8, t7, recs[r]); assert len(spec) == h, (r, spec)
        cv = np.zeros_like(orig)
        for row, item in enumerate(spec):
            cv[row * 16:row * 16 + 16] = orig[item * 16:item * 16 + 16] if isinstance(item, int) else render_row(item, w * 16, brackets)
        bits = []; lst = []
        for p in range(w * h):
            c = cv[(p % h) * 16:(p % h) * 16 + 16, (p // h) * 16:(p // h) * 16 + 16]
            if c.any():
                b = px_cell(c)
                if b not in cmap: cmap[b] = len(cells); cells.append(b)
                bits.append(1); lst.append(cmap[b])
            else: bits.append(0)
        assert 0 < len(lst) <= 16, (r, len(lst))
        newlists[r] = (bits, lst, pal)
        previews.append((orig, cv))
    # 종류 7 앞 NAME_END 안에 새 칸
    blob = bytearray(); off = []
    for c in cells:
        off.append(len(blob)); p = pack(c); assert unpack(p)[0] == c; blob += p
    assert len(blob) <= NAME_END, ('이름 칸 자리 모자람', len(blob), NAME_END)
    t7[:NAME_END] = bytes(blob) + b'\0' * (NAME_END - len(blob))
    # 종류 8 목록 다시 깔기(기록 a 순서대로, 다른 기록은 원래 목록 그대로)
    order = sorted(range(81), key=lambda r: recs[r][0])
    first = min(recs[r][0] for r in range(81) if recs[r][0] * 4 >= 12 * 81)
    out = bytearray(t8[:4 * first]); pos = first; done = {}
    for r in order:
        a, w, h, pw, ph, n, z = recs[r]
        if 4 * a < 12 * 81 or 4 * a + 4 + 4 * n > len(t8): continue        # 쓰레기 기록(81번 등) 건드리지 않음
        if r in newlists:
            bits, lst, pal = newlists[r]
            mb = bytearray(b'\xcd' * 4)
            for k in range(0, len(bits), 8):
                v = 0
                for j, bt in enumerate(bits[k:k + 8]): v |= bt << (7 - j)
                mb[k // 8] = v
            words = bytes(mb) + b''.join(struct.pack('<I', (pal << 24) | off[i]) for i in lst); n = len(lst)
        else:
            words = bytes(t8[4 * a:4 * a + 4 + 4 * n])
        if a in done: recs[r][0] = done[a]; continue
        done[a] = pos; recs[r][0] = pos; recs[r][5] = n
        out += words; pos += len(words) // 4
    assert len(out) <= 0x1000, ('종류 8 자리 넘침', len(out))
    for r in range(81):
        struct.pack_into('<HBBHHHH', out, 12 * r, *recs[r])
    # PAC 다시 짜기: 종류 8 크기만 바뀜(0x800 자리 안)
    newpac = bytearray(pac)
    o8, s8 = ent[8]
    assert o8 + len(out) <= ent[7][0]
    newpac[o8:o8 + 0x1000] = bytes(out) + b'\0' * (0x1000 - len(out))
    n_, total = struct.unpack_from('<2I', pac, 0)
    for i in range(n_):
        t, s = struct.unpack_from('<2I', pac, 8 + 8 * i)
        if t == 8: struct.pack_into('<I', newpac, 8 + 8 * i + 4, max(len(out), s))   # 크기는 원래 이상(0x800 올림 같게)
    newpac[o7:o7 + len(t7)] = t7
    return bytes(newpac), previews, len(blob), len(out)


def roundtrip_check(pac):
    """새로 깐 목록을 다시 풀어 그린 그림 = 만든 그림."""
    t8, t7, _ = entries(pac); recs = records(t8)
    return [canvas(t8, t7, recs[r])[0] for r in range(9)]


def preview(previews, path):
    from PIL import Image
    PAL = np.array([[30, 40, 120], [12, 12, 24]] + [[250 - 14 * i] * 3 for i in range(14)], np.uint8)
    rows = []
    for o, k in previews:
        W = 160 * 2 + 24
        a = np.zeros((o.shape[0] + 8, W, 3), np.uint8)
        a[4:4 + o.shape[0], 4:4 + o.shape[1]] = PAL[o]; a[4:4 + k.shape[0], 180:180 + k.shape[1]] = PAL[k]
        rows.append(a)
    img = np.concatenate(rows, 0)
    Image.fromarray(img).resize((img.shape[1] * 4, img.shape[0] * 4), Image.NEAREST).save(path)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    pac = open(os.path.join(ROOT, 'work', 'iso', 'STAGE_VSSEL.PAC'), 'rb').read()
    new, pv, nb, n8 = build(pac)
    assert len(new) == len(pac)
    back = roundtrip_check(new)
    assert all((b == k).all() for b, (_, k) in zip(back, pv)), '되풀이 그림 다름'
    t8o, t7o, _ = entries(pac); t8n, t7n, _ = entries(new); ro = records(t8o)
    for r in range(9, 81):                                     # 다른 그림 칸은 그대로
        a, w, h, pw, ph, n, z = ro[r]
        if 4 * a < 12 * 81 or 4 * a + 4 + 4 * n > len(t8o): continue
        rn = records(t8n)[r]
        assert t8o[4 * a:4 * a + 4 + 4 * n] == t8n[4 * rn[0]:4 * rn[0] + 4 + 4 * n] and ro[r][1:] == rn[1:], ('다른 그림 목록 바뀜', r)
    assert t7o[NAME_END:] == t7n[NAME_END:], '이름 밖 칸 바뀜'
    p = os.path.join(ROOT, 'work', 'review', 'stage_names_preview.png'); preview(pv, p)
    print('이름 칸 %d B / %d · 종류 8 %d B (원래 0xCA4) · 다른 그림 72개 그대로 · 되풀이 일치' % (nb, NAME_END, n8)); print(p)
