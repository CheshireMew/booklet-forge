#!/usr/bin/env python3
"""Unpack nested article export ZIPs and extract readable HTML text plus asset lists."""

from __future__ import annotations

import argparse
import json
import re
import zipfile
from html import unescape
from html.parser import HTMLParser
from pathlib import Path


class HtmlExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.text: list[str] = []
        self.links: list[dict[str, str]] = []
        self.images: list[str] = []
        self.href: str | None = None
        self.skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key: value or "" for key, value in attrs}
        if tag in {"style", "script", "svg"}:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag == "a":
            self.href = attrs_dict.get("href")
        if tag == "img" and attrs_dict.get("src"):
            self.images.append(attrs_dict["src"])
        if tag in {"p", "div", "h1", "h2", "h3", "li", "br", "tr", "figcaption"}:
            self.text.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"style", "script", "svg"} and self.skip_depth:
            self.skip_depth -= 1
            return
        if self.skip_depth:
            return
        if tag == "a":
            self.href = None
        if tag in {"p", "div", "h1", "h2", "h3", "li", "tr", "figcaption"}:
            self.text.append("\n")

    def handle_data(self, data: str) -> None:
        if self.skip_depth:
            return
        value = unescape(data).strip()
        if not value:
            return
        self.text.append(value)
        if self.href:
            self.links.append({"text": value, "href": self.href})


def safe_extract(zip_path: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.infolist():
            target = (destination / member.filename).resolve()
            if not str(target).startswith(str(destination.resolve())):
                raise ValueError(f"Unsafe ZIP member path: {member.filename}")
        archive.extractall(destination)


def clean_lines(raw_parts: list[str]) -> list[str]:
    raw = " ".join(raw_parts).replace("\r", "")
    lines: list[str] = []
    for part in raw.split("\n"):
        line = " ".join(part.split())
        if line:
            lines.append(line)
    return lines


def extract_html(html_path: Path, text_dir: Path) -> dict[str, object]:
    parser = HtmlExtractor()
    parser.feed(html_path.read_text(encoding="utf-8", errors="ignore"))
    lines = clean_lines(parser.text)
    text_dir.mkdir(parents=True, exist_ok=True)
    text_path = text_dir / f"{html_path.stem}.txt"
    text_path.write_text("\n".join(lines), encoding="utf-8")
    return {
        "html": str(html_path),
        "text": str(text_path),
        "line_count": len(lines),
        "images": parser.images,
        "links": parser.links,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zips", nargs="+", type=Path, help="Outer ZIP files to unpack")
    parser.add_argument("--out", type=Path, default=Path("incoming-sources"), help="Output directory")
    args = parser.parse_args()

    manifest: list[dict[str, object]] = []
    args.out.mkdir(parents=True, exist_ok=True)

    for index, zip_path in enumerate(args.zips, start=1):
        outer_dir = args.out / f"export-{index}"
        safe_extract(zip_path, outer_dir)
        for nested_zip in sorted(outer_dir.rglob("*.zip")):
            nested_dir = nested_zip.with_suffix("")
            safe_extract(nested_zip, nested_dir)
        for html_path in sorted(outer_dir.rglob("*.html")):
            manifest.append(extract_html(html_path, args.out / "extracted-text"))

    manifest_path = args.out / "source-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(manifest_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
