from __future__ import annotations

import argparse
import html
import re
import textwrap
from pathlib import Path

from PIL import Image as PILImage
from pypdf import PdfReader, PdfWriter
from pypdf.constants import UserAccessPermissions
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "dist"
BUILD = ROOT / "build"
COVER_PDF = BUILD / "cover.pdf"
BODY_PDF = BUILD / "body.pdf"
DEFAULT_PDF_OWNER_PASSWORD = "manual-owner"

PAGE_W, PAGE_H = A4
MARGIN_X = 20 * mm
MARGIN_TOP = 18 * mm
MARGIN_BOTTOM = 18 * mm

FONT_REGULAR = "CJKRegular"
FONT_BOLD = "CJKBold"
FONT_MONO = "CJKMono"
FONT_MATH = "CJKMath"


class LinkedHeading(Paragraph):
    def __init__(self, text: str, style: ParagraphStyle, destination: str, outline_level: int | None = None):
        super().__init__(text, style)
        self.destination = destination
        self.outline_level = outline_level
        self.outline_text = re.sub(r"<[^>]+>", "", text)

    def draw(self) -> None:
        self.canv.bookmarkPage(self.destination)
        if self.outline_level is not None:
            self.canv.addOutlineEntry(self.outline_text, self.destination, level=self.outline_level, closed=False)
        super().draw()


def register_fonts() -> None:
    candidates = [
        ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/msyhbd.ttc"),
        ("C:/Windows/Fonts/NotoSansSC-VF.ttf", "C:/Windows/Fonts/simhei.ttf"),
        ("C:/Windows/Fonts/simsun.ttc", "C:/Windows/Fonts/simhei.ttf"),
    ]
    for regular, bold in candidates:
        try:
            if Path(regular).exists() and Path(bold).exists():
                pdfmetrics.registerFont(TTFont(FONT_REGULAR, regular))
                pdfmetrics.registerFont(TTFont(FONT_BOLD, bold))
                pdfmetrics.registerFont(TTFont(FONT_MONO, regular))
                register_math_font(regular)
                return
        except Exception:
            continue
    raise RuntimeError("No usable Chinese font found.")


def register_math_font(fallback_path: str) -> None:
    math_candidates = [
        "C:/Windows/Fonts/cambria.ttc",
        "C:/Windows/Fonts/seguisym.ttf",
    ]
    for font_path in math_candidates:
        try:
            if Path(font_path).exists():
                pdfmetrics.registerFont(TTFont(FONT_MATH, font_path))
                return
        except Exception:
            continue
    pdfmetrics.registerFont(TTFont(FONT_MATH, fallback_path))


def read_book_yml() -> tuple[str, str, str, str, list[tuple[str, str]]]:
    text = book_yml_path().read_text(encoding="utf-8")
    title = re.search(r'^title:\s+"([^"]+)"', text, re.MULTILINE).group(1)
    author = re.search(r'^author:\s+"([^"]+)"', text, re.MULTILINE).group(1)
    version = re.search(r'^version:\s+"([^"]+)"', text, re.MULTILINE).group(1)
    cover = re.search(r'^cover:\s+"?([^"\n]+)"?', text, re.MULTILINE).group(1)
    chapters: list[tuple[str, str]] = []
    current_title = None
    for line in text.splitlines():
        title_match = re.match(r'\s+title:\s+"([^"]+)"', line)
        file_match = re.match(r'\s+file:\s+"?([^"\n]+)"?', line)
        if title_match:
            current_title = title_match.group(1)
        elif file_match and current_title:
            chapters.append((current_title, file_match.group(1)))
            current_title = None
    return title, author, version, cover, chapters


def book_yml_path() -> Path:
    return ROOT / "book.yml"


def read_pdf_owner_password() -> str:
    text = book_yml_path().read_text(encoding="utf-8")
    match = re.search(r'^\s+owner_password:\s+"([^"]+)"', text, re.MULTILINE)
    return match.group(1) if match else DEFAULT_PDF_OWNER_PASSWORD


def normalize_version(version: str) -> str:
    version = version.strip()
    return version if version.startswith("v") else f"v{version}"


