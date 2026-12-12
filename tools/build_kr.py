# -*- coding: utf-8 -*-
"""포켓 파이터 한글 넣기 (12-11) — 번역(work/tsv/done/pf_NN.tsv) → work/build/<원래 파일명> (디스크 굽기는 tools/build_iso.py)
  파일 크기는 모두 원래 그대로(묶음 항목은 0x800 자리 안, MDL 은 제자리) → 디스크는 같은 섹터에 덮어쓰기.
  ① 스토리 ENDING.MDL: 기록 머리(글자 수 = 19×줄) 그대로, 줄은 19칸 빈칸 채움. 글꼴 = 캐릭터 i 의 오프닝+엔딩 합본
     → STAGE/OPENi.PAC 0x10D · ENDi.PAC 0x10E 둘 다 같은 판(엔딩이 어느 판을 쓰는지 몰라서).
  ② 승리 대사 SELMES.MDL: (글자 수, 글자들)×줄 + 0x16, 4 B 맞춤으로 다시 깔고 0x2D50~ 포인터 고침. 글꼴 = STAGE/SELECT.PAC 0x10D.
  ③ 대전 전 PLxx{A,B,FA,FB}.MDL: 기록(글자 수 + 글자) 제자리, 4변형 모두. 글꼴 = PLAYER/BMESxx.PAC 0x10C.
  ④ 만드는 파이터 EDITS.MDL: 문자열 821개(끝 0xFFFF, 줄바꿈 0xFF00)를 «순서·개수 그대로» 0xDC44~ 다시 깔기(번호로 찾음, 0xD840 표).
     그대로 두는 것 = 이름 입력판·암호/이름 목록(원래 코드). 고정 칸 무리(칭호 등)는 원래 칸 수로 채움.
     코드가 직접 가리키는 0xDDDE·0xDDFC·0xDF7E 는 앞 문자열을 빈칸으로 채워 같은 자리.
     ★문자열 참조 = 0xDBF0 기준 반 단위 오프셋(12-12 확인 — 12-11 의 «번호로 찾음»·0xDC44 기준은 틀림):
       표 STR_TABLES(0으로 끝나는 목록들 + 0x12558 822칸 시작 위치표) · 칭호 10바이트 기록 0x13D74×36 · 코드 즉값 CODE_IMM 22곳.
       구간 끝 = 0x12558(그 뒤는 시작 위치표). 빌드 뒤 참조마다 «같은 문자열» 되읽기 검산.
     글꼴 PLAYER/EDIT.PAC 0x10B(859): 그대로 두는 문자열이 쓰는 칸 + 가나·한자 아닌 칸(숫자·라틴·부호)은 원래 번호, 나머지 칸에 한글.
  python tools/build_kr.py"""
import csv, glob, os, struct, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from glyphs import rd, font, blank, h, PL_START
from decode import ch
from pac import parse
import kfont
import board_kr as bk

OUT = os.path.join(ROOT, 'work', 'build'); os.makedirs(OUT, exist_ok=True)
B = 0x8015D000
SP = (' ', '　')
REUSE = set('!?()…「」『』~←↑→・●★0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')   # 원래 판에 있으면 원래 그림
LEFT = set(',.')                                                            # 갈무리 부호는 칸 왼쪽(、。 자리처럼)
files = {}


def get(name):
    if name not in files: files[name] = bytearray(rd(name))
    return files[name]


import re
PUNCT_SP = re.compile(r'([.,!?…、。・~])[ 　]+')       # 문장부호 뒤 공백은 빌더가 지움(전프로젝트 규칙, check_tsv 와 같은 식)


