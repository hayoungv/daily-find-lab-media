# DAILY FIND LAB Media

Public media hosting for `@daily_find.lab` (Instagram / Threads).

## 공개 주소

- 링크 모음(링크 허브): https://hayoungv.github.io/daily-find-lab-media/
- 카드뉴스 이미지: `posts/CNT-XXXX/*.png` (raw: `https://raw.githubusercontent.com/hayoungv/daily-find-lab-media/main/posts/...`)

## 구성

| 경로 | 역할 |
| --- | --- |
| `index.html` | 인스타그램 프로필용 링크 모음 페이지 (웜 아이보리·포레스트 그린 브랜드 톤, 모바일 인앱 브라우저 최적화). `links.json`을 읽어 카드·카테고리 칩을 그리고, 상품명·카테고리·키워드·콘텐츠 번호(`CNT-0001`) 실시간 검색을 지원 |
| `links.json` | 링크 목록 데이터. **최신 항목이 맨 위(`items[0]`)** — 여기만 고치고 push하면 페이지에 자동 반영 |
| `scripts/add_link.py` | 새 간편링크를 `links.json` 맨 위에 추가(같은 ID면 교체)하고 `--push` 시 커밋·푸시까지 실행하는 스크립트 |
| `assets/logo.jpg` | 브랜드 로고 (돋보기 + 버터 나뭇잎) |
| `assets/fonts/` | 나눔스퀘어라운드 R/B/EB 웹폰트 (SIL OFL 1.1, `NOTICE.txt`) |
| `posts/CNT-XXXX/` | 카드뉴스 이미지 (링크 카드 썸네일로 사용) |
| `.nojekyll` | GitHub Pages Jekyll 처리 생략 |

## 새 링크 추가 (매주 월·수·금·일 반자동 발행 루틴)

```bash
cd /workspace/daily-find-lab-media

python3 scripts/add_link.py \
  --id CNT-0002 \
  --title "상품명" \
  --subtitle "한 줄 설명 문구" \
  --category "주방 소도구" \
  --keywords "거름망, 싱크대, 배수구, CNT-0002" \
  --url "https://link.coupang.com/a/..." \
  --thumbnail posts/CNT-0002/01_cover.png \
  --date 2026-12-23 \
  --push
```

- `--push`를 빼면 `links.json`만 갱신한다(직접 `git add links.json && git commit && git push origin main`).
- 같은 `--id`로 다시 실행하면 기존 항목을 새 내용으로 바꿔 맨 위로 올린다.
- 썸네일은 저장소 안의 상대경로(`posts/CNT-XXXX/01_cover.png`)를 적는다. 해당 이미지가 아직 없으면 먼저 `posts/CNT-XXXX/`에 올린다.
- 푸시 후 GitHub Pages 반영까지 보통 1분 안팎(브라우저 캐시로 최대 10분가량 늦게 보일 수 있음).

### `links.json` 항목 형식

```json
{
  "id": "CNT-0001",
  "title": "상품명 (카드 제목)",
  "subtitle": "한 줄 설명",
  "category": "생활 꿀팁",
  "keywords": ["문풍지", "현관문", "찬바람", "방풍", "소음", "CNT-0001"],
  "url": "https://link.coupang.com/a/...",
  "thumbnail": "posts/CNT-0001/01_cover.png",
  "date": "2026-12-21"
}
```

- 카테고리 칩은 `items`에 있는 `category` 값에서 자동 생성된다(새 카테고리 이름을 쓰면 칩도 자동으로 생김).
- 하단 쿠팡 파트너스 대가성 고지는 `index.html`에 고정 포함되어 있다.
