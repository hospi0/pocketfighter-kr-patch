# -*- coding: utf-8 -*-
"""백업 메뉴(메모리 카드) 가나 메시지 한글화 — 12-12 하스피 실기(work/states/u1212_backup: うわがきしますか? 등 원문)
  글: MDL/BACKUP.MDL 표 0x1E34(u32 포인터, u32 속성[윗바이트 = 글자 수]) × 30 → 글자 목록 (s16 x, u16 번호)
      영문 11개(BACKUP MENU~NOW FORMATTING...)는 그대로, 가나 19개(표 0x1E8C~0x1F1C)만 자료 0x1B40~0x1E34 를 다시 깔음.
  글꼴: STAGE/ASCII.PAC 종류 0x100 = VRAM (896,256) 128×256 하프워드 페이지, 16×16 4bpp 칸 세로 먼저 16칸.
      번호 c → 칸 (열 16 + c%16, 행 c//16 + 3). 가나 칸 0x94~0xC3 + 'うわ' 가 든 '#'·'$' = 50칸(다른 파일은 안 씀).
      원래 칸 = 몸통 색이 줄마다 그라데이션(B→A→9→8→2), 그림자 1 오른쪽 아래.
  python tools/backup_kr.py → work/review/backup_kr_preview.png"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MBASE = 0x8015D000
TAB, NMSG, KFIRST = 0x1E34, 30, 11
DATA0, DATA1 = 0x1B40, 0x1E34
PAGE = 0x1000                       # ASCII.PAC 종류 0x100 본문 위치
SLOTS = list(range(0x94, 0xC4)) + [0x23, 0x24]
SPACE = 8                           # 띄어쓰기 폭(px)
KO = ['메모리 카드가', '메모리 카드가 꽂혀 있지 않습니다', '포맷되어 있지 않습니다', '예', '아니요',
      '세이브할까요?', '빈 블록이 부족합니다', '세이브하려면 1블록이 필요합니다', '세이브했습니다', '세이브에 실패했습니다',
      '포맷할까요?', '포맷했습니다', '포맷에 실패했습니다', '로드할까요?', '데이터가 없습니다',
      '로드했습니다', '로드에 실패했습니다', '덮어쓸까요?', '메모리 카드가 손상되었습니다']
KEEP = {'1': 0x31, '?': 0x3F}       # 원래 칸 그대로


def cell_off(c):
    return PAGE + ((16 + c % 16) * 16 + c // 16 + 3) * 128


def unpack(b):
    a = np.frombuffer(b, np.uint8); return np.stack([a & 15, a >> 4], -1).reshape(16, 16)


def pack(px):
    f = px.reshape(-1).astype(np.uint8); return bytes(f[0::2] | (f[1::2] << 4))


def messages(mdl):
    out = []
    for i in range(NMSG):
        p, a = struct.unpack_from('<II', mdl, TAB + 8 * i)
        q = p - MBASE; n = a >> 24
        out.append((q, a, [struct.unpack_from('<hH', mdl, q + 4 * k) for k in range(n)]))
    return out


def grad(pac):
    """원래 가나 칸들에서 줄마다 가장 많은 몸통 색 → 줄 색표."""
    cnt = np.zeros((16, 16), int)
    for c in range(0x94, 0xC3):
        px = unpack(pac[cell_off(c):cell_off(c) + 128])
        for y in range(16):
            for v in px[y]:
                if v > 1: cnt[y, v] += 1
    g = [int(cnt[y].argmax()) if cnt[y].sum() else 0 for y in range(16)]
    last = next(v for v in g if v)
    for y in range(16):                      # 빈 줄은 이웃 값으로
        if g[y]: last = g[y]
        else: g[y] = last
    g[0] = g[1]                                # 맨 윗줄은 표본이 적음
    return g


def kcell(ch, g):
    import kfont
    m = kfont.ink(ch)
    px = np.zeros((16, 16), np.uint8)
    sh = np.zeros_like(m); sh[1:, 1:] = m[:-1, :-1]
    px[sh & ~m] = 1
    for y in range(16): px[y][m[y]] = g[y]
    return pack(px)


def build(pac, mdl):
    pac = bytearray(pac); mdl = bytearray(mdl)
    msgs = messages(mdl)
    assert msgs[KFIRST][0] == DATA0 and msgs[-1][0] + 4 * len(msgs[-1][2]) == DATA1
    syl = sorted(set(ch for t in KO for ch in t if '가' <= ch <= '힣'))
    assert len(syl) <= len(SLOTS), ('칸 모자람', len(syl), len(SLOTS))
    for t in KO:
        bad = [ch for ch in t if not ('가' <= ch <= '힣' or ch == ' ' or ch in KEEP)]
        assert not bad, (t, bad)
    code = dict(zip(syl, SLOTS)); code.update(KEEP)
    g = grad(pac)
    for c in SLOTS:                           # 안 쓰는 칸도 비움(옛 가나 남지 않게)
        pac[cell_off(c):cell_off(c) + 128] = bytes(128)
    for ch, c in code.items():
        if ch in KEEP: continue
        pac[cell_off(c):cell_off(c) + 128] = kcell(ch, g)
    # 글자 목록 다시 깔기 — 원래 메시지의 가운데 x 유지
    blob = bytearray(); ptrs = []
    for (q, a, it), t in zip(msgs[KFIRST:], KO):
        xs = [x for x, _ in it]; mid = (min(xs) + max(xs) + 16) / 2
        w = sum(SPACE if ch == ' ' else 16 for ch in t)
        x = int(round(mid - w / 2)); ent = []
        for ch in t:
            if ch == ' ': x += SPACE; continue
            ent.append((x, code[ch])); x += 16
        ptrs.append((MBASE + DATA0 + len(blob), (a & 0xFFFFFF) | (len(ent) << 24)))
        for e in ent: blob += struct.pack('<hH', *e)
    assert len(blob) <= DATA1 - DATA0, ('자료 넘침', len(blob))
    mdl[DATA0:DATA1] = bytes(blob) + bytes(DATA1 - DATA0 - len(blob))
    for i, (p, a) in enumerate(ptrs):
        struct.pack_into('<II', mdl, TAB + 8 * (KFIRST + i), p, a)
    return bytes(pac), bytes(mdl), len(syl), len(blob)


def render(pac, mdl, path, scale=3):
    from PIL import Image
    msgs = messages(mdl); rows = []
    pal = np.array([[0, 0, 0]] + [[40, 40, 60]] + [[min(255, 60 + 18 * i), min(255, 80 + 16 * i), 255] for i in range(14)], np.uint8)
    for q, a, it in msgs:
        img = np.zeros((18, 400), np.uint8)
        for x, c in it:
            X = x + 200
            if 0 <= X <= 384:
                px = unpack(pac[cell_off(c):cell_off(c) + 128]); m = px > 0
                img[1:17, X:X + 16][m] = px[m]
        rows.append(img)
    im = pal[np.vstack(rows)]
    Image.fromarray(im).resize((400 * scale, 18 * len(rows) * scale), 0).save(path)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    from iso import Iso  # noqa
    rd = lambda n: open(os.path.join(ROOT, 'work', 'iso', n), 'rb').read()
    pac, mdl = rd('STAGE_ASCII.PAC'), rd('MDL_BACKUP.MDL')
    np_, nm, ns, nb = build(pac, mdl)
    assert len(np_) == len(pac) and len(nm) == len(mdl)
    print('음절 %d/%d · 자료 %d/%d B · 줄 색 %s' % (ns, len(SLOTS), nb, DATA1 - DATA0, grad(pac)))
    os.makedirs(os.path.join(ROOT, 'work', 'review'), exist_ok=True)
    render(pac, mdl, os.path.join(ROOT, 'work', 'review', 'backup_src_preview.png'))
    render(np_, nm, os.path.join(ROOT, 'work', 'review', 'backup_kr_preview.png'))
    # 영문 11개·표 밖 바이트 그대로인지
    assert mdl[:DATA0] == nm[:DATA0] and mdl[TAB + 8 * NMSG:] == nm[TAB + 8 * NMSG:] and mdl[TAB:TAB + 8 * KFIRST] == nm[TAB:TAB + 8 * KFIRST]
    diff = [i for i in range(len(pac)) if pac[i] != np_[i]]
    cells = sorted(set((i - PAGE) // 128 for i in diff))
    allowed = sorted(((16 + c % 16) * 16 + c // 16 + 3) for c in SLOTS)
    assert set(cells) <= set(allowed), '칸 밖 바뀜'
    print('ASCII.PAC 바뀐 칸 %d (허용 %d) · BACKUP.MDL 영문·코드 그대로' % (len(cells), len(allowed)))
