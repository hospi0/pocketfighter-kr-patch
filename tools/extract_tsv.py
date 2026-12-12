# -*- coding: utf-8 -*-
"""번역용 TSV 뽑기 (12-11) — 판독(work/glyphs/manual.tsv 등)으로 풀어 기록 단위로.
  열: 번호 · 구분 · 위치 · 줄칸(한 줄 최대 칸 수) · 줄수(원문 줄 수) · 원문(화면 줄은 | 로 구분) · 번역
  구분: 스토리(ENDING.MDL, 19칸) · 승리대사(SELMES.MDL, 17칸) · 대전전(PLxx, 19칸) · 만드는파이터(EDITS.MDL, 상자별 EDIT_W · 0 = 원문 길이 이내)
  ⛔뺀 것: 만드는 파이터 이름 입력판(DC44·DCBE·DCF2) · 암호/이름 목록(11F58~) · 끝 자료 조각 → work/tsv/뺀목록.tsv 에 기록
  18KB(18×1024 B, UTF-8) 단위로 나눔 → work/tsv/pf_NN.tsv
  python tools/extract_tsv.py"""
import os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
from glyphs import story, selmes, edits, pldlg, h, blank
from decode import ch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'work', 'tsv'); os.makedirs(OUT, exist_ok=True)
LIMIT = 18 * 1024
EDIT_SKIP_LO = 0x11F58                     # 여기부터 암호·이름 목록·자료 조각
cap = {}                                   # 만드는 파이터 문자열별 원래 칸 수
EDIT_BOARD = {0xDC44, 0xDCBE, 0xDCF2, 0xDD6C}      # 이름 입력판 글자표


# 만드는 파이터 상자 폭(12-11 스샷·원문 공백 위치로 잼). 0 = 원문 길이 이내(짧은 이름·선택지)
EDIT_W = [(0xDDA6, 0), (0xDE08, 10), (0xE136, 0), (0xE3BC, 21), (0xE7BA, 'Q'), (0x10A02, 0), (0x1124A, 12), (0x11A2C, 17)]


def edit_width(off, lines):
    w = 0
    for a, v in EDIT_W:
        if off >= a: w = v
    if w == 'Q':                                   # 질문 말풍선 10 · 짧은 선택지는 원문 길이
        w = 10 if (len(lines) > 1 or max(len(x) for x in lines) >= 9) else 0
    return w


def txt(line, f):
    s = ''.join('　' if (x >= len(f) or blank(f[x])) else ch(h(f[x])) for x in line)
    return s.rstrip('　')


def records():
    rec = collections.OrderedDict(); meta = {}; cap.clear()
    for name, line, f in story():                       # story:op01:EBE4+19
        k = name.rsplit('+', 1)[0]; rec.setdefault(k, []).append(txt(line, f)); meta[k] = ('스토리', 19)
    for name, line, f in selmes():                      # 줄 사이 0xFFFF
        parts, cur = [], []
        for x in line:
            if x == 0xFFFF: parts.append(cur); cur = []
            else: cur.append(x)
        parts.append(cur)
        rec[name] = [txt(p, f) for p in parts]; meta[name] = ('승리대사', 17)
    for name, line, f in pldlg():
        k = name.rsplit('+', 1)[0]; rec.setdefault(k, []).append(txt(line, f)); meta[k] = ('대전전', 19)
    skipped = []
    for name, line, f in edits():                       # edits:DE3C.0
        k, sub = name.rsplit('.', 1); off = int(k.split(':')[1], 16)
        t = txt(line, f)
        if off in EDIT_BOARD or off >= EDIT_SKIP_LO:
            skipped.append((k, sub, t)); continue
        rec.setdefault(k, []).append(t); meta[k] = ('만드는파이터', 0)
        cap[k] = cap.get(k, -1) + len(line) + 1          # 원래 칸 수(뒤 빈칸·줄바꿈 0xFF00 포함, 끝 0xFFFF 뺌)
    return rec, meta, skipped


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rec, meta, skipped = records()
    head = '번호\t구분\t위치\t줄칸\t줄수\t원문\t번역\t최대칸\n'
    rows = []
    for i, (k, lines) in enumerate(rec.items()):
        g, w = meta[k]
        if g == '만드는파이터': w = edit_width(int(k.split(':')[1], 16), lines)
        rows.append('%d\t%s\t%s\t%d\t%d\t%s\t\t%s\n' % (i + 1, g, k, w, len(lines), '|'.join(lines), cap.get(k, '')))
    for f in os.listdir(OUT):
        if f.startswith('pf_') and f.endswith('.tsv'): os.remove(os.path.join(OUT, f))
    files, cur = [], head
    for r in rows:
        if len((cur + r).encode('utf-8')) > LIMIT:
            files.append(cur); cur = head
        cur += r
    files.append(cur)
    for n, body in enumerate(files):
        open(os.path.join(OUT, 'pf_%02d.tsv' % (n + 1)), 'w', encoding='utf-8').write(body)
    with open(os.path.join(OUT, '뺀목록.tsv'), 'w', encoding='utf-8') as o:
        o.write('위치\t줄\t원문\n')
        for k, sub, t in skipped: o.write('%s\t%s\t%s\n' % (k, sub, t))
    c = collections.Counter(meta[k][0] for k in rec)
    print('기록 %d개 %s · 파일 %d개 · 뺀 줄 %d' % (len(rows), dict(c), len(files), len(skipped)))
    for n, body in enumerate(files):
        print('  pf_%02d.tsv %6d B  %d줄' % (n + 1, len(body.encode('utf-8')), body.count('\n') - 1))


if __name__ == '__main__':
    main()
