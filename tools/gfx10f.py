# -*- coding: utf-8 -*-
"""EDIT.PAC 종류 0x10F(만드는 파이터 UI 그림 칸 967개, 16×16 4bpp) 한글 그림 글자.

  python tools/gfx10f.py preview   → work/review/gfx10f_preview.png (원본|한글, 실제 팔레트 4배)
  python tools/gfx10f.py build     → work/build/gfx10f.bin (새 0x10F 본문, 크기 같음)

- 칸 = 타일맵(EDIT.PAC 종류 0x2C, 머리 12 B 기록 (시작 u16, w|h<<8, x, y, n, f) + u16 칸 번호 하위 10비트)이
  가리킴. 이름판 1개 = 왼쪽 끝 156 + 글자 칸 5개 + 그림자 158/160(손대지 않음).
- 같이 쓰는 칸: 163(1·2번 끝 칸) · 229(8·29번 첫 칸) · 391~393(«バトル» 메뉴 4곳) · 399(빈칸).
- 이름판 바탕 무늬는 32개 모두 같음 → 화소별 공통값으로 빈 판 하나.
- 이름판 글자 = 몸통 2(흰색) + 오른쪽 아래 1px 그림자 B, 사이 AA 3~A(흰→진초록 계단). 바탕 C/D/E.
- 메뉴 큰 글씨 = 테두리 7(보라) + 몸통 세로 그라데이션(원본 행별 최빈 번호), 바탕 0(투명).
"""
import os, sys, struct, csv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
PAC = os.path.join(ROOT, 'work', 'iso', 'PLAYER_EDIT.PAC')
TSV = os.path.join(ROOT, 'work', 'tsv', 'pf_그림글자.tsv')
OFF10F, SZ10F = 0x43000, 0x1E380
OFF2C = 0x3C800
F_PLATE = r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf'
F_MENU = r'C:\claude\utils\font\jua\Jua-Regular.ttf'
SS = 4
MENU_ALIGN = {35: 'r', 37: 'r', 38: 'r', 39: 'r', 36: 'l'}    # 뒤에 공용 «배틀» 이 붙는 메뉴

# 실제 팔레트(스테이트 VRAM): 이름판 초록 0x784a · 메뉴 0x7800
CL_PLATE = [(0, 0, 0), (80, 48, 96), (240, 240, 240), (224, 240, 224), (208, 240, 208), (192, 224, 192), (176, 208, 176), (160, 192, 160), (144, 176, 144), (128, 160, 128), (112, 144, 112), (96, 112, 96), (0, 208, 160), (0, 192, 144), (0, 176, 128), (128, 224, 96)]
CL_MENU = [(0, 0, 0), (16, 16, 16), (240, 240, 240), (240, 240, 144), (240, 224, 0), (240, 192, 0), (240, 160, 0), (64, 48, 128), (160, 240, 240), (96, 224, 240), (48, 192, 240), (0, 160, 240), (224, 240, 192), (208, 240, 144), (144, 224, 96), (96, 192, 48)]


def load_cells():
    d = open(PAC, 'rb').read()[OFF10F:OFF10F + SZ10F]
    b = np.frombuffer(d, np.uint8).reshape(-1, 16, 8)
    return np.stack([b & 15, b >> 4], 3).reshape(-1, 16, 16).copy()


def pack_cells(C):
    lo = C[:, :, 0::2].astype(np.uint8); hi = C[:, :, 1::2].astype(np.uint8)
    return (lo | (hi << 4)).tobytes()


def tilemap_records():
    d = open(PAC, 'rb').read()
    out = []
    for i in range(0, 0x1ECC, 12):
        s, wh, x, y, n, f = struct.unpack_from('<HHhhHH', d, OFF2C + i)
        w, h = wh & 255, wh >> 8
        out.append([struct.unpack_from('<H', d, OFF2C + 2 * (s + k))[0] for k in range(w * h)])
    return out


