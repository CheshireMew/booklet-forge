from __future__ import annotations

import re
import argparse
from collections import Counter, defaultdict
from pathlib import Path


DEFAULT_ARCHIVE = Path(__file__).resolve().parent.parent / "sources" / "archive"
DEFAULT_KEYWORDS = ("t.co", "okx", "binance", "t.me", "substack", "ref=", "invite", "join")
URL_RE = re.compile(r"https?://[^\s)>]+")


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect repeated and promotional links in a source archive.")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE, help="Archive directory to inspect.")
    parser.add_argument(
        "--keyword",
        action="append",
        default=[],
        help="Additional keyword/domain to flag in candidate old or promotional URLs.",
    )
    args = parser.parse_args()
    archive = args.archive.resolve()
    roots = [archive / "articles", archive / "gitbook" / "025-X" / "pages"]

    urls: Counter[str] = Counter()
    locations: dict[str, list[str]] = defaultdict(list)

    for root in roots:
        if not root.exists():
            continue
        for path in root.rglob("*.md"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            for line_no, line in enumerate(text.splitlines(), start=1):
                for match in URL_RE.finditer(line):
                    url = match.group(0).rstrip(".,;，。；")
                    urls[url] += 1
                    if len(locations[url]) < 8:
                        locations[url].append(f"{path}:{line_no}")

    print("## Repeated URLs")
    for url, count in urls.most_common():
        if count >= 2:
            print(f"{count}\t{url}")
            for loc in locations[url][:5]:
                print(f"  - {loc}")

    print("\n## Candidate old/promo URLs")
    keywords = tuple(keyword.lower() for keyword in (*DEFAULT_KEYWORDS, *args.keyword))
    for url, count in urls.most_common():
        if any(keyword in url.lower() for keyword in keywords):
            print(f"{count}\t{url}")
            for loc in locations[url][:8]:
                print(f"  - {loc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
