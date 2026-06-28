from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def parse_book_yml(text: str) -> tuple[str | None, list[str]]:
    cover_match = re.search(r'^cover:\s+"?([^"\n]+)"?', text, flags=re.MULTILINE)
    chapter_files = re.findall(r'^\s+file:\s+"?([^"\n]+)"?', text, flags=re.MULTILINE)
    return (cover_match.group(1) if cover_match else None, chapter_files)


def main() -> int:
    errors: list[str] = []
    config_path = ROOT / "book.yml"
    if not config_path.exists():
        errors.append("missing book.yml")
    else:
        cover, chapter_files = parse_book_yml(config_path.read_text(encoding="utf-8"))
        if not cover:
            errors.append("book.yml has no cover")
        elif not (ROOT / cover).exists():
            errors.append(f"missing cover: {cover}")

        if not chapter_files:
            errors.append("book.yml has no chapter files")
        for chapter_file in chapter_files:
            path = ROOT / chapter_file
            if not path.exists():
                errors.append(f"missing chapter: {chapter_file}")
            elif not path.read_text(encoding="utf-8").lstrip().startswith("---"):
                errors.append(f"chapter has no frontmatter: {chapter_file}")

    link_rules = ROOT / "meta" / "link-replacements.json"
    if not link_rules.exists():
        errors.append("missing meta/link-replacements.json")
    else:
        json.loads(link_rules.read_text(encoding="utf-8"))

    print(f"book root: {ROOT}")
    print(f"chapters: {len(list((ROOT / 'chapters').glob('*.md')))}")
    print(f"errors: {len(errors)}")
    for error in errors:
        print(f"- {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
