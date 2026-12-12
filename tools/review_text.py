# -*- coding: utf-8 -*-
"""판독 전수 검토(문맥) — 12-11.
  python tools/review_text.py dump        → work/review/text_all.txt (번호·출처·글, 줄 끝 공백 뺌) + cells.json(번호 → 칸별 해시)
  python tools/review_text.py fix FILE    → FILE(줄마다 «번호 TAB 칸위치(0부터) TAB 바른 글자») 를 해시로 바꿔
                                            work/glyphs/manual.tsv 에 덧붙임(근거 = 문맥 검토 + 번호). 같은 해시에 다른 답이 오면 중단.
  python tools/review_text.py sheet FILE  → 고친 칸의 그림 | 지금 판독 | 바른 글자(메이리오) 대조판 work/review/fix_sheet_NN.png"""
import json, os, sys, collections
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from glyphs import story, selmes, edits, pldlg, h, blank
from decode import ch, man
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'work', 'review'); os.makedirs(OUT, exist_ok=True)
MAN = os.path.join(ROOT, 'work', 'glyphs', 'manual.tsv')


def lines():
    for nm, fn in (('story', story), ('selmes', selmes), ('edits', edits), ('pldlg', pldlg)):
        for name, line, f in fn():
            cells = [None if (x >= len(f) or blank(f[x])) else f[x] for x in line]
            yield nm, name, cells


