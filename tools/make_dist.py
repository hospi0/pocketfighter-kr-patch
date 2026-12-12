# -*- coding: utf-8 -*-
r"""배포 묶음 (12-12) — dist/<NAME>/ : 트랙1 xdelta + xdelta.exe + readme.txt(CP949) + 한글패치_적용.bat(CP949) + zip
  (souledge-kr-patch tools/make_dist.py 를 옮김)
  검증: 원본 트랙1 → xdelta 적용 → md5 = 빌드(work/disc 트랙1 = F: 설치본). readme «패치md5» = 결과 bin md5.
  python tools/make_dist.py"""
import csv, hashlib, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

VER = 'v0.9'
XDELTA = r'C:\claude\utils\xdelta.exe'
T1 = 'Pocket Fighter (Japan) (Track 1).bin'
SRC = os.path.join(r'D:\hospi\My Documents\한글패치\PS1\ps\Pocket Fighter (Japan)', T1)   # 원본(읽기만)
OUT = os.path.join(ROOT, 'work', 'disc', T1)                                                # build_iso.py 결과(= F: 설치본)
NAME = 'pocketfighter_KR_' + VER
TITLE = '포켓 파이터 (PS1 일본판) 한글 패치 ' + VER

README = """2개의 트랙으로 이루어진 {bin} 의 트랙 1번에 패치하시면 됩니다.

원본md5 : {o}
패치md5 : {d}

입니다


{title}
{line}

[ 적용 방법 ]

  1) 원본 {bin} 을 이 폴더에 복사
  2) 한글패치_적용.bat 실행 → 이름 끝에 [KR] 이 붙은 파일이 만들어집니다
  3) 만든 파일 이름을 원본 이름으로 바꿔 넣고, 트랙 2 와 cue 는 원본 그대로 쓰세요

  직접 적용:
    xdelta.exe -d -s "원본 파일" "{name}.xdelta" "결과 파일"
  (Delta Patcher 같은 xdelta3 GUI 도구로 적용해도 됩니다. 원본이 다르면 xdelta 가 적용을 거부합니다.)


[ 바뀌는 것 ]

  - 아케이드 스토리(오프닝·엔딩), 승리 대사, 대전 전 대사
  - 만드는 파이터: 성격 진단, 타바사 대사, 카드 이름·설명, 메뉴, 칭호
  - 아이템 이름판·메뉴 큰 글씨(그림 글자)
  - 타이틀 로고 두루마리("포켓 파이터")·모드 로고("만드는 파이터")·체험판 로고
  - 대전 모드 스테이지 고르기 화면의 스테이지 이름
  - 백업 메뉴(메모리 카드) 안내 문구(영문 제목 BACKUP MENU 등은 원작 그대로)
  - 이름 입력판: 한글 음절판
      첫 쪽 = ㄱ~ㅅ 56음절 · 둘째 쪽 = ㅇ~ㅎ 55음절(오른쪽 아래 "가～신"·"아～히" 로 쪽을 바꿈) · 영문 쪽은 그대로
      글자 칸이 정해져 있어 판에 없는 음절은 칠 수 없습니다.


[ 특수 이름 ]

  원작에 정해 둔 특수 이름 32개를 이름판에서 칠 수 있게 한글로 바꿨습니다.
  (원작 이름 → 이 패치에서 칠 이름)

{names}


[ 잡지 암호 ]

  암호 입력 화면은 원작 그대로 가나로 칩니다(암호는 잡지에 실린 일본어 문구).
  가나 → 읽는 법 / 뜻

{pw}


[ 알려진 점 ]

  - 시험 단계 패치입니다. 전체 플레이 검증을 마치지 않았습니다. 잘못된 곳을 알려 주시면 고치겠습니다.
  - 음성은 원본 일본어 그대로입니다.
"""
BAT = r"""@echo off
chcp 949 >nul
set "XD=%~dp0xdelta.exe"
set OK=0
if exist "%~dp0{bin}" (
  "%XD%" -d -f -s "%~dp0{bin}" "%~dp0{patch}" "%~dp0{kbin}"
  if errorlevel 1 (
    echo   [오류] 패치 실패 - 원본이 다를 수 있습니다 - readme 의 원본md5 확인.
  ) else (
    echo   완료: "{kbin}"
    set OK=1
  )
)
if "%OK%"=="0" echo   [오류] 원본 bin 파일을 이 폴더에 넣어 주세요 - readme 참고.
pause
"""

