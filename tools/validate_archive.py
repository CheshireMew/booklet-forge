from __future__ import annotations

import json
import re
import argparse
from pathlib import Path


DEFAULT_ROOT = Path(__file__).resolve().parent.parent / "sources" / "archive"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a local source archive.")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ROOT, help="Archive directory to validate.")
    args = parser.parse_args()
    root = args.archive.resolve()

    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    missing: list[tuple[str, str]] = []
    image_patterns = (
        re.compile(r"!\[[^\]]*]\(([^)]+)\)"),
        re.compile(r"""<img[^>]+src=["']([^"']+)["']""", re.IGNORECASE),
    )

    for markdown_path in root.rglob("*.md"):
        text = markdown_path.read_text(encoding="utf-8", errors="ignore")
        for pattern in image_patterns:
            for match in pattern.finditer(text):
                ref = match.group(1).split(" ", 1)[0].strip("<>")
                if ref.startswith(("http://", "https://", "#", "mailto:", "tel:")):
                    continue
                candidate = root / ref
                if not candidate.exists():
                    missing.append((str(markdown_path.relative_to(root)), ref))

    print(f"sources: {manifest['source_count']}")
    print(f"archived: {manifest['archived_count']}")
    print(f"errors: {manifest['error_count']}")
    print(f"assets: {len(manifest['assets'])}")
    print(f"missing local image refs: {len(missing)}")
    for markdown_path, ref in missing[:30]:
        print(f"- {markdown_path} -> {ref}")
    return 1 if missing or manifest["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
