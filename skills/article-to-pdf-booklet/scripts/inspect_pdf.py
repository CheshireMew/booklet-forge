#!/usr/bin/env python3
"""Inspect PDF metadata, permissions, outlines, annotations, and keyword coverage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pypdf import PdfReader


def walk_outline(items: list, depth: int = 0) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for item in items:
        if isinstance(item, list):
            rows.extend(walk_outline(item, depth + 1))
            continue
        rows.append({"depth": depth, "title": str(item.get("/Title"))})
    return rows


def inspect(pdf_path: Path, terms: list[str]) -> dict[str, object]:
    reader = PdfReader(str(pdf_path))
    metadata = reader.metadata or {}
    term_hits: dict[str, list[int]] = {term: [] for term in terms}
    annotation_counts: list[int] = []

    for page_index, page in enumerate(reader.pages, start=1):
        annotation_counts.append(len(page.get("/Annots") or []))
        if terms:
            text = page.extract_text() or ""
            for term in terms:
                if term in text:
                    term_hits[term].append(page_index)

    return {
        "path": str(pdf_path),
        "encrypted": reader.is_encrypted,
        "pages": len(reader.pages),
        "title": metadata.get("/Title"),
        "author": metadata.get("/Author"),
        "creator": metadata.get("/Creator"),
        "producer": metadata.get("/Producer"),
        "outline": walk_outline(reader.outline),
        "annotation_counts": annotation_counts,
        "term_hits": term_hits,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--term", action="append", default=[], help="Keyword expected in extracted text")
    parser.add_argument("--json", action="store_true", help="Emit full JSON report")
    args = parser.parse_args()

    report = inspect(args.pdf, args.term)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    print(f"path: {report['path']}")
    print(f"encrypted: {report['encrypted']}")
    print(f"pages: {report['pages']}")
    print(f"title: {report['title']}")
    print(f"author: {report['author']}")
    print("outline first 20:")
    for item in report["outline"][:20]:
        print(f"{'  ' * int(item['depth'])}- {item['title']}")
    if args.term:
        print("term hits:")
        for term, pages in report["term_hits"].items():
            print(f"- {term}: {pages}")
    print(f"total annotations: {sum(report['annotation_counts'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