# 잡지 암호 읽는 법(가나 소리) — 뜻은 work/board/board_kr.tsv 번역 열
READING = {
    0x11F58: '다레데모 돈돈 카캇테키나사이', 0x11F7A: '푸레마가 카푸사포모 욘데네 사사다', 0x11F9C: '민나데 아소보우 포켓토화이타',
    0x11FBE: '우랴 아랴 하이파아 요메요메요메', 0x11FE0: '화미피이 요메바 키미모 모테모테!', 0x12002: '하마무라 츠우신',
    0x12024: '코우랴쿠노 테이오우', 0x12046: '아소비 다이오우토 쇼우부 시요우제', 0x12068: '센보 만보 콘보',
    0x1208A: '오레가 사이쿄우다 카캇테코이!', 0x120AC: '덴게키오우', 0x120CE: '게-무 히효우 스이센 포케화이',
    0x120F0: '부이쟌푸오 코레카라모 요로시쿠', 0x12112: '봉봉오 요로시쿠네', 0x12134: '토우쿄우 잇슈우칸',
    0x12156: '요무나라 캰 두!피아 오', 0x12178: '부-은 마부네타 아카몬', 0x1219A: '스파! 쥿슈우넨',
    0x121BC: '오리콘 위-쿠 자 이치반', 0x121DE: '아', 0x12200: '디-와 구우스우게츠 하츠바이',
    0x12222: '카레시 보슈우츄우', 0x12244: '타케챤즈 반부우', 0x12266: '타케챤즈 펫챠',
    0x12288: '포케화이타이 카나', 0x122AA: '포케화이타이 사라', 0x122CC: '포케화이타이 유카',
    0x122EE: '다레카 스시 오곳테', 0x12310: '큐우료우 아게테', 0x12332: '나마츄우 잇쵸우',
    0x12354: '라부라부 모-도', 0x12376: '카푸콘 후렌도리- 쿠라부'}


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest().upper()


def lists():
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'work', 'board', 'board_kr.tsv'), encoding='utf-8'), delimiter='\t'))
    names, pw = [], []
    for r in rows:
        a = int(r['위치'].split(':')[1], 16)
        if a >= 0x12398:
            src = r['원문'].replace('上', '♪')          # 그 칸 그림은 ♪
            kr = r['번역'].replace('上', '♪')
            names.append('    %-14s → %s' % (src, kr))
        elif a != 0x121DE:
            pw.append('    %s\n        %s / %s' % (r['원문'], READING[a], r['번역']))
    assert len(names) == 32 and len(pw) == 31, (len(names), len(pw))
    return '\n'.join(names), '\n'.join(pw)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = os.path.join(ROOT, 'dist', NAME)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    patch = NAME + '.xdelta'; pp = os.path.join(d, patch)
    subprocess.run([XDELTA, '-e', '-A', '-9', '-B', '1073741824', '-f', '-s', SRC, OUT, pp], check=True)
    chk = os.path.join(d, '_check.bin')
    subprocess.run([XDELTA, '-d', '-f', '-s', SRC, pp, chk], check=True)
    o, want, got = md5(SRC), md5(OUT), md5(chk)
    os.remove(chk)
    assert got == want, ('패치 적용 결과가 빌드와 다름', got, want)
    print('원본md5 %s → 패치md5 %s · %s %d B' % (o, want, patch, os.path.getsize(pp)), flush=True)
    shutil.copy2(XDELTA, os.path.join(d, 'xdelta.exe'))
    names, pw = lists()
    readme = README.format(title=TITLE, line='=' * 60, name=NAME, bin=T1, o=o, d=want, names=names, pw=pw)
    readme = readme.replace('ー', '-').replace('・', '·')          # CP949 에 없는 글자
    assert ('패치md5 : ' + want) in readme and md5(pp) not in readme
    open(os.path.join(d, 'readme.txt'), 'wb').write(readme.replace('\n', '\r\n').encode('cp949'))
    open(os.path.join(d, '한글패치_적용.bat'), 'wb').write(BAT.format(bin=T1, patch=patch, kbin=T1[:-4] + ' [KR].bin').replace('\n', '\r\n').encode('cp949'))
    z = os.path.join(ROOT, 'dist', NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(d)):
            zf.write(os.path.join(d, f), NAME + '/' + f)
    print('✅', d)
    for f in sorted(os.listdir(d)):
        print('  %-40s %12d' % (f, os.path.getsize(os.path.join(d, f))))
    print('  zip %s %d B · md5 %s' % (os.path.basename(z), os.path.getsize(z), md5(z)))


if __name__ == '__main__':
    main()
