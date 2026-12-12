# -*- coding: utf-8 -*-
"""타이틀 그림 글자 (12-12 하스피 «타이틀은 왜 안했어») — STAGE/OP.PAC 0x1E·0x1F (tools/opspr.py)
  ① 로고 두루마리 «ポケット / ファイター» → «포켓 / 파이터» : 기록 507·525·526·527·552 (팔레트 11: 10 빨강 글자·11·12 가장자리·13 종이)
  python tools/title_gfx.py   → work/review/title_preview.png (원본 | 한글, 실제 색 3배)"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import opspr, struct

F_SCROLL = r'C:\claude\utils\font\jua\Jua-Regular.ttf'
SCROLL_REF = 527
SCROLL_RECS = [507, 525, 526, 527, 552]
TXT, PAPER = (10, 11, 12), 13
LINES = [('포켓', (12, 26)), ('파이터', (27, 38))]       # 527 판 기준 줄과 세로 범위


def ink_line(text, h, font, SS=4, bold=1):
    f = ImageFont.truetype(font, h * SS * 1.25)
    l, t, r, b = f.getbbox(text)
    im = Image.new('L', (r - l + 8 * SS, b - t + 8 * SS), 0)
    ImageDraw.Draw(im).text((4 * SS - l, 4 * SS - t), text, fill=255, font=f, stroke_width=bold * SS // 2, stroke_fill=255)
    a = np.array(im, np.float32) / 255
    ys, xs = np.nonzero(a > 0.05); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    H = h; W = max(1, round(a.shape[1] * H / a.shape[0]))
    return np.array(Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS), np.float32) / 255


def scroll_text_layer(ref):
    """527 판 좌표의 한글 덮개(0=없음, 10·11·12)"""
    lay = np.zeros(ref.shape, np.uint8)
    tm = np.isin(ref, TXT)
    for text, (y0, y1) in LINES:
        band = tm[y0:y1 + 1]; xs = np.nonzero(band.any(0))[0]; x0, x1 = xs.min(), xs.max()
        a = ink_line(text, y1 - y0 + 1 - 2, F_SCROLL, bold=0)
        tw = int((x1 - x0 + 1) * 0.92)                              # 원래 줄 폭에 맞춰 넓힘
        a = np.array(Image.fromarray((a * 255).astype(np.uint8)).resize((tw, a.shape[0]), Image.LANCZOS), np.float32) / 255
        ox = x0 + (x1 - x0 + 1 - a.shape[1]) // 2
        sub = lay[y0:y0 + a.shape[0], ox:ox + a.shape[1]]
        lv = np.where(a >= 0.6, 10, np.where(a >= 0.35, 11, np.where(a >= 0.15, 12, 0))).astype(np.uint8)
        sub[lv > 0] = lv[lv > 0]
    return lay


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            sh = np.zeros_like(m)
            sh[max(0, dy):m.shape[0] + min(0, dy), max(0, dx):m.shape[1] + min(0, dx)] = m[max(0, -dy):m.shape[0] - max(0, dy), max(0, -dx):m.shape[1] - max(0, dx)]
            out |= sh
    return out


def best_shift(mask, refmask, R=14):
    best = (-1, 0, 0)
    H, W = mask.shape
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            sh = np.zeros_like(refmask)
            ys, ye = max(0, dy), min(H, refmask.shape[0] + dy); xs, xe = max(0, dx), min(W, refmask.shape[1] + dx)
            if ye <= ys or xe <= xs: continue
            sh[ys:ye, xs:xe] = refmask[ys - dy:ye - dy, xs - dx:xe - dx][:ye - ys, :xe - xs] if False else 0
            sc = (mask[ys:ye, xs:xe] & refmask[ys - dy:ye - dy, xs - dx:xe - dx]).sum()
            if sc > best[0]: best = (sc, dy, dx)
    return best


def scroll_frames(t8, t7):
    ref, _ = opspr.canvas(t8, t7, SCROLL_REF)
    lay = scroll_text_layer(ref); refm = np.isin(ref, TXT)
    out = {}
    for r in SCROLL_RECS:
        cv, R = opspr.canvas(t8, t7, r)
        m = np.isin(cv, TXT)
        sc, dy, dx = best_shift(m, refm)
        new = cv.copy()
        ys, xs = np.nonzero(m)
        new[m] = PAPER                                          # 원래 글자 지움(종이색)
        paint0 = (cv == PAPER) | m
        H, W = cv.shape
        zone = np.zeros_like(m)                                  # 원래 글자가 보이던 줄별 가로 범위만
        for _, (y0, y1) in LINES:
            b0, b1 = max(0, y0 + dy - 1), min(H, y1 + dy + 2)
            xs_ = np.nonzero(m[b0:b1].any(0))[0]
            if len(xs_): zone[b0:b1, max(0, xs_.min() - 2):xs_.max() + 3] = True
        if m.sum() < 100:                                        # 조각만 보이는 판(525): 원래 조각 둘레만
            zone = dilate(m, 2)
        paint = paint0 & zone
        for y in range(lay.shape[0]):
            for x in range(lay.shape[1]):
                v = lay[y, x]
                if not v: continue
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and paint[yy, xx]: new[yy, xx] = v
        out[r] = (cv, new, R, (sc, dy, dx, int(m.sum())))
    return out


def pal_of(state, p):
    v = np.frombuffer(open(os.path.join(ROOT, 'work', 'states', 'x', state, 'vram.bin'), 'rb').read(), np.uint16).reshape(512, 1024)
    x, y = ((p & 15) * 16, 480 + ((p >> 4) & 1)) if p < 0x20 else ((p & 15) * 16, 511)
    c = v[y, x:x + 16]; pal = np.stack([(c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3], 1).astype(np.uint8)
    pal[0] = (50, 50, 60); return pal


def preview(frames, path):
    pal = pal_of('타이틀', 11)
    rows = []
    for r, (cv, new, R, info) in frames.items():
        a = pal[cv]; b = pal[new]
        row = np.concatenate([np.pad(a, ((3, 3), (3, 3), (0, 0))), np.pad(b, ((3, 3), (3, 3), (0, 0)))], 1)
        rows.append(row)
    W = max(x.shape[1] for x in rows)
    img = np.concatenate([np.pad(x, ((0, 0), (0, W - x.shape[1]), (0, 0))) for x in rows], 0)
    Image.fromarray(img).resize((img.shape[1] * 4, img.shape[0] * 4), Image.NEAREST).save(path)



# 하스피가 그려 준 두루마리 글자(my files/할일/031f5cb6-….png, 12-12) — 판 5장 = 507·525·526·527·552 순서
USER_SCROLL = os.path.join(ROOT, 'my files', '할일', '031f5cb6-5419-45ed-bb1f-894c7ed48017.png')
USER_PANELS = [(12, 378), (403, 719), (743, 1070), (1094, 1455), (1479, 1919)]


def user_scroll_frames(t8, t7):
    """주신 그림의 빨간 글자를 판마다 두루마리 외곽 범위로 맞춰 원래 칸 크기로 옮김 → 10·11·12."""
    im = np.array(Image.open(USER_SCROLL).convert('RGB')).astype(np.int16)
    out = {}
    for r, (y0, y1) in zip(SCROLL_RECS, USER_PANELS):
        cv, R = opspr.canvas(t8, t7, r)
        P = im[y0:y1 + 1]
        mx, mn = P.max(2), P.min(2)
        sil = ((mx - mn) > 45) | (mx > 200)                      # 배경 회색 아닌 곳 = 두루마리
        ys, xs = np.nonzero(sil); py0, py1, px0, px1 = ys.min(), ys.max(), xs.min(), xs.max()
        cys, cxs = np.nonzero(cv > 0); cy0, cy1, cx0, cx1 = cys.min(), cys.max(), cxs.min(), cxs.max()
        red = ((P[..., 0] > 170) & (P[..., 1] < 120) & (P[..., 2] < 120)).astype(np.float32)
        H, W = cv.shape
        new = cv.copy(); m = np.isin(cv, TXT); new[m] = PAPER
        paint = (cv == PAPER) | m
        sy = (py1 - py0 + 1) / (cy1 - cy0 + 1); sx = (px1 - px0 + 1) / (cx1 - cx0 + 1)
        for y in range(H):
            for x in range(W):
                if not paint[y, x]: continue
                ya = int(py0 + (y - cy0) * sy); yb = max(ya + 1, int(py0 + (y + 1 - cy0) * sy))
                xa = int(px0 + (x - cx0) * sx); xb = max(xa + 1, int(px0 + (x + 1 - cx0) * sx))
                if ya < 0 or xa < 0 or yb > red.shape[0] or xb > red.shape[1]: continue
                cvg = red[ya:yb, xa:xb].mean()
                if cvg >= 0.5: new[y, x] = 10
                elif cvg >= 0.3: new[y, x] = 11
                elif cvg >= 0.15: new[y, x] = 12
        out[r] = (cv, new, R, (round(sx, 2), round(sy, 2)))
    return out


# ---------------------------------------------------------------- ② 모드 로고 «つくってふぁいたー» → «만드는 / 파이터» (기록 1, 팔레트 30)
MODE_REC = 1
F_MODE = r'C:\claude\utils\font\jua\Jua-Regular.ttf'
MODE_LINES = [('만드는', 7, 16, 15), ('파이터', 25, 33, 15)]      # (글, x0, y0, 높이) — 원래 두 줄 엇갈림
MODE_COLORS = [(10, 9), (7, 6), (13, 12), (5, 4), (9, 10), (7, 6)]   # 글자마다 (몸통, 아래 그늘) — 원래 つ·く·て·ふ·あ… 색
OUTLINE, OVAL, RIM, RIM2 = 1, 11, 4, 5


def glyph_mask(ch, h, font):
    """4배로 그려 평균 → 0.45 로 가름(덩어리 안 지게)"""
    a = ink_line(ch, h, font, bold=0)
    return a >= 0.45


def mode_logo(cv):
    H, W = cv.shape
    new = np.zeros_like(cv)
    # 타원: 원래 타원 화소(B·4·5) 둘레에 맞춘 채운 타원
    ys, xs = np.nonzero(np.isin(cv, (OVAL, RIM, RIM2)))
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    ry, rx = (ys.max() - ys.min()) / 2, (xs.max() - xs.min()) / 2
    yy, xx = np.mgrid[0:H, 0:W]; e = ((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2
    new[e <= 1.0] = RIM2; new[e <= 0.88] = OVAL
    body = np.zeros((H, W), np.int16) - 1; shade = np.zeros((H, W), np.int16)
    k = 0
    for text, x0, y0, h in MODE_LINES:
        x = x0
        for ch in text:
            g = glyph_mask(ch, h, F_MODE); gh, gw = g.shape
            c1, c2 = MODE_COLORS[k % len(MODE_COLORS)]; k += 1
            sub = (slice(y0, y0 + gh), slice(x, x + gw))
            b = body[sub]; b[g[:b.shape[0], :b.shape[1]]] = c1
            s_ = shade[sub]; low = np.zeros_like(g); low[gh * 2 // 3:] = g[gh * 2 // 3:]
            s_[low[:s_.shape[0], :s_.shape[1]]] = c2
            x += gw + 3
    m = body >= 0
    ol = dilate(m, 2)
    new[ol] = OUTLINE
    new[m] = np.where(shade[m] > 0, shade[m], body[m]).astype(np.uint8)
    return new


# ---------------------------------------------------------------- ③ 저스티스 학원 로고 «私立 … 体験版» → «사립 … 체험판» (기록 492)
JUS_REC = 492
JUS_BIG = ('체험판', (17, 31), (17, 62))       # (글, (y0,y1), (x0,x1)) 원래 体験版 범위
JUS_SMALL = ('사립', (1, 8), (22, 41))          # 원래 私立
F_G14 = r'C:\claude\utils\font\Galmuri-v2.40.3\Galmuri14.ttf'
F_G7 = r'C:\claude\utils\font\Galmuri-v2.40.3\Galmuri7.ttf'
JUS_TXT = (1, 2, 3, 4)


def fill_from_neighbors(cv, hole):
    out = cv.copy(); hole = hole.copy()
    for _ in range(40):
        if not hole.any(): break
        nxt = hole.copy()
        for y, x in zip(*np.nonzero(hole)):
            vals = [out[y + dy, x + dx] for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1))
                    if 0 <= y + dy < cv.shape[0] and 0 <= x + dx < cv.shape[1] and not hole[y + dy, x + dx]]
            if vals:
                out[y, x] = np.bincount(vals).argmax(); nxt[y, x] = False
        hole = nxt
    return out


def bitmap_text(text, font, size):
    f = ImageFont.truetype(font, size)
    l, t, r, b = f.getbbox(text)
    im = Image.new('L', (r - l + 2, b - t + 2), 0); ImageDraw.Draw(im).text((1 - l, 1 - t), text, fill=255, font=f)
    a = np.array(im) > 127; ys, xs = np.nonzero(a)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def jus_text(new, spec, font, size, grad, spacing=0):
    text, (y0, y1), (x0, x1) = spec
    parts = [bitmap_text(c, font, size) for c in text]
    gh = max(p.shape[0] for p in parts); tw = sum(p.shape[1] for p in parts) + (len(parts) - 1) * (1 + spacing)
    m = np.zeros(new.shape, bool)
    yy = y0 + (y1 - y0 + 1 - gh) // 2; xx = x0 + (x1 - x0 + 1 - tw) // 2
    for p in parts:
        m[yy + gh - p.shape[0]:yy + gh, xx:xx + p.shape[1]] |= p; xx += p.shape[1] + 1 + spacing
    new[dilate(m, 1) & ~m] = 1
    rows = np.nonzero(m.any(1))[0]
    for y in rows:
        frac = (y - rows.min()) / max(1, rows.max() - rows.min())
        new[y][m[y]] = grad[min(len(grad) - 1, int(frac * len(grad)))]
    return new


def justice_logo(cv):
    hole = np.zeros(cv.shape, bool)
    for _, (y0, y1), (x0, x1) in (JUS_BIG, JUS_SMALL):
        reg = np.zeros(cv.shape, bool); reg[y0:y1 + 1, x0:x1 + 1] = True
        hole |= reg & np.isin(cv, JUS_TXT)
    new = fill_from_neighbors(cv, hole)
    new = jus_text(new, JUS_BIG, F_G14, 15, (6, 5, 5, 4), spacing=2)
    new = jus_text(new, JUS_SMALL, F_G7, 8, (6, 5, 4))
    return new


def logos(t8, t7):
    out = {}
    cv, R = opspr.canvas(t8, t7, MODE_REC); out[MODE_REC] = (cv, mode_logo(cv), R, 30)
    cv, R = opspr.canvas(t8, t7, JUS_REC); out[JUS_REC] = (cv, justice_logo(cv), R, 0)
    return out


def preview_logos(lg, path):
    rows = []
    for r, (cv, new, R, p) in lg.items():
        pal = pal_of('타이틀', p)
        rows.append(np.concatenate([np.pad(pal[cv], ((3, 3), (3, 3), (0, 0))), np.pad(pal[new], ((3, 3), (3, 3), (0, 0)))], 1))
    W = max(x.shape[1] for x in rows)
    img = np.concatenate([np.pad(x, ((0, 0), (0, W - x.shape[1]), (0, 0))) for x in rows], 0)
    Image.fromarray(img).resize((img.shape[1] * 5, img.shape[0] * 5), Image.NEAREST).save(path)


# ---------------------------------------------------------------- 넣기
def all_records(t8):
    nrec = struct.unpack_from('<H', t8, 0)[0] * 4 // 12
    out = {}
    for r in range(nrec):
        a, w, h, pw, ph, n, z = struct.unpack_from('<HBBHHHH', t8, 12 * r)
        ok = w * h > 0 and 4 * a >= 12 * nrec and 4 * a + 4 + 4 * n <= len(t8) and n <= 400
        out[r] = (a, w, h, pw, ph, n, z, ok)
    return nrec, out


def build(pac):
    from cellz import pack, unpack
    t8 = bytearray(pac[opspr.O8:opspr.O8 + opspr.S8]); t7 = bytearray(pac[opspr.O7:opspr.O7 + opspr.S7])
    nrec, recs = all_records(t8)
    news = {}
    for r, (cv, new, R, _) in user_scroll_frames(bytes(t8), bytes(t7)).items(): news[r] = new
    for r, (cv, new, R, _) in logos(bytes(t8), bytes(t7)).items(): news[r] = new
    # 쓰는 칸(바뀌지 않는 기록)
    keep_cells = set()
    for r, (a, w, h, pw, ph, n, z, ok) in recs.items():
        if ok and r not in news:
            for v in struct.unpack_from('<%dI' % n, t8, 4 * a + 4): keep_cells.add(v & 0xFFFFFF)
    # 기존 칸 내용 → 오프셋 (같은 그림이면 다시 씀, 뒤집기 없이)
    content = {}
    for o in sorted(keep_cells):
        try: content.setdefault(unpack(t7, o)[0], o)
        except IndexError: pass
    # 빈 자리: 바뀌는 기록만 쓰던 옛 칸 + 아무도 안 쓰는 바이트
    cov = bytearray(len(t7))
    for o in keep_cells:
        try: _, e = unpack(t7, o)
        except IndexError: continue
        cov[o:e] = b'\1' * (e - o)
    spans = []; i = 0
    while i < len(t7):
        if not cov[i]:
            j = i
            while j < len(t7) and not cov[j]: j += 1
            spans.append([i, j]); i = j
        else: i += 1
    newlists = {}; placed = {}
    for r, new in news.items():
        a, w, h, pw, ph, n, z, ok = recs[r]
        low = struct.unpack_from('<I', t8, 4 * a + 4)[0] >> 24 & 0x3F
        bits = []; lst = []
        for p in range(w * h):
            c = new[(p % h) * 16:(p % h) * 16 + 16, (p // h) * 16:(p // h) * 16 + 16]
            if not c.any(): bits.append(0); continue
            f = c.reshape(-1).astype(np.uint8); b = bytes(f[0::2] | (f[1::2] << 4))
            if b in content: off = content[b]
            elif b in placed: off = placed[b]
            else:
                blob = pack(b); assert unpack(blob)[0] == b
                for sp in spans:
                    if sp[1] - sp[0] >= len(blob):
                        off = sp[0]; t7[off:off + len(blob)] = blob; sp[0] += len(blob); break
                else: raise AssertionError('칸 자리 모자람')
                placed[b] = off
            bits.append(1); lst.append((low << 24) | off)
        newlists[r] = (bits, lst)
    # 목록 다시 깔기
    order = sorted([r for r in recs if recs[r][7]], key=lambda r: recs[r][0])
    first = min(recs[r][0] for r in order)
    out = bytearray(t8[:4 * first]); pos = first; done = {}; newrec = {r: list(recs[r][:7]) for r in recs}
    for r in order:
        a, w, h, pw, ph, n, z, ok = recs[r]
        if a in done and r not in newlists: newrec[r][0] = done[a]; continue
        if r in newlists:
            bits, lst = newlists[r]
            mb = bytearray(b'\xcd' * (((w * h + 7) // 8 + 3) // 4 * 4))
            for k in range(0, len(bits), 8):
                v = 0
                for j, bt in enumerate(bits[k:k + 8]): v |= bt << (7 - j)
                mb[k // 8] = v
            mb = mb[:4] if len(mb) >= 4 else mb + b'\xcd' * (4 - len(mb))
            assert (w * h + 7) // 8 <= 4
            words = bytes(mb) + b''.join(struct.pack('<I', x) for x in lst); n = len(lst)
        else:
            words = bytes(t8[4 * a:4 * a + 4 + 4 * n])
        done.setdefault(a, pos); newrec[r][0] = pos; newrec[r][5] = n
        out += words; pos += len(words) // 4
    tail = bytes(t8[max(4 * (recs[r][0]) + 4 + 4 * recs[r][5] for r in order):])
    out += tail
    assert len(out) <= 0x10000, ('0x1E 자리 넘침', len(out))
    for r in recs: struct.pack_into('<HBBHHHH', out, 12 * r, *newrec[r])
    newpac = bytearray(pac)
    newpac[opspr.O8:opspr.O8 + 0x10000] = bytes(out) + b'\0' * (0x10000 - len(out))
    n_ = struct.unpack_from('<I', pac, 0)[0]
    for i in range(n_):
        t, s_ = struct.unpack_from('<2I', pac, 8 + 8 * i)
        if t == 0x1E: struct.pack_into('<I', newpac, 8 + 8 * i + 4, len(out))
    newpac[opspr.O7:opspr.O7 + len(t7)] = t7
    return bytes(newpac), news, len(placed)


def verify(pac, newpac, news):
    o8, o7 = pac[opspr.O8:opspr.O8 + opspr.S8], pac[opspr.O7:opspr.O7 + opspr.S7]
    n_ = struct.unpack_from('<I', newpac, 0)[0]; s8 = [struct.unpack_from('<2I', newpac, 8 + 8 * i)[1] for i in range(n_) if struct.unpack_from('<2I', newpac, 8 + 8 * i)[0] == 0x1E][0]
    n8, n7 = newpac[opspr.O8:opspr.O8 + s8], newpac[opspr.O7:opspr.O7 + opspr.S7]
    nrec, ro = all_records(o8); _, rn = all_records(n8)
    bad = 0
    for r in ro:
        if not ro[r][7]: continue
        if r in news:
            cv, _ = opspr.canvas(n8, n7, r); bad += not (cv == news[r]).all()
        else:
            a, n = ro[r][0], ro[r][5]; a2 = rn[r][0]
            same = o8[4 * a:4 * a + 4 + 4 * n] == n8[4 * a2:4 * a2 + 4 + 4 * n]
            if same:
                for v in struct.unpack_from('<%dI' % n, o8, 4 * a + 4):
                    o = v & 0xFFFFFF
                    try:
                        if opspr.unpack(o7, o)[0] != opspr.unpack(n7, o)[0]: same = False; break
                    except IndexError: pass
            bad += not same
    return bad


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    d, t8, t7 = opspr.load()
    fr = user_scroll_frames(t8, t7)
    for r, (_, _, _, info) in fr.items(): print(r, '맞춤(겹침,dy,dx,글자화소)', info)
    p = os.path.join(ROOT, 'work', 'review', 'title_preview.png'); preview(fr, p); print(p)