def read_tsv():
    rows = list(csv.DictReader(open(TSV, encoding='utf-8'), delimiter='\t'))
    out = []
    for r in rows:
        c = r['칸']
        if '-' in c:
            a, b = map(int, c.split('-')); cells = list(range(a, b + 1))
        else:
            cells = [int(x) for x in c.split(',')]
        out.append((int(r['번호']), r['구분'], r['원문'], cells, r['번역']))
    return out


def check_plates_against_tilemap(items):
    """이름판 글자 칸 5개가 타일맵 기록(156,-,c1,158,c2,160,...)과 같은지 검산."""
    recs = tilemap_records(); found = set()
    for t in recs:
        for i in range(len(t) - 11):
            if t[i] & 0x3ff == 156 and t[i + 1] == 0xffff and t[i + 3] & 0x3ff == 158:
                found.add(tuple(t[i + 2 + 2 * k] & 0x3ff for k in range(5)))
    want = set(tuple(c) for _, k, _, c, _ in items if k == '아이템이름')
    assert want == found, (want ^ found)


# ---------------------------------------------------------------- 글자 알파
def aa_text(txt, fontpath, h, track=0):
    """«한» 잉크 높이 h 가 되게 SS 배로 그려 평균 축소 → 알파. 반환 (알파, 윗선 기준 y0=0)."""
    best = None
    for s in range(6 * SS, 60 * SS):
        f = ImageFont.truetype(fontpath, s); bx = f.getbbox('한')
        if bx[3] - bx[1] <= h * SS:
            best = f
        else:
            break
    f = best; top = f.getbbox('한')[1]
    # 글자별 진행폭 + 자간(track px)
    xs = []; x = 0
    for ch in txt:
        xs.append(x); x += f.getlength(ch) + track * SS
    W = int(x + 4 * SS); W = (W + SS - 1) // SS * SS; H = (h + 4) * SS
    im = Image.new('L', (W, H)); dr = ImageDraw.Draw(im)
    for ch, cx in zip(txt, xs):
        dr.text((cx + SS, -top + SS), ch, font=f, fill=255)
    a = np.array(im).astype(float) / 255
    a = a.reshape(H // SS, SS, W // SS, SS).mean((1, 3))
    ys = np.where(a.max(1) > 0.03)[0]; xs_ = np.where(a.max(0) > 0.03)[0]
    return a[1:ys.max() + 1, xs_.min():xs_.max() + 1]


def squeeze(al, maxw):
    if al.shape[1] <= maxw:
        return al
    return np.clip(np.array(Image.fromarray(al.astype(np.float32), 'F').resize((maxw, al.shape[0]), Image.LANCZOS)), 0, 1)


# ---------------------------------------------------------------- 이름판
def blank_plate(C, items):
    P = np.stack([np.hstack([C[c] for c in cells]) for _, k, _, cells, _ in items if k == '아이템이름'])
    blank = np.full((16, 80), -1)
    for y in range(16):
        for x in range(80):
            v = P[:, y, x]
            if (v == v[0]).all():
                blank[y, x] = v[0]
            else:
                bg = v[(v >= 12) & (v <= 14)]
                if len(bg):
                    assert (bg == bg[0]).all()
                    blank[y, x] = bg[0]
    # 한 번도 바탕이 안 드러난 화소 = 위아래·좌우 가까운 바탕으로
    while (blank < 0).any():
        for y, x in zip(*np.where(blank < 0)):
            nb = [blank[yy, xx] for yy, xx in ((y, x - 1), (y, x + 1), (y - 1, x), (y + 1, x))
                  if 0 <= yy < 16 and 0 <= xx < 80 and blank[yy, xx] >= 12]
            if nb:
                blank[y, x] = max(set(nb), key=nb.count)
    return blank


def draw_plate(blank, txt, xlim=(1, 78)):
    """빈 판(16×80) 위에 흰 몸통 + (1,1) 그림자 B, AA 는 2..B 계단. xlim = 잉크(그림자 포함) 허용 범위."""
    al = aa_text(txt, F_PLATE, 13)
    al = squeeze(al, xlim[1] - xlim[0])          # 그림자 1px 포함 폭
    al = np.clip((al - 0.12) / 0.55, 0, 1)       # 몸통 또렷하게(원본 = 흰 1px 획 + 진한 그림자)
    h, w = al.shape
    x0 = int(round((xlim[0] + xlim[1] - 1 - w) / 2)); y0 = 1
    A = np.zeros((16, 80)); S = np.zeros((16, 80))
    A[y0:y0 + h, x0:x0 + w] = al
    S[y0 + 1:y0 + 1 + h, x0 + 1:x0 + 1 + w] = al
    out = blank.copy()
    pal = np.array(CL_PLATE, float)
    white, dark = pal[2], pal[11]
    for y in range(16):
        for x in range(80):
            a, s = A[y, x], S[y, x]
            if a < 0.12 and s < 0.35:
                continue
            bgc = pal[blank[y, x]]
            under = s * dark + (1 - s) * bgc
            col = a * white + (1 - a) * under
            cand = list(range(2, 12)) + [blank[y, x]]
            out[y, x] = min(cand, key=lambda i: ((pal[i] - col) ** 2).sum())
    return out, (x0, x0 + w + 1)


# ---------------------------------------------------------------- 메뉴 큰 글씨
def menu_row_index(C, cells):
    """원본 메뉴 칸 몸통(0·7 아님)의 행별 최빈 번호 → 세로 그라데이션 표"""
    M = np.hstack([C[c] for c in cells])
    rows = []
    for y in range(16):
        v = M[y][(M[y] != 0) & (M[y] != 7)]
        rows.append(int(np.bincount(v).argmax()) if len(v) else None)
    return rows


def draw_menu(txt, ncell, rowidx, solid=None, align='c'):
    W = ncell * 16
    al = aa_text(txt, F_MENU, 12, track=1)
    al = squeeze(al, W - 5)
    h, w = al.shape
    body = np.zeros((16, W)); y0 = (16 - h) // 2
    x0 = {'c': (W - w) // 2, 'r': W - w - 1, 'l': 1}[align]      # «배틀» 앞 낱말은 오른쪽, «배틀» 은 왼쪽에 붙임(12-12 하스피 «배틀 사이 벌어짐»)
    body[y0:y0 + h, x0:x0 + w] = al
    # 테두리 = 몸통을 반지름 2 원판으로 넓힘
    yy, xx = np.mgrid[-2:3, -2:3]; disk = (yy ** 2 + xx ** 2) <= 5
    bm = body >= 0.45
    ol = np.zeros_like(bm)
    for dy, dx in zip(*np.where(disk)):
        dy -= 2; dx -= 2
        sh = np.roll(np.roll(bm, dy, 0), dx, 1)
        if dy > 0: sh[:dy] = False
        if dy < 0: sh[dy:] = False
        if dx > 0: sh[:, :dx] = False
        if dx < 0: sh[:, dx:] = False
        ol |= sh
    out = np.zeros((16, W), int)
    out[ol] = 7
    for y in range(16):
        idx = solid if solid is not None else (rowidx[y] if rowidx[y] is not None else 2)
        out[y][bm[y]] = idx
    return out


# ---------------------------------------------------------------- 만들기
def build(solid_menu=None):
    C = load_cells(); orig = C.copy()
    items = read_tsv()
    check_plates_against_tilemap(items)
    blank = blank_plate(orig, items)
    plates = {}
    # 1·2번: 끝 칸 163 공유 → 앞 4칸(x<64) 안에만, 끝 칸 = 빈 판
    for n, kind, src, cells, kr in items:
        if kind != '아이템이름':
            continue
        xlim = (1, 63) if n in (1, 2) else (1, 78)
        img, ext = draw_plate(blank, kr, xlim)
        plates[n] = (cells, img, ext)
    # 8·29번: 첫 칸 229 공유 → 같은 그림이어야 함
    a, b = plates[8][1][:, :16], plates[29][1][:, :16]
    shared_ok = (a == b).all()
    for n, (cells, img, ext) in plates.items():
        for k, c in enumerate(cells):
            if c == 229 and n == 29:
                continue                     # 8번 그림 사용
            C[c] = img[:, k * 16:(k + 1) * 16]
    # 메뉴
    menu_cells = [c for _, k, _, cells, _ in items if k == '메뉴' for c in cells]
    rowidx = menu_row_index(orig, menu_cells)
    menus = {}
    for n, kind, src, cells, kr in items:
        if kind != '메뉴':
            continue
        img = draw_menu(kr, len(cells), rowidx, solid_menu, MENU_ALIGN.get(n, 'c'))
        for k, c in enumerate(cells):
            C[c] = img[:, k * 16:(k + 1) * 16]
        menus[n] = (cells, img)
    C[399] = 0                       # 서바이벌·라이벌 줄 사이 칸 — 원본 «ル» 끝자락 찌꺼기 지움(12-12 하스피 «벌 옆에 찌꺼기»)
    return orig, C, items, plates, menus, shared_ok, rowidx


def to_rgb(img, pal, S=4):
    pal = np.array(pal, np.uint8)
    rgb = pal[img]
    rgb[img == 0] = (40, 40, 48)   # 투명 = 짙은 회색
    return Image.fromarray(rgb).resize((img.shape[1] * S, img.shape[0] * S), Image.NEAREST)


def preview(path, solid_menu=None):
    orig, C, items, plates, menus, shared_ok, rowidx = build(solid_menu)
    S = 4; rows = []
    font = ImageFont.truetype(r'C:\Windows\Fonts\malgun.ttf', 18)
    jfont = ImageFont.truetype(r'C:\Windows\Fonts\msgothic.ttc', 18)
    for n, kind, src, cells, kr in items:
        o = np.hstack([orig[c] for c in cells]); k = np.hstack([C[c] for c in cells])
        if kind == '아이템이름':
            o = np.hstack([orig[156], o]); k = np.hstack([C[156], k])
        pal = CL_PLATE if kind == '아이템이름' else CL_MENU
        rows.append(((f'{n}. ', src, f' → {kr}'), to_rgb(o, pal, S), to_rgb(k, pal, S)))
    colw = max(r[1].width for r in rows)
    H = sum(r[1].height + 34 for r in rows) + 60
    im = Image.new('RGB', (40 + colw * 2 + 40, H), (24, 24, 30)); dr = ImageDraw.Draw(im)
    dr.text((40, 10), '원본', fill='white', font=font); dr.text((80 + colw, 10), '한글', fill='white', font=font)
    y = 44
    for label, a, b in rows:
        x = 40
        for part, fnt in zip(label, (font, jfont, font)):
            dr.text((x, y), part, fill=(200, 200, 120), font=fnt); x += dr.textlength(part, font=fnt)
        y += 24
        im.paste(a, (40, y)); im.paste(b, (80 + colw, y)); y += a.height + 10
    im.save(path)
    return shared_ok


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'preview'
    if cmd == 'preview':
        out = os.path.join(ROOT, 'work', 'review', 'gfx10f_preview.png')
        ok = preview(out)
        print('미리보기', out, '| 229 공유 칸 같음' if ok else '| ⚠229 공유 칸 다름')
    elif cmd == 'build':
        orig, C, *_ , ok, _ = build()
        assert ok, '229 공유 칸이 8·29번에서 다름'
        data = pack_cells(C); assert len(data) == SZ10F
        out = os.path.join(ROOT, 'work', 'build', 'gfx10f.bin')
        open(out, 'wb').write(data); print('씀', out, len(data))