def trans():
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'work', 'tsv', 'done', 'pf_[0-9][0-9].tsv'))):
        rows += list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t'))
    assert all(r['번역'].strip() for r in rows), '빈 번역'
    for r in rows: r['번역'] = '|'.join(PUNCT_SP.sub(r'\1', x) for x in r['번역'].split('|'))
    for r in rows:                                   # 12-12 실기 «능력파워 타입»: 이름표 «능력» 뒤에 타입 문자열이 바로 붙어 찍힘 → 이름표 끝 띄어쓰기
        if r['구분'] == '만드는파이터' and r['위치'].split(':')[1].split('.')[0].upper() in LABEL_SP and not r['번역'].endswith(' '):
            r['번역'] += ' '
    for r in rows:                                   # 자동 줄바꿈 상자: 원문 «|» 버리고 낱말 단위로 다시 나눔(앞 빈 줄은 유지 — 이름표 자리)
        if r['구분'] != '만드는파이터': continue
        box = auto_box(r)
        if not box: continue
        W, L = box; t = r['번역']; lead = ''
        a = int(r['위치'].split(':')[1].split('.')[0], 16)
        if LABEL_ITEMS[0] <= a < LABEL_ITEMS[1] and not t.startswith('|'):
            t = '|' + t                              # 12-12 실기: 이름표(어울리는 일은·비유하면·장래는) 뒤에 이어 붙던 항목 → 다음 줄부터(«장래는힘이»·«믿음|직한» 막음)
        while t.startswith('|'): lead += '|'; t = t[1:]
        src = PUNCT_SP.sub(r'\1', t.replace('|', ' '))
        lines = wrap_words(src, W)
        if box in SELF_WRAP:                         # 엔진이 W칸 뒤 스스로 꺾는 상자: W−1 칸으로 나눔(꽉 찬 줄+«|» = 빈 줄 막음)
            lines = wrap_words(src, W - 1)
        r['번역'] = lead + '|'.join(lines)
        assert len(lead) + len(lines) <= L, ('자동 줄바꿈 상자 줄 수 넘침', r['번호'], W, L, r['번역'])
    return rows


BALLOON_W, BALLOON_LINES = 11, 5                     # 12-12 실기 스샷으로 잼(«갑자기 모르는 아저씨» 11칸 뒤 꺾임, 5줄 보임)
AUTO_BOXES = [(0xE3BC, 0xE72E, 18, 3),               # 캐릭터 설명(12-12 실기: 엔진이 18칸 뒤 스스로 꺾음 — 원문 34·22자 줄 «|» 없음. 옛 21 은 «공|격력이» 끊김)
              (0x1115C, 0x11468, 12, 4),             # 성격 진단 결과 코멘트(받은 스샷: 12칸 뒤 꺾임·4줄)
              (0x1151A, 0x1188C, 12, 3),             # 비유하면·장래 항목(첫 줄 이름표 자리 + 2줄)
              (0x1188C, 0x11F58, 17, 2)]             # 아이템 카드 설명(GET CARD 스샷 2줄)


LABEL_SP = {'11468'}                                 # 能力(뒤에 타입 이름이 붙어 찍힘)
LABEL_ITEMS = (0x1153E, 0x1188C)                     # 적성 직업·비유·장래 항목(이름표 0x1151A~0x1153E 뒤에 이어 찍힘)
SELF_WRAP = {(18, 3), (12, 3), (12, 4)}               # 엔진이 W칸 뒤 스스로 꺾는 상자(캐릭터 설명·결과 코멘트·적성/비유/장래 — 12-12 실기 «믿음|직한»)


def auto_box(r):
    if r['줄칸'] == '10': return BALLOON_W, BALLOON_LINES
    a = int(r['위치'].split(':')[1].split('.')[0], 16)
    for s0, s1, W, L in AUTO_BOXES:
        if s0 <= a < s1: return W, L
    return None


PUNCT_BREAK = set('.,!?…、。~')


def wrap_words(t, W):
    """낱말 단위 줄 나눔: 공백(꺾는 자리면 지움)·문장부호 뒤에서 끊음. 한 낱말이 W 보다 길면 그 안에서 끊음."""
    toks = []; cur = ''
    for i, ch in enumerate(t):
        if ch == ' ':
            if cur: toks.append((cur, True)); cur = ''
            continue
        cur += ch
        asc = lambda c: c.isascii() and c.isalnum()
        if ch in PUNCT_BREAK and not (i and i + 1 < len(t) and asc(t[i - 1]) and asc(t[i + 1])):   # K.O. 같은 영문 사이 부호에선 안 끊음
            toks.append((cur, False)); cur = ''
    if cur: toks.append((cur, False))
    lines = []; line = ''; sp = False
    for tok, after_sp in toks:
        add = (' ' if (line and sp) else '') + tok
        if line and len(line) + len(add) > W:
            lines.append(line); line = tok
        else:
            line += add
        while len(line) > W: lines.append(line[:W]); line = line[W:]
        sp = after_sp
    if line: lines.append(line)
    return lines


