#!/usr/bin/env python3
"""일상발견연구소(@daily_find.lab) 링크 모음 페이지용 links.json 업데이트 스크립트.

새 간편링크(CNT-XXXX)를 links.json의 맨 위(최신)에 추가한다.
같은 id가 이미 있으면 그 항목을 새 내용으로 바꿔 맨 위로 올린다(멱등).
`--push`를 주면 변경분을 git add/commit/push origin main까지 실행한다.

사용 예 (저장소 어디서든 실행 가능):
  python3 scripts/add_link.py \\
    --id CNT-0002 \\
    --title "싱크대 배수구 거름망 일회용 500매" \\
    --subtitle "매일 갈아 끼우는 미세 거름망" \\
    --category "주방 소도구" \\
    --keywords "거름망, 싱크대, 배수구, 일회용" \\
    --url "https://link.coupang.com/a/...." \\
    --thumbnail assets/products/CNT-0002.png \\
    --date 2026-12-23 \\
    --push

- --date 를 빼면 오늘 날짜(KST)로 채운다.
- --keywords 는 쉼표(,)로 구분한다. 콘텐츠 번호(id)는 검색에 자동으로 쓰이므로 넣지 않아도 되고, 넣어도 저장하지 않는다.
- --thumbnail 은 링크 허브 카드에 보일 **상품 대표 사진** 경로(저장소 루트 기준 상대경로, 예: assets/products/CNT-0002.png 또는 .jpg).
  카드뉴스 표지(posts/CNT-XXXX/01_cover.png)가 아니라 상품 사진을 쓴다.
  생략하면 assets/products/<id>.png (없으면 .jpg 순으로 찾고, 그것도 없으면 .png 경로로 채운다).
  파일이 없으면 경고만 하고 추가를 계속한다.
- Python 3 표준 라이브러리만 사용한다.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

KST = timezone(timedelta(hours=9))
DEFAULT_ROOT = Path(__file__).resolve().parent.parent
INTERNAL_ID_RE = re.compile(r"^CNT[-_ ]?\d+$", re.IGNORECASE)
THUMB_EXTS = (".png", ".jpg", ".jpeg", ".webp")


def now_kst() -> datetime:
    return datetime.now(KST)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="links.json 맨 위에 새 간편링크를 추가한다.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--id", required=True, help="콘텐츠 번호 (예: CNT-0002)")
    p.add_argument("--title", required=True, help="상품명 (카드 제목)")
    p.add_argument("--subtitle", default="", help="한 줄 설명 문구")
    p.add_argument("--category", required=True, help="카테고리 (예: 생활 꿀팁, 주방 소도구)")
    p.add_argument("--keywords", default="", help="쉼표로 구분한 검색 키워드 (콘텐츠 번호 id는 넣지 않는다)")
    p.add_argument("--url", required=True, help="쿠팡 파트너스 간편링크 (https://link.coupang.com/...)")
    p.add_argument("--thumbnail", default="", help="상품 대표 사진 경로 (기본: assets/products/<id>.png 또는 .jpg)")
    p.add_argument("--date", default=None, help="YYYY-MM-DD (기본: 오늘, KST)")
    p.add_argument("--root", default=str(DEFAULT_ROOT), help="저장소 루트 (기본: 이 스크립트의 상위 폴더)")
    p.add_argument("--push", action="store_true", help="변경 시 git add/commit/push origin main 실행")
    p.add_argument("--dry-run", action="store_true", help="파일을 쓰지 않고 결과만 출력")
    return p.parse_args(argv)


def clean(value: str) -> str:
    return " ".join(str(value or "").split())


def split_keywords(raw: str, item_id: str) -> tuple[list[str], list[str]]:
    parts = [clean(k) for k in str(raw or "").split(",")]
    keywords: list[str] = []
    dropped: list[str] = []
    for k in parts:
        if not k:
            continue
        if INTERNAL_ID_RE.match(k) or (item_id and k.lower() == item_id.lower()):
            dropped.append(k)
            continue
        if k not in keywords:
            keywords.append(k)
    return keywords, dropped


def default_thumbnail(root: Path, item_id: str) -> str:
    """상품 대표 사진의 기본 경로: assets/products/<id>.png (없으면 .jpg 등 순)."""
    for ext in THUMB_EXTS:
        rel = f"assets/products/{item_id}{ext}"
        if (root / rel).is_file():
            return rel
    return f"assets/products/{item_id}.png"


def build_entry(args: argparse.Namespace, root: Path) -> dict:
    item_id = clean(args.id)
    title = clean(args.title)
    subtitle = clean(args.subtitle)
    category = clean(args.category)
    url = clean(args.url)
    thumbnail = clean(args.thumbnail).lstrip("./")
    date = clean(args.date) if args.date else now_kst().strftime("%Y-%m-%d")
    if not thumbnail:
        thumbnail = default_thumbnail(root, item_id.upper())

    if not item_id:
        sys.exit("오류: --id 가 비어 있습니다.")
    if not title:
        sys.exit("오류: --title 이 비어 있습니다.")
    if not category:
        sys.exit("오류: --category 가 비어 있습니다.")
    if not url.startswith(("https://", "http://")):
        sys.exit(f"오류: --url 은 http(s) 주소여야 합니다: {url!r}")
    if "link.coupang.com" not in url:
        print(f"주의: 쿠팡 파트너스 간편링크(link.coupang.com)가 아닌 URL입니다: {url}", file=sys.stderr)
    if not item_id.upper().startswith("CNT-") or len(item_id) != 8:
        print(f"주의: 콘텐츠 번호 형식은 보통 CNT-0001 처럼 'CNT-' + 숫자 4자리입니다: {item_id}", file=sys.stderr)
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        sys.exit(f"오류: --date 는 YYYY-MM-DD 형식이어야 합니다: {date!r}")

    keywords, dropped_keywords = split_keywords(args.keywords, item_id)
    if dropped_keywords:
        print(
            "안내: 콘텐츠 번호는 태그로 노출하지 않으므로 keywords에서 뺐습니다 (검색은 id로 계속 됨): "
            + ", ".join(dropped_keywords),
            file=sys.stderr,
        )
    if thumbnail.startswith("posts/"):
        print(
            f"주의: {thumbnail} 는 카드뉴스 이미지입니다. 링크 허브 썸네일에는 상품 대표 사진"
            f"(assets/products/{item_id.upper()}.png 또는 .jpg)을 넣어 주세요.",
            file=sys.stderr,
        )

    return {
        "id": item_id,
        "title": title,
        "subtitle": subtitle,
        "category": category,
        "keywords": keywords,
        "url": url,
        "thumbnail": thumbnail,
        "date": date,
    }


def load_links(path: Path) -> dict:
    if not path.exists():
        return {"schema_version": "1.0", "updated_at": None, "items": []}
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        data = {"schema_version": "1.0", "updated_at": None, "items": data}
    if not isinstance(data, dict) or not isinstance(data.get("items", []), list):
        sys.exit(f"오류: {path} 형식이 예상과 다릅니다(items 배열이 없음).")
    data.setdefault("items", [])
    return data


def run_git(root: Path, *git_args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(root), *git_args],
        text=True,
        capture_output=True,
    )


def git_push(root: Path, entry: dict) -> None:
    paths = ["links.json"]
    thumb = entry.get("thumbnail") or ""
    if thumb and (root / thumb).is_file() and not thumb.startswith("../"):
        paths.append(thumb)
    add = run_git(root, "add", *paths)
    if add.returncode != 0:
        sys.exit(f"git add 실패: {add.stderr.strip()}")

    diff = run_git(root, "diff", "--cached", "--quiet")
    if diff.returncode == 0:
        print("변경 사항이 없어 커밋·푸시를 건너뜁니다.")
        return

    message = f"feat(links): add {entry['id']} — {entry['title'][:60]}"
    commit = run_git(root, "commit", "-m", message)
    if commit.returncode != 0:
        sys.exit(f"git commit 실패: {(commit.stderr or commit.stdout).strip()}")

    push = run_git(root, "push", "origin", "main")
    if push.returncode != 0:
        sys.exit(f"git push 실패: {(push.stderr or push.stdout).strip()}")
    print("git push 완료 → https://hayoungv.github.io/daily-find-lab-media/ (반영까지 1분 안팎)")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = Path(args.root).resolve()
    links_path = root / "links.json"

    entry = build_entry(args, root)

    if entry["thumbnail"] and not (root / entry["thumbnail"]).is_file():
        print(
            f"주의: 상품 사진이 저장소에 없습니다: {entry['thumbnail']} "
            "(assets/products/<id>.png 로 복사해 두면 카드에 상품 사진이 보입니다. 지금은 🔎 대체 아이콘이 보임)",
            file=sys.stderr,
        )

    data = load_links(links_path)
    items = data.get("items", [])

    replaced = any(
        str(it.get("id", "")).lower() == entry["id"].lower() for it in items if isinstance(it, dict)
    )
    items = [it for it in items if not (isinstance(it, dict) and str(it.get("id", "")).lower() == entry["id"].lower())]
    items.insert(0, entry)
    data["items"] = items
    data["updated_at"] = now_kst().isoformat(timespec="seconds")

    if args.dry_run:
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        print(f"[dry-run] {links_path} 에 쓰지 않았습니다. 총 {len(items)}개 항목.")
        return 0

    with links_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")

    action = "교체 후 맨 위로 이동" if replaced else "맨 위에 추가"
    print(f"[{entry['id']}] {action}: {entry['title']}")
    print(f"  카테고리: {entry['category']} | 날짜: {entry['date']} | 총 {len(items)}개 항목")
    print(f"  파일: {links_path}")

    if args.push:
        git_push(root, entry)
    else:
        print("  (파일만 갱신됨 — 반영하려면: git -C %s add links.json && git commit -m '...' && git push origin main)" % root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
