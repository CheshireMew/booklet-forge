from __future__ import annotations

import hashlib
import html
import json
import mimetypes
import os
import re
import sys
import time
import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote, urljoin, urlparse, urlunparse

sys.path.insert(0, str(Path(__file__).resolve().parent / ".python-packages"))

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as html_to_markdown


ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent
SOURCE_LIST = WORKSPACE / "sources" / "source_urls.txt"
OUT = WORKSPACE / "sources" / "archive"
RAW_HTML = OUT / "raw_html"
ARTICLES = OUT / "articles"
GITBOOK = OUT / "gitbook"
ASSETS = OUT / "assets"
MANIFEST = OUT / "manifest.json"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
)

IMAGE_EXTS = {
    ".avif",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".svg",
    ".webp",
}


@dataclass
class Source:
    title: str
    url: str


def read_sources() -> list[Source]:
    sources: list[Source] = []
    for line in SOURCE_LIST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        title, url = line.split("\t", 1)
        sources.append(Source(title=title.strip(), url=url.strip()))
    return sources


def configure_paths(source_list: Path, out_dir: Path) -> None:
    global SOURCE_LIST, OUT, RAW_HTML, ARTICLES, GITBOOK, ASSETS, MANIFEST
    SOURCE_LIST = source_list.resolve()
    OUT = out_dir.resolve()
    RAW_HTML = OUT / "raw_html"
    ARTICLES = OUT / "articles"
    GITBOOK = OUT / "gitbook"
    ASSETS = OUT / "assets"
    MANIFEST = OUT / "manifest.json"


def clean_url(url: str) -> str:
    parsed = urlparse(url)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", "", ""))


def slug_from_url(index: int, url: str, fallback: str = "page") -> str:
    parsed = urlparse(url)
    path = unquote(parsed.path).strip("/")
    token = path.split("/")[-1] if path else fallback
    token = token.removesuffix(".md")
    token = re.sub(r"[^A-Za-z0-9._+-]+", "-", token).strip("-._")
    if not token:
        token = fallback
    return f"{index:03d}-{token[:90]}"