def kcell(c, orig_font, body=kfont.BODY, shadow=kfont.SHADOW):
    """글자 → 128 B 칸. 원래 판에 같은 글자 그림이 있으면(부호·숫자·라틴) 그것."""
    if c in REUSE and orig_font is not None:
        for cell in orig_font:
            if not blank(cell) and ch(h(cell)) == c: return cell
    if c in LEFT:
        m = kfont.ink(c); xs = np.nonzero(m.any(0))[0]
        if len(xs): m = np.roll(m, 2 - xs[0], axis=1)
        return kfont.cell_from_mask(m, body, shadow)
    return kfont.cell(c, body, shadow)


def put_font(pacname, typ, cells):
    d = get(pacname); n, tot, ents, end = parse(d)
    for i, (t, o, s) in enumerate(ents):
        if t != typ: continue
        data = b''.join(cells)
        rnd = lambda x: (x + 0x7FF) & ~0x7FF
        ns = max(s, len(data))
        # ⛔게임은 항목 크기를 0x800 올림해 다음 항목 위치를 셈 — 올림 값이 원래와 달라지면 뒤 항목이 전부 어긋남
        #   (12-12 SELECT.PAC 0x10D 를 0x10C00→0x10380 으로 줄여 캐릭터 선택 그림이 날아감). 크기는 원래 이상, 올림 값 같게.
        assert rnd(ns) == rnd(s), ('판 자리 넘침(0x800 칸)', pacname, len(cells), hex(s), hex(len(data)))
        d[o:o + rnd(s)] = data + b'\0' * (rnd(s) - len(data))
        struct.pack_into('<I', d, 8 + 8 * i + 4, ns)
        return
    raise KeyError((pacname, typ))


def make_font(chars, orig_font):
    """0 = 빈칸, 1·2 = «다음» 아이콘 움직임 두 장(원본 그대로 — 12-12 실기 «연출연출»), 3.. = 글자. → (칸 목록, 글자→번호)"""
    cells = list(orig_font[:3]); code = {c: 0 for c in SP}
    for c in chars:
        if c in code: continue
        code[c] = len(cells); cells.append(kcell(c, orig_font))
    return cells, code


def enc(s, code):
    return [code[c] for c in s]


# ---------------------------------------------------------------- ① 스토리
def do_story(rows, log):
    d = get('MDL_ENDING.MDL')
    by = collections.defaultdict(list)
    for r in rows:
        if r['구분'] == '스토리': by[int(r['위치'].split(':')[1][2:])].append(r)
    for i in range(1, 13):
        rs = by[i]; chars = []
        for r in rs:
            for c in r['번역'].replace('|', ''):
                if c not in chars and c not in SP: chars.append(c)
        of = font('STAGE_OPEN%02X.PAC' % (i - 1), 0x10D)
        cells, code = make_font(chars, of)
        put_font('STAGE_OPEN%02X.PAC' % (i - 1), 0x10D, cells)
        put_font('STAGE_END%02X.PAC' % (i - 1), 0x10E, cells)
        for r in rs:
            p = int(r['위치'].split(':')[2], 16)
            head = struct.unpack_from('<H', d, p)[0]; k = head // 19
            lines = r['번역'].split('|'); assert len(lines) <= k, (r['번호'], lines)
            out = []
            for li in range(k):
                t = enc(lines[li], code) if li < len(lines) else []
                assert len(t) <= 19, (r['번호'], lines[li])
                out += t + [0] * (19 - len(t))
            struct.pack_into('<%dH' % len(out), d, p + 2, *out)
        log.append('스토리 %02d: 글꼴 %d칸 · 기록 %d' % (i, len(cells), len(rs)))


