# -*- coding: utf-8 -*-
"""번역 TSV 검사 (12-11) — 번역 받으면 먼저 돌린다.
  python tools/check_tsv.py [폴더=work/tsv]
  ① 줄 폭: 화면 줄(|)마다 칸 수(전각·한글 1칸, 반각 1칸으로 셈) ≤ 줄칸. 줄칸 0 = 원문 그 줄 길이 이내.
     자동 줄바꿈 상자(만드는 파이터 10·12·17·21)는 줄 수 제한 없음, 고정 줄 상자(스토리·대전 전 19, 승리 대사 17)는 원문 줄 수 이내.
  ② 글꼴 판 용량: 판마다 번역에 쓰인 서로 다른 글자 수 ≤ 한계.
       승리 대사 = 공용 판 하나(544 = VRAM 판 자리 34열×16) · 스토리 = 캐릭터별(544, 공용 판 안 쓰는 조건)
       대전 전 = 캐릭터별(한계 미확정 → 표시만) · 만드는 파이터 = 고정 판 859
  ③ 토큰: 원문의 | 개수(고정 줄 상자) · 빈 번역 · 남은 일본어(가나)"""
import csv, glob, os, re, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAP = {'승리대사': 544, '스토리': 544, '만드는파이터': 859}
EDIT_USED, EDIT_CAP = 9354, 9354        # EDITS.MDL 문자열 821개 원래 칸(0xDC44~0x12556) · 한도 = 0x12558(시작 위치표) 앞까지 — 12-12 바로잡음
FIXED_LINES = {'스토리', '대전전', '승리대사'}
KANA = re.compile(r'[ぁ-ゖァ-ヺ]')
PUNCT_SP = re.compile(r'([.,!?…、。・~])[ 　]+')      # 빌더가 문장부호 뒤 공백을 지움(전프로젝트 규칙) — 폭도 지운 뒤로 셈


def squeeze(s): return PUNCT_SP.sub(r'\1', s)


def font_key(r):
    g, k = r['구분'], r['위치']
    if g == '스토리': return '스토리 ' + k.split(':')[1][2:]          # story:op01 / en01 → 캐릭터 01
    if g == '대전전': return '대전전 ' + k.split(':')[0][2:]
    return g


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'work', 'tsv')
    rows = []
    for p in sorted(glob.glob(os.path.join(d, 'pf_[0-9][0-9].tsv'))):
        rows += list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t'))
    bad = collections.defaultdict(list); chars = collections.defaultdict(set); empty = 0; edit_delta = [0]
    for r in rows:
        kr = (r.get('번역') or '').strip('\n')
        if not kr.strip(): empty += 1; continue
        src = r['원문'].split('|'); dst = [squeeze(x) for x in kr.split('|')]; w = int(r['줄칸'])
        if r['구분'] in FIXED_LINES and len(dst) > len(src):
            bad['줄 수 넘침'].append((r['번호'], len(dst), len(src), kr))
        for i, ln in enumerate(dst):
            if r['구분'] == '만드는파이터' and not w: continue    # 짧은 이름·선택지 = 아래 «최대칸» 검사로
            lim = w if w else (len(src[i]) if i < len(src) else len(src[-1]))
            if len(ln) > lim:
                if r['구분'] == '만드는파이터' and w:      # 자동 줄바꿈 상자 — 넘침 아님, 꺾이는 자리만 참고
                    bad['(참고) 자동 줄바꿈 됨'].append((r['번호'], i + 1, len(ln), lim, ln))
                else: bad['줄 폭 넘침'].append((r['번호'], i + 1, len(ln), lim, ln))
        if r['구분'] == '만드는파이터':                   # 12-11: 문자열은 «번호(끝 표시 세기)»로 찾음 → 길이 자유, 구간 전체 합만 한도
            edit_delta[0] += len('|'.join(dst)) - int(r.get('최대칸') or len(r['원문']))
        if KANA.search(kr): bad['남은 가나'].append((r['번호'], kr))
        for c in kr.replace('|', ''):
            if c not in ' 　': chars[font_key(r)].add(c)
    print('기록 %d · 번역 빈 칸 %d' % (len(rows), empty))
    for k, v in bad.items():
        print('■ %s %d' % (k, len(v)))
        for x in v[:60]: print('   ', x)
    kp = os.path.join(d if os.path.exists(os.path.join(d, '뺀목록.tsv')) else os.path.join(ROOT, 'work', 'tsv'), '뺀목록.tsv')
    for r in csv.DictReader(open(kp, encoding='utf-8'), delimiter='\t'):     # 그대로 두는 입력판·암호 가나도 같은 판(859)을 씀
        if int(r['위치'].split(':')[1], 16) < 0x12C86: chars['만드는파이터'] |= set(r['원문']) - set(' 　')
    used = EDIT_USED + edit_delta[0]
    print('■ 만드는 파이터 글 구간 %d / %d 칸 %s' % (used, EDIT_CAP, '✅' if used <= EDIT_CAP else '⛔ 넘침 %d' % (used - EDIT_CAP)))
    print('■ 글꼴 판별 서로 다른 글자 수')
    for k in sorted(chars):
        g = k.split()[0]; cap = CAP.get(g)
        n = len(chars[k]); flag = '' if cap is None else ('✅' if n <= cap else '⛔ 넘침 %d' % (n - cap))
        print('   %-12s %4d / %s %s' % (k, n, cap if cap else '미확정', flag))


if __name__ == '__main__':
    main()