def output_pdf_path(title: str, version: str) -> Path:
    safe_title = re.sub(r'[<>:"/\\|?*]', "_", title).strip()
    return OUT / f"{safe_title}-{normalize_version(version)}.pdf"


def bump_version(version: str, level: str) -> str:
    match = re.fullmatch(r"v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[-_a-zA-Z0-9.]*)?", version.strip())
    if not match:
        raise ValueError(f"Unsupported version format: {version}")
    major = int(match.group(1))
    minor = int(match.group(2) or 0)
    patch = int(match.group(3) or 0)
    if level == "major":
        major += 1
        minor = 0
        patch = 0
    elif level == "minor":
        minor += 1
        patch = 0
    elif level == "patch":
        patch += 1
    else:
        raise ValueError(f"Unsupported bump level: {level}")
    return f"v{major}.{minor}" if patch == 0 else f"v{major}.{minor}.{patch}"


def write_book_version(version: str) -> None:
    path = book_yml_path()
    text = path.read_text(encoding="utf-8")
    text = re.sub(r'^version:\s+"[^"]+"', f'version: "{version}"', text, count=1, flags=re.MULTILINE)
    path.write_text(text, encoding="utf-8")


def strip_frontmatter(text: str) -> str:
    return re.sub(r"\A---\n.*?\n---\n\n?", "", text, flags=re.DOTALL)


def parse_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"\A---\n(.*?)\n---\n?", text, flags=re.DOTALL)
    if not match:
        return {}
    metadata: dict[str, str] = {}
    for raw_line in match.group(1).splitlines():
        line = raw_line.strip()
        if not line or line.startswith("- ") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip('"').strip("'")
    return metadata


def frontmatter_flag(chapter_path: Path, key: str, default: bool = True) -> bool:
    metadata = parse_frontmatter(chapter_path.read_text(encoding="utf-8"))
    value = metadata.get(key)
    if value is None:
        return default
    return value.strip().lower() not in {"false", "no", "0", "off"}


def _break_url_label(label: str) -> str:
    return html.escape(label).replace("/", "/<wbr/>").replace(".", ".<wbr/>")


def para_text(text: str) -> str:
    link_tokens: dict[str, str] = {}

    def stash_link(label: str, url: str) -> str:
        token = f"@@LINK{len(link_tokens)}@@"
        safe_url = html.escape(url, quote=True)
        safe_label = _break_url_label(label)
        link_tokens[token] = f'<link href="{safe_url}" color="#2563eb"><u>{safe_label}</u></link>'
        return token

    text = re.sub(
        r"\[([^\]]+)\]((?:\(https?://[^)]+\))|(?:\(#sec:[^)]+\)))",
        lambda m: stash_link(m.group(1), m.group(2)[1:-1].replace("#sec:", "#")),
        text,
    )
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+|#[^)]+)\)",
        lambda m: stash_link(m.group(1), m.group(2)),
        text,
    )
    text = re.sub(r"<(https?://[^>]+)>", lambda m: stash_link(m.group(1), m.group(1)), text)
    text = re.sub(
        r"(?<![\"'=])(https?://[^\s)]+)",
        lambda m: stash_link(m.group(1), m.group(1)),
        text,
    )
    text = html.escape(text)
    text = text.replace("𝕏", rf"<font name='{FONT_MATH}'>𝕏</font>")
    text = re.sub(r"`([^`]+)`", rf"<font name='{FONT_MONO}'>\1</font>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", text)
    text = re.sub(r"==([^=]+)==", r"<font color='#9a6a1f'><b>\1</b></font>", text)
    text = re.sub(r"!!([^!]+)!!", r"<font color='#b91c1c'><b>\1</b></font>", text)
    for token, markup in link_tokens.items():
        text = text.replace(token, markup)
    return text


def styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "BookTitle",
            parent=base["Title"],
            fontName=FONT_BOLD,
            fontSize=25,
            leading=34,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#111827"),
            spaceAfter=20,
        ),
        "toc_h": ParagraphStyle(
            "TocHeading",
            parent=base["Heading1"],
            fontName=FONT_BOLD,
            fontSize=18,
            leading=25,
            textColor=colors.HexColor("#111827"),
            spaceAfter=10,
            wordWrap="CJK",
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName=FONT_BOLD,
            fontSize=22,
            leading=30,
            textColor=colors.HexColor("#111827"),
            spaceBefore=0,
            spaceAfter=14,
            wordWrap="CJK",
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName=FONT_BOLD,
            fontSize=16.2,
            leading=23,
            textColor=colors.HexColor("#111827"),
            spaceBefore=15,
            spaceAfter=8,
            wordWrap="CJK",
        ),
        "h3": ParagraphStyle(
            "H3",
            parent=base["Heading3"],
            fontName=FONT_BOLD,
            fontSize=13,
            leading=19,
            textColor=colors.HexColor("#1f2937"),
            spaceBefore=11,
            spaceAfter=6,
            wordWrap="CJK",
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName=FONT_REGULAR,
            fontSize=11.4,
            leading=20,
            textColor=colors.HexColor("#0f172a"),
            alignment=TA_LEFT,
            firstLineIndent=0,
            spaceAfter=8,
            splitLongWords=True,
            wordWrap="CJK",
        ),
        "body_no_indent": ParagraphStyle(
            "BodyNoIndent",
            parent=base["BodyText"],
            fontName=FONT_REGULAR,
            fontSize=11.4,
            leading=20,
            textColor=colors.HexColor("#0f172a"),
            alignment=TA_LEFT,
            spaceAfter=8,
            splitLongWords=True,
            wordWrap="CJK",
        ),
        "quote": ParagraphStyle(
            "Quote",
            parent=base["BodyText"],
            fontName=FONT_REGULAR,
            fontSize=10.6,
            leading=18,
            leftIndent=10,
            rightIndent=6,
            borderColor=colors.HexColor("#d6b980"),
            borderWidth=1,
            borderPadding=8,
            textColor=colors.HexColor("#111827"),
            backColor=colors.HexColor("#fbfaf7"),
            spaceBefore=5,
            spaceAfter=9,
            splitLongWords=True,
            wordWrap="CJK",
        ),
        "code": ParagraphStyle(
            "Code",
            parent=base["Code"],
            fontName=FONT_MONO,
            fontSize=10,
            leading=16,
            textColor=colors.HexColor("#7c2d12"),
            backColor=colors.HexColor("#fff7ed"),
            borderPadding=6,
            spaceBefore=4,
            spaceAfter=8,
            splitLongWords=True,
            wordWrap="CJK",
        ),
        "toc": ParagraphStyle(
            "TOC",
            parent=base["BodyText"],
            fontName=FONT_BOLD,
            fontSize=12,
            leading=17,
            textColor=colors.HexColor("#111827"),
            spaceBefore=6,
            spaceAfter=3,
            wordWrap="CJK",
        ),
        "toc_sub": ParagraphStyle(
            "TOCSub",
            parent=base["BodyText"],
            fontName=FONT_REGULAR,
            fontSize=10.2,
            leading=14.5,
            leftIndent=18,
            firstLineIndent=-8,
            textColor=colors.HexColor("#1f2937"),
            spaceAfter=1.5,
            wordWrap="CJK",
        ),
        "caption": ParagraphStyle(
            "Caption",
            parent=base["BodyText"],
            fontName=FONT_REGULAR,
            fontSize=9,
            leading=12.5,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#4b5563"),
            spaceAfter=10,
        ),
    }


def make_header_footer(title: str):
    def add_header_footer(canv: canvas.Canvas, _doc) -> None:
        page = canv.getPageNumber()
        canv.saveState()
        canv.setFillColor(colors.HexColor("#4b5563"))
        draw_mixed_string(canv, MARGIN_X, PAGE_H - 10 * mm, title, 8)
        canv.drawRightString(PAGE_W - MARGIN_X, 10 * mm, str(page))
        canv.setStrokeColor(colors.HexColor("#e5e7eb"))
        canv.setLineWidth(0.4)
        canv.line(MARGIN_X, PAGE_H - 12 * mm, PAGE_W - MARGIN_X, PAGE_H - 12 * mm)
        canv.restoreState()

    return add_header_footer


