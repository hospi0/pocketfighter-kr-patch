# -*- coding: utf-8 -*-
"""디스크 굽기 (12-11) — work/build/<파일> 을 트랙1 같은 섹터에 덮어쓰기(크기 같을 때만) + EDC/ECC + 되읽기 검증.
  원본(읽기만) = D: «한글패치/PS1/ps/Pocket Fighter (Japan)» (md5 65b0dbf4…) → 결과 work/disc/ 트랙1(+트랙2·cue 복사).
  python tools/build_iso.py            → work/disc/ 만
  python tools/build_iso.py --install  → 결과 트랙1 을 F: 원래 폴더 트랙1 에 덮어씀(허락 받은 뒤에만)"""
import os, shutil, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.append(r'C:\claude\project\tobal2-kr-patch\tools')   # cdecc 만(그쪽 iso.py 가 이쪽 Iso 를 가리지 않게)
from iso import Iso
SRC = r'D:\hospi\My Documents\한글패치\PS1\ps\Pocket Fighter (Japan)'
DST = r'F:\hospi\roms\ps roms\Pocket Fighter (Japan)'
T1 = 'Pocket Fighter (Japan) (Track 1).bin'
SEC, USER, HDR = 2352, 2048, 24
ORIG_MD5 = '65b0dbf40b04fd74c526b46fef058768'


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest()


def write_file(track, lba, data):
    import cdecc
    n = 0
    with open(track, 'r+b') as f:
        for k in range(0, len(data), USER):
            sec = lba + k // USER
            f.seek(sec * SEC); raw = bytearray(f.read(SEC))
            chunk = data[k:k + USER].ljust(USER, b'\x00')
            if raw[HDR:HDR + USER] == chunk: continue
            raw[HDR:HDR + USER] = chunk
            cdecc.fix_any(raw, sec)
            f.seek(sec * SEC); f.write(bytes(raw)); n += 1
    return n


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    out = os.path.join(ROOT, 'work', 'disc'); os.makedirs(out, exist_ok=True)
    src = os.path.join(SRC, T1); assert md5(src) == ORIG_MD5, '원본 md5 다름'
    tgt = os.path.join(out, T1)
    shutil.copyfile(src, tgt)
    for f in os.listdir(SRC):
        if f != T1: shutil.copyfile(os.path.join(SRC, f), os.path.join(out, f))
    iso = Iso(tgt); by = {full.lstrip('/').replace('/', '_'): (lba, size) for full, lba, size in iso.files}
    bd = os.path.join(ROOT, 'work', 'build'); total = 0; names = sorted(os.listdir(bd))
    for nm in names:
        data = open(os.path.join(bd, nm), 'rb').read()
        lba, size = by[nm]; assert len(data) == size, ('크기 다름', nm, len(data), size)
        total += write_file(tgt, lba, data)
    iso2 = Iso(tgt); bad = [nm for nm in names if iso2.read_file('/' + nm.replace('_', '/', 1)) != open(os.path.join(bd, nm), 'rb').read()]
    assert not bad, ('되읽기 불일치', bad)
    print('파일 %d개 · 바뀐 섹터 %d · 되읽기 전부 일치' % (len(names), total))
    m = md5(tgt); print('결과 트랙1 md5', m, '→', tgt)
    if '--install' in sys.argv:
        dst = os.path.join(DST, T1); assert os.path.exists(dst), dst
        shutil.copyfile(tgt, dst); print('설치', dst, 'md5', md5(dst))


if __name__ == '__main__':
    main()
