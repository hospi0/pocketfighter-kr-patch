# -*- coding: utf-8 -*-
"""현재 판독(손 확정 work/glyphs/manual.tsv > OCR 1등 > 모양 1등)으로 글을 풀어 work/decoded_<출처>.txt.
  표 없는 칸은 〔해시앞4〕 로 표시."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from glyphs import story, selmes, edits, pldlg, h, blank
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, 'work', 'glyphs')
votes = json.load(open(os.path.join(G, 'ocr_votes.json'), encoding='utf-8'))
shape = json.load(open(os.path.join(G, 'shape.json'), encoding='utf-8'))
man = {}
mp = os.path.join(G, 'manual.tsv')
if os.path.exists(mp):
    for ln in open(mp, encoding='utf-8'):
        p = ln.rstrip('\n').split('\t')
        if len(p) >= 2 and not ln.startswith('#'): man[p[0]] = p[1]
def ch(k, mark=True):
    if k in man: return man[k]
    if k in votes: return max(votes[k], key=votes[k].get)
    return ('〔%s〕' % k[:4]) if mark else shape[k][0][0]
def text(line, f):
    return ''.join('　' if (x >= len(f) or blank(f[x])) else ch(h(f[x])) for x in line)
if __name__ == '__main__':
    for nm, fn in (('story', story), ('selmes', selmes), ('edits', edits), ('pldlg', pldlg)):
        with open(os.path.join(ROOT, 'work', 'decoded_%s.txt' % nm), 'w', encoding='utf-8') as o:
            for name, line, f in fn(): o.write('%s\t%s\n' % (name, text(line, f)))
    print('ok')