def draw_mixed_string(canv: canvas.Canvas, x: float, y: float, text: str, font_size: float) -> None:
    cursor = x
    for part in re.split("(𝕏)", text):
        if not part:
            continue
        font_name = FONT_MATH if part == "𝕏" else FONT_REGULAR
        canv.setFont(font_name, font_size)
        canv.drawString(cursor, y, part)
        cursor += canv.stringWidth(part, font_name, font_size)


def draw_cover(cover_path: Path) -> None:
    COVER_PDF.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(COVER_PDF), pagesize=A4)
    with PILImage.open(cover_path) as img:
        iw, ih = img.size
    scale = max(PAGE_W / iw, PAGE_H / ih)
    draw_w = iw * scale
    draw_h = ih * scale
    x = (PAGE_W - draw_w) / 2
    y = (PAGE_H - draw_h) / 2
    c.drawImage(str(cover_path), x, y, draw_w, draw_h, preserveAspectRatio=False, mask="auto")
    c.showPage()
    c.save()


def image_flowable(path: Path, caption: str, max_width: float) -> list:
    if not path.exists():
        return [Paragraph(f"[缺图: {html.escape(str(path))}]", styles()["body"])]
    with PILImage.open(path) as img:
        iw, ih = img.size
    width = min(max_width * 0.92, iw)
    height = ih * (width / iw)
    max_height = 135 * mm
    if height > max_height:
        height = max_height
        width = iw * (height / ih)
    return [KeepTogether([
        Spacer(1, 8),
        Image(str(path), width=width, height=height),
        Paragraph(para_text(caption), styles()["caption"]),
    ])]


def wrap_code_block(lines: list[str], width: int = 54) -> str:
    wrapped: list[str] = []
    for line in lines:
        if len(line) <= width:
            wrapped.append(line)
        else:
            wrapped.extend(textwrap.wrap(line, width=width, break_long_words=True, replace_whitespace=False))
    return "\n".join(wrapped)


def flush_paragraph(lines: list[str], story: list, style: ParagraphStyle) -> None:
    if not lines:
        return
    text = "\n".join(line.strip() for line in lines if line.strip())
    if text:
        story.append(Paragraph(para_text(text), style))
    lines.clear()


def link_text(text: str, destination: str) -> str:
    return f'<link href="#{destination}" color="#111827">{para_text(text)}</link>'


def markdown_to_flowables(markdown: str, base_dir: Path, chapter_index: int) -> list:
    st = styles()
    story: list = []
    lines = markdown.splitlines()
    paragraph: list[str] = []
    in_code = False
    code_lines: list[str] = []
    bullet_items: list = []
    number_items: list = []
    h2_index = 0

    def flush_bullets() -> None:
        nonlocal bullet_items
        if bullet_items:
            story.append(ListFlowable(bullet_items, bulletType="bullet", leftIndent=15, bulletFontName=FONT_REGULAR))
            bullet_items = []

    def flush_numbers() -> None:
        nonlocal number_items
        if number_items:
            story.append(ListFlowable(number_items, bulletType="1", leftIndent=18, bulletFontName=FONT_REGULAR))
            number_items = []

    for raw in lines:
        line = raw.rstrip()
        if line.strip().startswith("```"):
            flush_paragraph(paragraph, story, st["body"])
            flush_bullets()
            flush_numbers()
            if in_code:
                story.append(Preformatted(wrap_code_block(code_lines, width=44), st["code"]))
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(line)
            continue

        image_match = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line.strip())
        if image_match:
            flush_paragraph(paragraph, story, st["body"])
            flush_bullets()
            flush_numbers()
            caption = image_match.group(1) or "图片"
            img_path = (base_dir / image_match.group(2)).resolve()
            story.extend(image_flowable(img_path, caption, PAGE_W - 2 * MARGIN_X))
            continue

        if not line.strip():
            flush_paragraph(paragraph, story, st["body"])
            flush_bullets()
            flush_numbers()
            continue

        if line.startswith("# "):
            flush_paragraph(paragraph, story, st["body"])
            flush_bullets()
            flush_numbers()
            story.append(PageBreak() if story else Spacer(1, 0))
            story.append(
                LinkedHeading(
                    para_text(line[2:].strip()),
                    st["h1"],
                    f"ch{chapter_index}",
                    outline_level=0,
                )
            )
        elif line.startswith("## "):
            flush_paragraph(paragraph, story, st["body"])
            flush_bullets()
            flush_numbers()
            h2_index += 1
            story.append(
                LinkedHeading(
                    para_text(line[3:].strip()),
                    st["h2"],
                    f"ch{chapter_index}_s{h2_index}",
                    outline_level=1,
                )
            )
        elif line.startswith("### "):
            flush_paragraph(paragraph, story, st["body"])
            flush_bullets()
            flush_numbers()
            story.append(Paragraph(para_text(line[4:].strip()), st["h3"]))
        elif line.startswith("> "):
            flush_paragraph(paragraph, story, st["body"])
            flush_bullets()
            flush_numbers()
            story.append(Paragraph(para_text(line[2:].strip()), st["quote"]))
        elif re.match(r"^[-*]\s+", line):
            flush_paragraph(paragraph, story, st["body"])
            flush_numbers()
            item_text = re.sub(r"^[-*]\s+", "", line).strip()
            bullet_items.append(ListItem(Paragraph(para_text(item_text), st["body_no_indent"])))
        elif re.match(r"^\d+\.\s+", line):
            flush_paragraph(paragraph, story, st["body"])
            flush_bullets()
            item_text = re.sub(r"^\d+\.\s+", "", line).strip()
            number_items.append(ListItem(Paragraph(para_text(item_text), st["body_no_indent"])))
        else:
            paragraph.append(line)

    flush_paragraph(paragraph, story, st["body"])
    flush_bullets()
    flush_numbers()
    return story