def ensure_dirs() -> None:
    for path in (OUT, RAW_HTML, ARTICLES, GITBOOK, ASSETS):
        path.mkdir(parents=True, exist_ok=True)


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Accept": "*/*"})
    return s


def fetch(s: requests.Session, url: str, retries: int = 3) -> requests.Response:
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            response = s.get(url, timeout=30, allow_redirects=True)
            if response.status_code >= 500:
                raise requests.HTTPError(f"{response.status_code} from {url}")
            return response
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            time.sleep(attempt)
    raise RuntimeError(f"Failed to fetch {url}: {last_error}")


def title_from_soup(soup: BeautifulSoup, fallback: str) -> str:
    for selector in ("h1.entry-title", "h1", 'meta[property="og:title"]', "title"):
        node = soup.select_one(selector)
        if not node:
            continue
        if node.name == "meta":
            text = node.get("content", "")
        else:
            text = node.get_text(" ", strip=True)
        if text:
            return html.unescape(text).replace(" - 柴宝养成计划", "").strip()
    return fallback


def choose_blog_content(soup: BeautifulSoup) -> BeautifulSoup:
    for selector in (
        ".entry-content.content-main",
        ".entry-content",
        "article .content",
        "article",
        "main",
    ):
        node = soup.select_one(selector)
        if node:
            return BeautifulSoup(str(node), "html.parser")
    return BeautifulSoup(str(soup.body or soup), "html.parser")


def remove_noise(soup: BeautifulSoup) -> None:
    for selector in (
        "script",
        "style",
        "noscript",
        "iframe",
        ".post-copyright",
        ".post-tags",
        ".post-like",
        ".social-share",
        ".comments",
        ".comment",
        ".reward",
        ".related-posts",
    ):
        for node in soup.select(selector):
            node.decompose()


def iter_srcset(value: str) -> Iterable[str]:
    for part in value.split(","):
        url = part.strip().split(" ")[0]
        if url:
            yield url


def is_probable_asset(url: str) -> bool:
    parsed = urlparse(url)
    ext = Path(parsed.path).suffix.lower()
    return ext in IMAGE_EXTS or "/files/" in parsed.path


def ext_from_response(url: str, response: requests.Response) -> str:
    ext = Path(urlparse(response.url or url).path).suffix.lower()
    if ext and len(ext) <= 8:
        return ext
    content_type = response.headers.get("content-type", "").split(";", 1)[0].strip()
    guessed = mimetypes.guess_extension(content_type) if content_type else None
    return guessed or ".bin"


def asset_name(url: str, response: requests.Response) -> str:
    parsed = urlparse(response.url or url)
    base = unquote(Path(parsed.path).stem)
    base = re.sub(r"[^A-Za-z0-9._+-]+", "-", base).strip("-._")[:60] or "asset"
    digest = hashlib.sha1((response.url or url).encode("utf-8")).hexdigest()[:10]
    return f"{base}-{digest}{ext_from_response(url, response)}"


def download_asset(
    s: requests.Session,
    url: str,
    base_url: str,
    local_dir: Path,
    manifest_assets: dict[str, str],
) -> str | None:
    if not url or url.startswith(("data:", "mailto:", "tel:", "#")):
        return None
    absolute = urljoin(base_url, url)
    parsed = urlparse(absolute)
    if parsed.scheme not in {"http", "https"}:
        return None
    key = clean_url(absolute)
    if key in manifest_assets:
        return manifest_assets[key]
    response = fetch(s, absolute)
    if response.status_code >= 400:
        return None
    local_dir.mkdir(parents=True, exist_ok=True)
    name = asset_name(absolute, response)
    target = local_dir / name
    target.write_bytes(response.content)
    rel = os.path.relpath(target, OUT).replace("\\", "/")
    manifest_assets[key] = rel
    return rel


def localize_html_assets(
    s: requests.Session,
    soup: BeautifulSoup,
    base_url: str,
    local_dir: Path,
    manifest_assets: dict[str, str],
) -> int:
    count = 0
    for node in soup.select("img, source"):
        for attr in ("src", "data-src", "data-lazy-src", "data-original"):
            value = node.get(attr)
            if not value:
                continue
            rel = download_asset(s, value, base_url, local_dir, manifest_assets)
            if rel:
                node["src"] = rel
                count += 1
        for attr in ("srcset", "data-srcset"):
            value = node.get(attr)
            if not value:
                continue
            first = next(iter_srcset(value), "")
            rel = download_asset(s, first, base_url, local_dir, manifest_assets)
            if rel:
                node["src"] = rel
                del node[attr]
                count += 1
    for node in soup.select("a[href]"):
        href = node.get("href", "")
        if is_probable_asset(urljoin(base_url, href)):
            rel = download_asset(s, href, base_url, local_dir, manifest_assets)
            if rel:
                node["href"] = rel
                count += 1
    return count


def markdown_image_links(text: str) -> list[str]:
    links: list[tuple[int, str]] = []
    patterns = (
        r"!\[[^\]]*\]\(([^)]+)\)",
        r"""<img[^>]+src=["']([^"']+)["']""",
    )
    for pattern in patterns:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            url = match.group(1).strip().split(" ", 1)[0].strip("<>")
            links.append((match.start(), url))
    return [url for _, url in sorted(links)]


def markdown_non_image_links(text: str) -> Iterable[str]:
    patterns = (
        r"(?<!!)\[[^\]]+\]\(([^)]+)\)",
        r"""<a[^>]+href=["']([^"']+)["']""",
    )
    for pattern in patterns:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            url = match.group(1).strip().split(" ", 1)[0].strip("<>")
            yield url


def rendered_gitbook_images(s: requests.Session, markdown_url: str) -> list[str]:
    page_url = markdown_url.removesuffix(".md")
    response = fetch(s, page_url)
    soup = BeautifulSoup(response.text, "html.parser")
    images: list[str] = []
    for node in soup.select("main img[src]"):
        src = node.get("src", "")
        if not src or "~gitbook/icon" in src:
            continue
        images.append(urljoin(response.url, src))
    return images


def localize_markdown_assets(
    s: requests.Session,
    text: str,
    base_url: str,
    local_dir: Path,
    manifest_assets: dict[str, str],
    rendered_images: list[str] | None = None,
) -> tuple[str, int]:
    replacements: dict[str, str] = {}

    image_links = markdown_image_links(text)
    for index, link in enumerate(image_links):
        source = rendered_images[index] if rendered_images and index < len(rendered_images) else link
        rel = download_asset(s, source, base_url, local_dir, manifest_assets)
        if rel:
            replacements[link] = rel

    for link in markdown_non_image_links(text):
        absolute = urljoin(base_url, link)
        if is_probable_asset(absolute):
            rel = download_asset(s, link, base_url, local_dir, manifest_assets)
            if rel:
                replacements[link] = rel
    for old, new in sorted(replacements.items(), key=lambda item: len(item[0]), reverse=True):
        text = text.replace(old, new)
    return text, len(replacements)


def archive_blog(s: requests.Session, source: Source, index: int, manifest_assets: dict[str, str]) -> dict:
    slug = slug_from_url(index, source.url, "article")
    raw_target = RAW_HTML / f"{slug}.html"
    article_dir = ARTICLES / slug
    article_dir.mkdir(parents=True, exist_ok=True)

    response = fetch(s, source.url)
    raw_target.write_text(response.text, encoding=response.encoding or "utf-8")
    soup = BeautifulSoup(response.text, "html.parser")
    title = title_from_soup(soup, source.title)
    content = choose_blog_content(soup)
    remove_noise(content)
    image_count = localize_html_assets(s, content, response.url, article_dir / "images", manifest_assets)
    markdown = html_to_markdown(
        str(content),
        heading_style="ATX",
        bullets="-",
        strip=["script", "style"],
    ).strip()
    output = article_dir / "content.md"
    output.write_text(
        f"# {title}\n\n"
        f"> Source: {response.url}\n"
        f"> Archived: {datetime.now(timezone.utc).isoformat()}\n\n"
        f"{markdown}\n",
        encoding="utf-8",
    )
    return {
        "type": "blog",
        "title": title,
        "source_url": source.url,
        "final_url": response.url,
        "raw_html": os.path.relpath(raw_target, OUT).replace("\\", "/"),
        "markdown": os.path.relpath(output, OUT).replace("\\", "/"),
        "images_downloaded": image_count,
        "status_code": response.status_code,
    }


def parse_llms_links(text: str) -> list[tuple[str, str]]:
    links: list[tuple[str, str]] = []
    for match in re.finditer(r"- \[([^\]]+)\]\((https://0xcheshire\.gitbook\.io/X/[^)]+\.md)\)", text):
        links.append((match.group(1), match.group(2)))
    return links


def archive_gitbook(s: requests.Session, source: Source, index: int, manifest_assets: dict[str, str]) -> dict:
    gitbook_dir = GITBOOK / slug_from_url(index, source.url, "gitbook")
    pages_dir = gitbook_dir / "pages"
    assets_dir = gitbook_dir / "assets"
    pages_dir.mkdir(parents=True, exist_ok=True)

    llms_url = urljoin(source.url.rstrip("/") + "/", "llms.txt")
    llms_response = fetch(s, llms_url)
    llms_text = llms_response.text
    (gitbook_dir / "llms.txt").write_text(llms_text, encoding="utf-8")

    page_links = parse_llms_links(llms_text)
    pages: list[dict] = []
    total_assets = 0
    combined_parts = [
        f"# {source.title}",
        "",
        f"> Source: {source.url}",
        f"> Index: {llms_response.url}",
        f"> Archived: {datetime.now(timezone.utc).isoformat()}",
        "",
    ]

    for page_index, (title, url) in enumerate(page_links, start=1):
        response = fetch(s, url)
        text = response.text
        rendered_images = rendered_gitbook_images(s, response.url)
        localized, asset_count = localize_markdown_assets(
            s,
            text,
            response.url,
            assets_dir,
            manifest_assets,
            rendered_images=rendered_images,
        )
        total_assets += asset_count
        page_slug = slug_from_url(page_index, url, "page")
        page_path = pages_dir / f"{page_slug}.md"
        page_path.write_text(localized.rstrip() + "\n", encoding="utf-8")
        pages.append(
            {
                "title": title,
                "source_url": url,
                "final_url": response.url,
                "markdown": os.path.relpath(page_path, OUT).replace("\\", "/"),
                "assets_downloaded": asset_count,
                "status_code": response.status_code,
            }
        )
        combined_parts.append(f"\n\n---\n\n<!-- source: {response.url} -->\n\n")
        combined_parts.append(localized.rstrip())

    combined_path = gitbook_dir / "combined.md"
    combined_path.write_text("\n".join(combined_parts).rstrip() + "\n", encoding="utf-8")
    return {
        "type": "gitbook",
        "title": source.title,
        "source_url": source.url,
        "index_url": llms_response.url,
        "llms": os.path.relpath(gitbook_dir / "llms.txt", OUT).replace("\\", "/"),
        "combined_markdown": os.path.relpath(combined_path, OUT).replace("\\", "/"),
        "page_count": len(pages),
        "assets_downloaded": total_assets,
        "pages": pages,
    }


def write_index(records: list[dict], assets: dict[str, str]) -> None:
    lines = [
        "# X Account Operation Source Archive",
        "",
        f"Archived: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Sources",
        "",
    ]
    for record in records:
        if record["type"] == "blog":
            lines.append(
                f"- [{record['title']}]({record['markdown']}) "
                f"({record['images_downloaded']} images)"
            )
        else:
            lines.append(
                f"- [{record['title']}]({record['combined_markdown']}) "
                f"({record['page_count']} pages, {record['assets_downloaded']} assets)"
            )
    lines.extend(["", "## Asset Map", ""])
    for source_url, local_path in sorted(assets.items()):
        lines.append(f"- `{local_path}` <- {source_url}")
    (OUT / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Archive article URLs and their images for a manual project.")
    parser.add_argument("--sources", type=Path, default=SOURCE_LIST, help="Tab-separated source title and URL list.")
    parser.add_argument("--out", type=Path, default=OUT, help="Output archive directory.")
    args = parser.parse_args()
    configure_paths(args.sources, args.out)

    ensure_dirs()
    s = session()
    sources = read_sources()
    records: list[dict] = []
    assets: dict[str, str] = {}
    errors: list[dict] = []

    for index, source in enumerate(sources, start=1):
        try:
            print(f"[{index}/{len(sources)}] {source.title}")
            if urlparse(source.url).netloc == "0xcheshire.gitbook.io":
                records.append(archive_gitbook(s, source, index, assets))
            else:
                records.append(archive_blog(s, source, index, assets))
        except Exception as exc:  # noqa: BLE001
            errors.append({"title": source.title, "url": source.url, "error": repr(exc)})
            print(f"  ERROR: {exc}")

    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_count": len(sources),
        "archived_count": len(records),
        "error_count": len(errors),
        "records": records,
        "assets": assets,
        "errors": errors,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    write_index(records, assets)
    print(f"Archived {len(records)} sources with {len(errors)} errors.")
    print(f"Output: {OUT}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
