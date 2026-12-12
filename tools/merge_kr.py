# -*- coding: utf-8 -*-
"""work/tsv/kr_*.tsv(번호 TAB 번역) → work/tsv/done/pf_NN.tsv 의 번역 열 채움 (12-11). 검사는 tools/check_tsv.py work/tsv/done"""
import csv, glob, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, 'work', 'tsv'); D = os.path.join(T, 'done'); os.makedirs(D, exist_ok=True)
kr = {}
for p in sorted(glob.glob(os.path.join(T, 'kr_*.tsv'))):
    for ln in open(p, encoding='utf-8').read().splitlines()[1:]:
        if ln.strip():
            n, t = ln.split('\t', 1); kr[n] = t          # 뒤 파일(예: kr_01z 고침)이 우선
used = 0
for p in sorted(glob.glob(os.path.join(T, 'pf_[0-9][0-9].tsv'))):
    rows = list(csv.reader(open(p, encoding='utf-8'), delimiter='\t'))
    for r in rows[1:]:
        if r[0] in kr: r[6] = kr[r[0]]; used += 1
    with open(os.path.join(D, os.path.basename(p)), 'w', encoding='utf-8', newline='') as o:
        for r in rows: o.write('\t'.join(r) + '\n')
print('번역 %d줄 반영 (kr 파일 %d줄)' % (used, len(kr)))
