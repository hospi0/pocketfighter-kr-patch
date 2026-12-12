# -*- coding: utf-8 -*-
"""만드는 파이터 이름 입력판 한글화 (12-12 하스피 «입력판도 한글화»)

입력판 = EDITS.MDL 0xD85C 부터 4쪽(92 B 간격, 쪽마다 15칸×6줄 바이트 = 글꼴 0x10B 칸 번호) · 쪽 포인터 0xD9CC.
  0쪽 히라가나 · 1쪽 가타카나 · 2쪽 영숫자 · 3쪽 암호(히라가나 + やめる).  0줄 = 메뉴(F0 すすむ·F1 もどる·F2 おわり).
  칸 값 1~0xEF = 글자(이름 버퍼에 바이트로), 0 = 빈칸(커서 건너뜀), F3 영숫자·F4 1쪽·F5 0쪽·F7 やめる.
  탁점: 0x80160418 이 «글자 번호 0x60·0x61» 일 때만 앞 글자 바꿈 → 한글 칸은 0x60·0x61 을 쓰지 않음.
  이름 = 6바이트(0x1C~) · 셋업 화면 등에서도 같은 글꼴 0x10B 칸 번호로 찍힘.

바꾸는 것: 0쪽·1쪽 = 한글 음절판(111음절, 가나다순, 0쪽 ㄱ~ㅅ 56 · 1쪽 ㅇ~ㅎ 55+上) · 쪽 이름표 DDAE·DDB6.
그대로: 2쪽 영숫자 · 3쪽 암호(암호 32개는 잡지 원문 가나 — 히라가나 칸 0x29~0x7B 유지).
특수 이름 32개(0x12398~, 6칸) = 이름판에서 치므로 한글로 (work/board/board_kr.tsv, 6칸 0 채움).
음절 칸 = 0x7C~0xEF 중 남기는 칸(★●上·。、 등) 뺀 자리 — 이름 버퍼가 바이트라 0xF0 미만이어야 함.
"""
import csv, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE0, PAGE_STRIDE, ROW = 0xD85C, 92, 15
SPECIAL = (0x12398, 0x12558)                # 특수 이름 목록(6칸 + FFFF)
KEEP_CELLS = {0xCC, 0xCD, 0xCE}             # ★ ● ♪(판독표엔 「上」 — 그림은 ♪) (영숫자 쪽·특수 이름)
EXCL, QUES, DASH, KAMI = 0x1B, 0x1C, 0x62, 0xCE

SYL = sorted(set(
    '가강게경고구기김나남노논니닌다더던덴도두라레로루류리린마모몬무문미민바박반방백뱅보봉부비빈'
    '사상서성소손송수스시신아안야양에연영오우원유윤은이임자장재전정조주준즈지진차철최치카캔코쿠키'
    '타토투티파퍼페펫포피하한현호홍황후훈희히'))
P0 = [c for c in SYL if c < '아']             # ㄱ~ㅅ (0쪽)
P1 = [c for c in SYL if c >= '아']            # ㅇ~ㅎ (1쪽)
LABEL0 = '%s～%s' % (P0[0], P0[-1])         # 0쪽으로 가는 이름표(DDAE, 원래 か　な)
LABEL1 = '%s～%s' % (P1[0], P1[-1])         # 1쪽으로 가는 이름표(DDB6, 원래 カ　ナ)


def rows():
    return list(csv.DictReader(open(os.path.join(ROOT, 'work', 'board', 'board_kr.tsv'), encoding='utf-8'), delimiter='\t'))


def special_names():
    """{문자열 주소: 번역} — 특수 이름만(암호는 원문 가나 그대로)."""
    out = {}
    for r in rows():
        a = int(r['위치'].split(':')[1], 16)
        if SPECIAL[0] <= a < SPECIAL[1]:
            assert len(r['번역']) <= 6, r
            out[a] = r['번역']
    return out


def grid_cells(page):
    """쪽의 글자 칸 차례(블록1 줄1~5, 블록2 줄1~5, 블록3 …) → [(줄, 칸)]"""
    order = [(r, c) for c0 in (0, 5) for r in range(1, 6) for c in range(c0, c0 + 5)]
    order += [(1, c) for c in range(10, 15)]
    if page == 0: order += [(2, 10)]
    return order


def write_pages(d, code):
    """d = EDITS.MDL bytearray · code = 글자→칸 번호. 0쪽·1쪽 글자 칸만 다시 씀(메뉴 줄·쪽 바꿈 칸 그대로)."""
    for page, syl in ((0, P0), (1, P1)):
        base = PAGE0 + PAGE_STRIDE * page
        pos = grid_cells(page); assert len(pos) == len(syl), (page, len(pos), len(syl))
        for (r, c), s in zip(pos, syl):
            v = code[s]; assert 0 < v < 0xF0 and v not in (0x60, 0x61), (s, v)
            d[base + ROW * r + c] = v
        d[base + ROW * 2 + 12: base + ROW * 2 + 15] = bytes((EXCL, QUES, DASH))
        d[base + ROW * 2 + 11] = 0
        if page == 1:
            d[base + ROW * 2 + 10] = KAMI
    # 바뀌면 안 되는 칸 검사: 메뉴 줄·쪽 바꿈 칸
    for page in range(4):
        base = PAGE0 + PAGE_STRIDE * page
        assert d[base] == 0xF0 and d[base + 5] == 0xF1 and d[base + 10] == 0xF2


if __name__ == '__main__':
    import sys; sys.stdout.reconfigure(encoding='utf-8')
    print(len(SYL), '0쪽', len(P0), ''.join(P0)); print('1쪽', len(P1), ''.join(P1)); print(LABEL0, LABEL1)
    sn = special_names(); need = {c for t in sn.values() for c in t if '가' <= c <= '힣'}
    print('특수 이름', len(sn), '판에 없는 음절', sorted(need - set(SYL)))