# ---------------------------------------------------------------- ② 승리 대사
def do_selmes(rows, log):
    d = get('MDL_SELMES.MDL'); orig = bytes(d)
    rs = {int(r['위치'].split(':')[2], 16): r for r in rows if r['구분'] == '승리대사'}
    chars = []
    for r in rs.values():
        for c in r['번역'].replace('|', ''):
            if c not in chars and c not in SP: chars.append(c)
    of = font('STAGE_SELECT.PAC', 0x10D)
    cells, code = make_font(chars, of)
    put_font('STAGE_SELECT.PAC', 0x10D, cells)
    raw = [(o, struct.unpack_from('<I', orig, o)[0]) for o in range(0x2D50, len(orig) - 3, 4)]
    starts = sorted(set(v - B for o, v in raw if B <= v < B + 0x2D50))
    assert set(rs) <= set(starts), '번역 위치가 포인터에 없음'
    pos = starts[0]; newoff = {}; body = bytearray()
    for s in starts:
        newoff[s] = pos + len(body)
        if s in rs:
            ws = []
            for ln in rs[s]['번역'].split('|'):
                t = enc(ln, code); assert len(t) <= 17, (rs[s]['번호'], ln); ws += [len(t)] + t
            ws.append(0x16)
        else:                                     # 번역 없는 기록은 원래 그대로
            e = starts[starts.index(s) + 1] if starts.index(s) + 1 < len(starts) else 0x2D50
            ws = list(struct.unpack_from('<%dH' % ((e - s) // 2), orig, s))
        b = struct.pack('<%dH' % len(ws), *ws)
        body += b + b'\0' * ((-len(b)) % 4)
    assert pos + len(body) <= 0x2D50, ('승리 대사 구간 넘침', hex(pos + len(body)))
    d[pos:0x2D50] = bytes(body) + b'\0' * (0x2D50 - pos - len(body))
    n = 0
    for o, v in raw:
        if B <= v < B + 0x2D50 and v - B in newoff:
            struct.pack_into('<I', d, o, B + newoff[v - B]); n += 1
    log.append('승리 대사: 글꼴 %d칸 · 기록 %d · 구간 %d/%d B · 포인터 %d' % (len(cells), len(rs), len(body), 0x2D50 - pos, n))


# ---------------------------------------------------------------- ③ 대전 전
def do_pldlg(rows, log):
    by = collections.defaultdict(list)
    for r in rows:
        if r['구분'] == '대전전': by[int(r['위치'].split(':')[0][2:], 16)].append(r)
    for i, st in PL_START.items():
        rs = by[i]; chars = []
        for r in rs:
            for c in r['번역'].replace('|', ''):
                if c not in chars and c not in SP: chars.append(c)
        of = font('PLAYER_BMES%02X.PAC' % i, 0x10C)
        cells, code = make_font(chars, of)
        put_font('PLAYER_BMES%02X.PAC' % i, 0x10C, cells)
        a = rd('MDL_PL%02XA.MDL' % i)
        end = max(int(r['위치'].split(':')[1], 16) for r in rs)
        end += 2 + 2 * struct.unpack_from('<H', a, end)[0]
        src = a[st:end]                                     # A 의 대화 덩어리(원래)
        blob = bytearray(src)
        for r in rs:
            p = int(r['위치'].split(':')[1], 16) - st
            k = struct.unpack_from('<H', src, p)[0] // 19
            lines = r['번역'].split('|'); assert len(lines) <= k, (r['번호'], lines)
            out = []
            for li in range(k):
                t = enc(lines[li], code) if li < len(lines) else []
                assert len(t) <= 19, (r['번호'], lines[li]); out += t + [0] * (19 - len(t))
            struct.pack_into('<%dH' % len(out), blob, p + 2, *out)
        nv = 0
        for v in ('A', 'B', 'FA', 'FB'):
            nm = 'MDL_PL%02X%s.MDL' % (i, v)
            try: d = get(nm)
            except Exception: continue
            j = bytes(d).find(src); assert j >= 0 and bytes(d).find(src, j + 1) < 0, ('변형에서 대화 못 찾음', nm)
            d[j:j + len(src)] = blob; nv += 1
        log.append('대전 전 %02X: 글꼴 %d칸 · 기록 %d · 변형 %d' % (i, len(cells), len(rs), nv))


# ---------------------------------------------------------------- ④ 만드는 파이터
T0, TEND = 0xDC44, 0x12558        # 0x12558~ = 문자열 시작 위치표(822칸, 0xDBF0 기준) — 덮으면 안 됨
SBASE = 0xDBF0                     # 문자열 0번(라틴 글자표) — 모든 오프셋의 기준, 움직이지 않음
ANCHOR = (0xDDDE, 0xDDFC, 0xDF7E)
# (시작, 칸 수, 간격 B) — 값 = (문자열 주소 - SBASE)/2, 0 은 «없음»(그대로)
STR_TABLES = [(0xC06C, 100, 2), (0xC16C, 24, 2), (0xC1AC, 39, 2), (0xC1FC, 39, 2), (0xC24C, 39, 2),
              (0xC324, 250, 2), (0xCA4C, 123, 2), (0xCB44, 30, 2), (0xD9DC, 14, 2),
              (0x12558, 822, 2), (0x13FA0, 33, 2), (0x141F8, 32, 2), (0x1423C, 32, 2), (0x14448, 33, 2),
              (0x13D74, 36, 10)]
# 코드 즉값(addiu rX, zero, 오프셋) — 글 함수 0x8015FA80·FB70·FCA0 인자 (파일 위치)
CODE_IMM = [0x254, 0x268, 0x284, 0x29C, 0x390, 0x4CC, 0x4E0, 0x4FC, 0x650, 0x660, 0x1094, 0x1524,
            0x1EFC, 0x1F3C, 0x1F9C, 0x2008, 0x2098, 0x20A8, 0x20B0, 0x20B4, 0x20F4, 0x24DC]
FIXED = [(0xE1B6, 0xE3BC), bk.SPECIAL]          # 고정 칸 = 칭호 무리뿐(원문 뒤 빈칸 채움 22/37 — 다른 무리는 채움 0, 길이 우연)


def is_kana_kanji(c):
    return ('぀' <= c <= 'ヿ') or ('一' <= c <= '鿿') or c == '々'


EDIT_REFS = None
EDIT_LATIN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ!?ー・0123456789'   # 0x10B 칸 1~40
EDIT_BODY, EDIT_SHADOW = 1, 15      # 만드는 파이터 글꼴: 몸통 1(흰)·오른쪽 아래 그림자 15(원본 화소, 12-12 실기 «색 반전» 고침)


def do_edits(rows, log):
    d = get('MDL_EDITS.MDL'); orig = bytes(d)
    hw = struct.unpack_from('<%dH' % (len(orig) // 2), orig, 0)
    strs = []; k = T0 // 2; st = k
    while 2 * k < TEND:
        if hw[k] == 0xFFFF: strs.append((2 * st, list(hw[st:k]))); st = k + 1
        k += 1
    assert len(strs) == 821, len(strs)
    tr = {int(r['위치'].split(':')[1], 16): r['번역'] for r in rows if r['구분'] == '만드는파이터'}
    # 이름 입력판 한글화(tools/board_kr.py): 특수 이름 31개·가타카나 글자표 2줄·쪽 이름표
    tr.update(bk.special_names())
    tr[0xDCF2] = ''.join(bk.P0); tr[0xDD6C] = ''.join(bk.P1[:26]) + '★●上'      # 원래 길이 안(앵커 0xDDDE 앞)
    tr[0xDDAE] = bk.LABEL0; tr[0xDDB6] = bk.LABEL1
    assert set(tr) <= set(s for s, _ in strs)
    of = font('PLAYER_EDIT.PAC', 0x10B)
    keep = {0} | bk.KEEP_CELLS
    for s, w in strs:
        if s not in tr: keep |= {v for v in w if v != 0xFF00}
    for idx, cell in enumerate(of):
        if not blank(cell) and not is_kana_kanji(ch(h(cell))): keep.add(idx)
    have = {c: i + 1 for i, c in enumerate(EDIT_LATIN)}     # 1~40 = 그림 기준(판독표는 I→ー·S→5·O→0 로 틀림, 12-12)
    keep |= set(range(1, 41))
    for idx in sorted(keep):
        if not blank(of[idx]) and idx > 40: have.setdefault(ch(h(of[idx])), idx)
    cells = list(of); code = {c: 0 for c in SP}; code.update(have)
    bcells = [i for i in range(0x7C, 0xF0) if i not in keep]          # 이름판 음절 = 바이트 칸(0xF0 미만)
    assert len(bcells) >= len(bk.SYL), ('이름판 칸 모자람', len(bcells), len(bk.SYL))
    for c, idx in zip(bk.SYL, bcells):
        assert c not in code; cells[idx] = kcell(c, None, EDIT_BODY, EDIT_SHADOW); code[c] = idx
    used_b = set(bcells[:len(bk.SYL)])
    free = [i for i in range(len(of)) if i not in keep and i not in used_b]
    need = []
    for t in tr.values():
        for c in t.replace('|', ''):
            if c not in code and c not in need: need.append(c)
    assert len(need) <= len(free), ('만드는 파이터 판 모자람', len(need), len(free))
    for c, idx in zip(need, free):
        cells[idx] = kcell(c, None, EDIT_BODY, EDIT_SHADOW); code[c] = idx
    put_font('PLAYER_EDIT.PAC', 0x10B, cells)
    fixed_cap = {}
    for a, b in FIXED:
        for s, w in strs:
            if a <= s < b: fixed_cap[s] = len(w)
    out = []; newoff = {}; expect = {}
    for s, w in strs:
        if s in ANCHOR:                                     # 코드가 직접 가리키는 자리 — 앞을 빈칸으로 채움
            cur = T0 + 2 * len(out); assert cur <= s, ('고정 자리 넘음', hex(s), hex(cur))
            if cur < s:
                assert out and out[-1] == 0xFFFF
                out[-1:] = [0] * ((s - cur) // 2) + [0xFFFF]
        newoff[s] = T0 + 2 * len(out)
        if s in tr:
            ws = []
            for li, ln in enumerate(tr[s].split('|')):
                if li: ws.append(0xFF00)
                ws += enc(ln, code)
            if bk.SPECIAL[0] <= s < bk.SPECIAL[1]:
                ws = [0x62 if v == 29 else v for v in ws]      # 특수 이름의 ー = 이름판 ー 키(0x62)와 같은 칸
            if s in fixed_cap:
                assert len(ws) <= fixed_cap[s], ('고정 칸 넘침', hex(s), tr[s]); ws += [0] * (fixed_cap[s] - len(ws))
        else:
            ws = list(w)
        expect[s] = list(ws)
        out += ws + [0xFFFF]
    assert T0 + 2 * len(out) <= TEND, ('만드는 파이터 구간 넘침', hex(T0 + 2 * len(out)))
    blob = struct.pack('<%dH' % len(out), *out)
    d[T0:TEND] = blob + b'\0' * (TEND - T0 - len(blob))
    bk.write_pages(d, code)
    newoff[SBASE] = SBASE
    refs = []                                                # (파일 위치, 옛 문자열 주소, 종류)
    for t0, cnt, stp in STR_TABLES:
        for j in range(cnt):
            p = t0 + stp * j; v = struct.unpack_from('<H', orig, p)[0]
            if v == 0: continue
            refs.append((p, SBASE + 2 * v, 'h'))
    for p in CODE_IMM:
        ins = struct.unpack_from('<I', orig, p)[0]
        assert ins >> 26 in (0x09, 0x0D) and (ins >> 21) & 31 == 0, ('즉값 아님', hex(p))
        refs.append((p, SBASE + 2 * (ins & 0xFFFF), 'i'))
    for p, a, kind in refs:
        assert a in newoff, ('문자열 시작 아님', hex(p), hex(a))
        nv = (newoff[a] - SBASE) // 2; assert 0 < nv < 0x8000
        if kind == 'h': struct.pack_into('<H', d, p, nv)
        else: struct.pack_into('<H', d, p, nv)              # 명령 아래 16비트 = 즉값
    for a in ANCHOR: assert newoff[a] == a
    # 되읽기 검산: 고친 참조가 가리키는 자리의 글 = 그 옛 문자열의 새 글
    bd = bytes(d)
    for p, a, kind in refs:
        nv = struct.unpack_from('<H', bd, p)[0]; q = SBASE + 2 * nv; got = []
        while struct.unpack_from('<H', bd, q)[0] != 0xFFFF: got.append(struct.unpack_from('<H', bd, q)[0]); q += 2
        if a == SBASE: continue
        ex = expect[a]
        assert got[:len(ex)] == ex and not any(got[len(ex):]), ('참조 되읽기 다름', hex(p), hex(a))
    nt = len(refs)
    global EDIT_REFS; EDIT_REFS = (refs, newoff)
    log.append('만드는 파이터: 한글 %d칸(빈 칸 %d) + 이름판 %d음절 · 문자열 %d · 구간 %d/%d칸 · 문자열 참조 %d곳 고침' % (len(need), len(free), len(bk.SYL), len(strs), len(out), (TEND - T0) // 2, nt))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rows = trans(); log = []
    do_story(rows, log); do_selmes(rows, log); do_pldlg(rows, log); do_edits(rows, log)
    # 그림 글자(EDIT.PAC 0x10F 아이템 이름판·메뉴 큰 글씨) — tools/gfx10f.py
    import gfx10f
    _o, C, *_r, ok, _ri = gfx10f.build(); assert ok, '229 공유 칸 다름'
    g = gfx10f.pack_cells(C); assert len(g) == gfx10f.SZ10F
    pd = get('PLAYER_EDIT.PAC'); ent = [e for e in parse(bytes(pd))[2] if e[0] == 0x10F][0]
    assert ent[1] == gfx10f.OFF10F and ent[2] == gfx10f.SZ10F
    nchg = sum(a != b for a, b in zip(pd[gfx10f.OFF10F:gfx10f.OFF10F + gfx10f.SZ10F], g))
    pd[gfx10f.OFF10F:gfx10f.OFF10F + gfx10f.SZ10F] = g
    log.append('그림 글자 0x10F: %d B 바뀜' % nchg)
    # 메뉴 «○○ 배틀» 네 줄의 «배틀» 세로줄 맞춤(12-12 하스피 «줄좀 맞춰줘») — EDIT.PAC 0x2C 타일맵 기록 x(왼쪽 = -x)
    for rec_i, want_x in ((565, 80), (566, 80), (567, 48), (568, 64)):   # 배틀 = +16 한 세로줄 · 묶음 가운데 맞춤
        o = 0x3C800 + 12 * rec_i + 4
        old_x = struct.unpack_from('<h', pd, o)[0]; assert old_x in (72, 56, 64, want_x), (rec_i, old_x)
        struct.pack_into('<h', pd, o, want_x)
    # 대전 모드 스테이지 이름 그림(STAGE/VSSEL.PAC) — tools/stage_names.py
    import stage_names
    vs = get('STAGE_VSSEL.PAC'); newvs, _pv, nb, n8 = stage_names.build(bytes(vs)); assert len(newvs) == len(vs)
    vs[:] = newvs
    log.append('스테이지 이름 9개: 칸 %d B · 목록 %d B' % (nb, n8))
    # 타이틀 그림 글자(STAGE/OP.PAC: 두루마리·모드 로고·체험판 로고) — tools/title_gfx.py
    import title_gfx
    op = get('STAGE_OP.PAC'); origop = bytes(op); newop, news, ncell = title_gfx.build(origop); assert len(newop) == len(op)
    assert title_gfx.verify(origop, newop, news) == 0, '타이틀 그림 검사 실패'
    op[:] = newop
    log.append('타이틀 그림 %d개: 새 칸 %d · 다른 그림 그대로' % (len(news), ncell))
    # 백업 메뉴 가나 메시지 19개(MDL/BACKUP.MDL + STAGE/ASCII.PAC 0x100 가나 칸) — tools/backup_kr.py (12-12 실기 제보)
    import backup_kr
    ap, bm = get('STAGE_ASCII.PAC'), get('MDL_BACKUP.MDL')
    nap, nbm, nsyl, nblob = backup_kr.build(bytes(ap), bytes(bm)); ap[:] = nap; bm[:] = nbm
    log.append('백업 메뉴 메시지 19개: 음절 %d/%d · 자료 %d B' % (nsyl, len(backup_kr.SLOTS), nblob))
    for nm, b in files.items():
        o = rd(nm); assert len(b) == len(o), ('크기 바뀜', nm)
        open(os.path.join(OUT, nm), 'wb').write(bytes(b))
    print('\n'.join(log)); print('→ work/build/ 파일 %d개 (크기 모두 원래와 같음)' % len(files))


if __name__ == '__main__':
    main()
