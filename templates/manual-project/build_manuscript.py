from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def read_config() -> tuple[str, str, list[str]]:
    text = (ROOT / "book.yml").read_text(encoding="utf-8")
    title = re.search(r'^title:\s+"([^"]+)"', text, re.MULTILINE).group(1)
    cover = re.search(r'^cover:\s+"?([^"\n]+)"?', text, re.MULTILINE).group(1)
    chapters = re.findall(r'^\s+file:\s+"?([^"\n]+)"?', text, re.MULTILINE)
    return title, cover, chapters


def strip_frontmatter(text: str) -> str:
    return re.sub(r"\A---\n.*?\n---\n\n?", "", text, flags=re.DOTALL)


def main() -> int:
    title, cover, chapters = read_config()
    parts = [
        f"<!-- Generated: {datetime.now().isoformat(timespec='seconds')} -->",
        "",
        f"# {title}",
        "",
        f"![封面](../{cover})",
        "",
        "\\newpage",
        "",
    ]

    for chapter in chapters:
        path = ROOT / chapter
        parts.append(strip_frontmatter(path.read_text(encoding="utf-8")).rstrip())
        parts.extend(["", "\\newpage", ""])

    output = ROOT / "build" / "manuscript.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