def chapter_headings(
    chapter_path: Path,
    chapter_index: int,
    include_subsections: bool = True,
) -> list[tuple[int, str, str]]:
    headings: list[tuple[int, str]] = []
    markdown = strip_frontmatter(chapter_path.read_text(encoding="utf-8"))
    h2_index = 0
    in_code = False
    for line in markdown.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        match = re.match(r"^(#{1,2})\s+(.+)$", line.strip())
        if match:
            level = len(match.group(1))
            if level == 1:
                headings.append((level, match.group(2).strip(), f"ch{chapter_index}"))
            elif level == 2:
                h2_index += 1
                if include_subsections:
                    headings.append((level, match.group(2).strip(), f"ch{chapter_index}_s{h2_index}"))
    return headings


def toc_flowables(title: str, chapters: list[tuple[str, str]]) -> list:
    st = styles()
    toc_col = ParagraphStyle(
        "TOCColumn",
        parent=st["toc"],
        fontSize=11.1,
        leading=14.6,
        spaceBefore=0,
        spaceAfter=1.4,
    )
    toc_sub_col = ParagraphStyle(
        "TOCSubColumn",
        parent=st["toc_sub"],
        fontSize=8.8,
        leading=11.4,
        leftIndent=12,
        firstLineIndent=-8,
        textColor=colors.HexColor("#4b5563"),
        spaceAfter=0.35,
    )

    indexed_chapters = list(enumerate(chapters, start=1))
    split_at = 7 if len(indexed_chapters) >= 12 else (len(indexed_chapters) + 1) // 2

    def toc_chapter_link(chapter_index: int, chapter_title: str) -> str:
        safe_title = html.escape(chapter_title)
        return (
            f'<link href="#ch{chapter_index}" color="#111827">'
            f'<font color="#9a6a1f">{chapter_index:02d}</font>&nbsp;&nbsp;<b>{safe_title}</b>'
            f"</link>"
        )

    def toc_sub_link(heading: str, destination: str) -> str:
        safe_heading = html.escape(heading)
        return f'<link href="#{destination}" color="#4b5563">·&nbsp;{safe_heading}</link>'

    def column_flowables(chapter_slice: list[tuple[int, tuple[str, str]]]) -> list:
        column: list = []
        for chapter_index, (chapter_title, file_path) in chapter_slice:
            chapter_path = ROOT / file_path
            include_subsections = frontmatter_flag(chapter_path, "toc_subsections", default=True)
            group: list = [
                Paragraph(toc_chapter_link(chapter_index, chapter_title), toc_col)
            ]
            for level, heading, destination in chapter_headings(chapter_path, chapter_index, include_subsections):
                if level == 2:
                    group.append(Paragraph(toc_sub_link(heading, destination), toc_sub_col))
            group.append(Spacer(1, 5.2))
            column.extend(group)
        return column

    left = column_flowables(indexed_chapters[:split_at])
    right = column_flowables(indexed_chapters[split_at:])
    table = Table(
        [[left, right]],
        colWidths=[76 * mm, 76 * mm],
        hAlign="LEFT",
        style=TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (0, 0), 0),
                ("RIGHTPADDING", (0, 0), (0, 0), 14),
                ("LEFTPADDING", (1, 0), (1, 0), 14),
                ("RIGHTPADDING", (1, 0), (1, 0), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("LINEBEFORE", (1, 0), (1, 0), 0.4, colors.HexColor("#e5e7eb")),
            ]
        ),
    )
    return [
        Paragraph(para_text(title), st["title"]),
        LinkedHeading("目录", st["toc_h"], "toc", outline_level=0),
        table,
        PageBreak(),
    ]


