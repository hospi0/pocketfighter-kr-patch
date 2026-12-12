# 포켓 파이터 (PS1 일본판) 한글 패치

- 대상: Pocket Fighter (Japan) — 트랙 1 에 xdelta 패치
- 배포: Releases 의 `pocketfighter_KR_v0.9.zip` (readme.txt 에 원본md5·패치md5·특수 이름·잡지 암호)

## 바뀌는 것
- 아케이드 스토리·승리 대사·대전 전 대사
- 만드는 파이터: 성격 진단·타바사 대사·카드 이름/설명·메뉴·칭호·이름 입력판(한글 음절판)
- 그림 글자: 아이템 이름판·메뉴 큰 글씨·타이틀 로고·스테이지 이름
- 백업 메뉴(메모리 카드) 안내 문구

## 빌드
1. `python tools/build_kr.py` — work/tsv/done 번역 → work/build
2. `python tools/build_iso.py` — 원본 트랙 1 에 같은 섹터로 덮어쓰기 → work/disc
3. `python tools/make_dist.py` — 배포 묶음

조사 기록: `docs/00_초기조사.md`
