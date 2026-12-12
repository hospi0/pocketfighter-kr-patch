# -*- coding: utf-8 -*-
"""PAC 묶음: u32 개수 · u32 전체 크기 · (u32 종류, u32 크기)×개수 · 본문은 0x800 부터 (항목마다 0x800 정렬 여부 검사)."""
import struct, sys
def parse(d):
    n, total = struct.unpack_from('<2I', d, 0)
    ents = [struct.unpack_from('<2I', d, 8 + 8 * i) for i in range(n)]
    out = []; off = 0x800
    for t, s in ents:
        out.append((t, off, s)); off += (s + 0x7FF) & ~0x7FF
    return n, total, out, off
if __name__ == '__main__':
    for f in sys.argv[1:]:
        d = open(f, 'rb').read()
        n, total, out, end = parse(d)
        print(f.split('/')[-1], 'n', n, 'total', hex(total), 'file', hex(len(d)), 'end', hex(end), 'OK' if end == len(d) else '≠')
        for t, o, s in out: print('   종류 %4X  @%6X  %6X' % (t, o, s))