def build_body(title: str, author: str, chapters: list[tuple[str, str]]) -> None:
    st = styles()
    BODY_PDF.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(BODY_PDF),
        pagesize=A4,
        rightMargin=MARGIN_X,
        leftMargin=MARGIN_X,
        topMargin=MARGIN_TOP + 5 * mm,
        bottomMargin=MARGIN_BOTTOM,
        title=title,
        author=author,
    )
    story: list = []
    story.extend(toc_flowables(title, chapters))

    for idx, (chapter_title, file_path) in enumerate(chapters, start=1):
        chapter_path = ROOT / file_path
        markdown = strip_frontmatter(chapter_path.read_text(encoding="utf-8"))
        flowables = markdown_to_flowables(markdown, chapter_path.parent, idx)
        if idx > 1:
            story.append(PageBreak())
        story.extend(flowables)

    header_footer = make_header_footer(title)
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)


def merge_pdf(title: str, author: str, version: str, final_pdf: Path) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    writer = PdfWriter()
    cover_reader = PdfReader(str(COVER_PDF))
    for page in cover_reader.pages:
        writer.add_page(page)

    body_reader = PdfReader(str(BODY_PDF))
    for page in body_reader.pages:
        writer.add_page(page)

    def add_outline_items(items: list, parent=None) -> None:
        last_parent = parent
        for item in items:
            if isinstance(item, list):
                add_outline_items(item, last_parent)
                continue
            title = item.get("/Title")
            try:
                page_number = body_reader.get_destination_page_number(item) + len(cover_reader.pages)
            except Exception:
                continue
            last_parent = writer.add_outline_item(title, page_number, parent=parent)

    add_outline_items(body_reader.outline)
    writer.add_metadata(
        {
            "/Title": f"{title} {normalize_version(version)}",
            "/Author": author,
            "/Subject": "Article manual generated from Markdown sources",
            "/Keywords": "manual, booklet, articles, markdown, pdf",
            "/Creator": "article-to-pdf-booklet workflow",
            "/Producer": "Codex + ReportLab + pypdf",
        }
    )
    permissions = (
        UserAccessPermissions.PRINT
        | UserAccessPermissions.PRINT_TO_REPRESENTATION
        | UserAccessPermissions.EXTRACT
        | UserAccessPermissions.EXTRACT_TEXT_AND_GRAPHICS
    )
    writer.encrypt(
        user_password="",
        owner_password=read_pdf_owner_password(),
        permissions_flag=permissions,
        algorithm="AES-256",
    )
    with final_pdf.open("wb") as f:
        writer.write(f)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build an article manual PDF.")
    parser.add_argument(
        "--bump",
        choices=["major", "minor", "patch"],
        help="Update book.yml version before building: major for large rewrites, minor for normal releases, patch for small fixes.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    register_fonts()
    title, author, version, cover, chapters = read_book_yml()
    if args.bump:
        version = bump_version(version, args.bump)
        write_book_version(version)
        title, author, version, cover, chapters = read_book_yml()
    final_pdf = output_pdf_path(title, version)
    draw_cover(ROOT / cover)
    build_body(title, author, chapters)
    merge_pdf(title, author, version, final_pdf)
    print(final_pdf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