def dump():
    cj = {}; out = []
    for n, (nm, name, cells) in enumerate(lines()):
        t = ''.join('　' if c is None else ch(h(c)) for c in cells).rstrip('　')
        cj[n] = [None if c is None else h(c) for c in cells]
        out.append('%d\t%s\t%s' % (n, name, t))
    open(os.path.join(OUT, 'text_all.txt'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    json.dump(cj, open(os.path.join(OUT, 'cells.json'), 'w'))
    print(len(out), '줄')


def load_fix(path):
    """줄: «번호 TAB 칸위치 TAB 바른 글자» 또는 «번호 TAB 앞뒤글[틀린글자]앞뒤글 TAB 바른 글자»
    (대괄호 없으면 앞뒤글 속 첫 〔해시〕 칸). 위치는 칸 단위로 맞춤(〔해시〕 = 칸 하나)."""
    cj = json.load(open(os.path.join(OUT, 'cells.json')))
    rows = []
    for ln in open(path, encoding='utf-8'):
        if not ln.strip() or ln.startswith('#'): continue
        n, pos, c = ln.rstrip('\n').split('\t')[:3]
        if not pos.isdigit():
            parts = ['　' if k is None else ch(k) for k in cj[n]]
            starts, t = [], ''
            for x in parts: starts.append(len(t)); t += x
            if '[' in pos:
                a = pos.index('['); pat = pos.replace('[', '').replace(']', '')
            else:
                pat = pos; a = pos.index('〔')
            i = t.find(pat)
            assert i >= 0 and t.find(pat, i + 1) < 0, ('문맥 못 찾음/여러 곳', n, pos, t)
            pos = starts.index(i + a)
        k = cj[n][int(pos)]
        assert k, ('빈칸', n, pos)
        rows.append((k, c, n, int(pos)))
    return rows


def fix(path):
    rows = load_fix(path); want = collections.defaultdict(set)
    for k, c, n, pos in rows: want[k].add(c)
    bad = {k: v for k, v in want.items() if len(v) > 1}
    if bad: raise SystemExit('같은 그림에 다른 답: %s' % bad)
    old = {}
    if os.path.exists(MAN):
        for ln in open(MAN, encoding='utf-8'):
            p = ln.rstrip('\n').split('\t')
            if len(p) >= 2 and not ln.startswith('#'): old[p[0]] = p[1]
    add = 0
    with open(MAN, 'a', encoding='utf-8') as o:
        for k, v in want.items():
            c = next(iter(v))
            if old.get(k) == c: continue
            n = next(r[2] for r in rows if r[0] == k)
            o.write('%s\t%s\t문맥 검토 12-11 (줄 %s, 이전 판독 %s)\n' % (k, c, n, ch(k))); add += 1
    print('manual.tsv 에 %d개 추가' % add)


def sheet(path):
    rows = load_fix(path); seen = []; cells = {}
    for nm, name, cs in lines():
        for c in cs:
            if c is not None: cells[h(c)] = c
    for r in rows:
        if r[0] not in [s[0] for s in seen]: seen.append(r)
    font = ImageFont.truetype('C:/Windows/Fonts/meiryo.ttc', 40)
    small = ImageFont.truetype('C:/Windows/Fonts/meiryo.ttc', 13)
    per = 48
    for s in range(0, len(seen), per):
        im = Image.new('L', (6 * 240, 8 * 80), 255); d = ImageDraw.Draw(im)
        for j, (k, c, n, pos) in enumerate(seen[s:s + per]):
            x, y = (j % 6) * 240, (j // 6) * 80
            a = np.frombuffer(cells[k], np.uint8); px = np.zeros(256, np.uint8); px[0::2] = a & 15; px[1::2] = a >> 4
            g = np.where(px.reshape(16, 16) >= 2, 0, np.where(px.reshape(16, 16) == 1, 150, 255)).astype(np.uint8)
            im.paste(Image.fromarray(g).resize((64, 64), Image.NEAREST), (x + 4, y + 4))
            d.text((x + 76, y + 6), ch(k), fill=128, font=font)
            d.text((x + 130, y + 6), c, fill=0, font=font)
            d.text((x + 76, y + 60), '%s #%d' % (k[:6], j + s), fill=0, font=small)
        im.save(os.path.join(OUT, 'fix_sheet_%02d.png' % (s // per)))
    print(len(seen), '칸 · 판', (len(seen) + per - 1) // per)


def allsheet():
    """모든 그림을 판독 글자 순으로: 그림(4배) + 지금 판독 + 해시 앞 5자리. work/review/all_NN.png (12×10 = 120칸)"""
    cells = {}; cnt = collections.Counter()
    for nm, name, cs in lines():
        for c in cs:
            if c is not None: k = h(c); cells[k] = c; cnt[k] += 1
    ks = sorted(cells, key=lambda k: (ch(k), -cnt[k]))
    font = ImageFont.truetype('C:/Windows/Fonts/meiryo.ttc', 26)
    small = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 12)
    per, cols = 120, 12
    for s in range(0, len(ks), per):
        im = Image.new('L', (cols * 112, 10 * 76), 255); d = ImageDraw.Draw(im)
        for j, k in enumerate(ks[s:s + per]):
            x, y = (j % cols) * 112, (j // cols) * 76
            a = np.frombuffer(cells[k], np.uint8); px = np.zeros(256, np.uint8); px[0::2] = a & 15; px[1::2] = a >> 4
            g = np.where(px.reshape(16, 16) >= 2, 0, np.where(px.reshape(16, 16) == 1, 150, 255)).astype(np.uint8)
            im.paste(Image.fromarray(g).resize((64, 64), Image.NEAREST), (x + 2, y + 2))
            d.text((x + 70, y + 4), ch(k), fill=0, font=font)
            d.text((x + 68, y + 44), k[:5], fill=0, font=small)
            d.rectangle((x, y, x + 111, y + 75), outline=200)
        im.save(os.path.join(OUT, 'all_%02d.png' % (s // per)))
    print(len(ks), '그림 · 판', (len(ks) + per - 1) // per)


def hfix(path):
    """줄마다 «해시앞(4자 이상) TAB 바른 글자» → manual.tsv"""
    cells = {}
    for nm, name, cs in lines():
        for c in cs:
            if c is not None: cells[h(c)] = 1
    old = {}
    for ln in open(MAN, encoding='utf-8'):
        p = ln.rstrip('\n').split('\t')
        if len(p) >= 2 and not ln.startswith('#'): old[p[0]] = p[1]
    add = 0
    with open(MAN, 'a', encoding='utf-8') as o:
        for ln in open(path, encoding='utf-8'):
            if not ln.strip() or ln.startswith('#'): continue
            pre, c = ln.rstrip('\n').split('\t')[:2]
            m = [k for k in cells if k.startswith(pre)]
            assert len(m) == 1, (pre, m)
            if old.get(m[0]) == c: continue
            o.write('%s\t%s\t그림 검토 12-11 (이전 판독 %s)\n' % (m[0], c, ch(m[0]))); add += 1
    print('manual.tsv 에 %d개 추가' % add)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1]
    if a == 'dump': dump()
    elif a == 'fix': fix(sys.argv[2])
    elif a == 'sheet': sheet(sys.argv[2])
    elif a == 'allsheet': allsheet()
    elif a == 'hfix': hfix(sys.argv[2])
