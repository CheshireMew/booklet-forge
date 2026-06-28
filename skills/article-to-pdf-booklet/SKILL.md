---
name: article-to-pdf-booklet
description: Create polished PDF booklets from article archives, blog URLs, Markdown/HTML sources, and local images. Use when the user asks to collect articles and images, reorganize old posts into a standalone booklet/manual, preserve author voice, build a clickable table of contents, include images and links, add watermark/anti-theft ownership marks, generate or revise a PDF, audit missing details, or turn a writing archive into a maintainable PDF publication workflow.
---

# Article to PDF Booklet

## Operating Rule

Build a standalone booklet, not an article dump. Preserve the author's voice, keep concrete details, links, screenshots, prices, steps, prompts, and examples, and remove generic filler only after checking the source material.

For the full workflow and QA checklist, read `references/pdf-booklet-workflow.md` before doing substantial work.

Reusable helper scripts live in `scripts/`:

- `unpack_export_blocks.py`: unpack nested article export ZIPs and extract readable HTML text, links, and image references.
- `make_contact_sheet.py`: create image contact sheets before mapping screenshots to steps.
- `inspect_pdf.py`: inspect PDF metadata, encryption, outlines, annotations, and expected keyword hits.

Run scripts with the Codex bundled Python when available, because the system Python may not include PDF/image packages such as `pypdf` and `Pillow`.

## Core Workflow

1. Archive sources first.
   - Download or save every source article, image, attachment, and supplied screenshot.
   - Keep a source index with title, URL, local path, and intended destination chapter.
   - Do not use changing GitBook or live documentation pages as fixed coverage evidence unless the user explicitly approves.

2. Establish the book structure before writing.
   - Use grouped domains with chapter-level subsections, not one natural paragraph per TOC item.
   - Make the PDF table of contents clickable.
   - Distinguish the visible TOC page from the PDF reader outline/sidebar; both must be useful navigation surfaces.
   - Design the TOC as a page, not a dumped list. Balance density, hierarchy, and column flow deliberately.
   - When moving material into a standalone chapter, migrate the manifest, file name, frontmatter/source metadata, internal links, and TOC behavior together; do not leave half-migrated references.
   - Keep title, author, version, and output filename in one manifest/config source. Do not hardcode old names in the generator.
   - Keep the booklet as an independent entity. Avoid wording like "原文中", "旧文写过", "GitBook 里讲过"; move useful information into the booklet.

3. Rewrite manually against the sources.
   - Preserve the author's language style and concrete experience.
   - Do not smooth over details. Keep tool names, URLs, costs, dates, steps, caveats, screenshots, and prompt text.
   - Do not decide that a source is "not suitable" and collapse it without asking. If it is included, extract the useful details.

4. Treat links and images as first-class content.
   - Preserve original official links and referral links unless the user asks to replace them.
   - Add user promotion links only where they fit naturally.
   - Render links visibly as clickable, underlined text in the PDF.
   - Insert relevant images near the content they support, with accurate captions.
   - For contact/CTA pages, use labeled links and compact image sizing so the page reads as a designed front/back matter page, not a pile of URLs and screenshots.

5. Add anti-theft and ownership marks when the booklet will be distributed.
   - Prefer visible attribution: cover credit, copyright page, footer, contact links, and subtle watermark.
   - For private distribution, support per-recipient watermark text when the user provides recipient identifiers.
   - Put the version in the PDF filename and metadata so distributed copies can be identified.
   - Use PDF permission locks for edit/modify restrictions, but do not disable text copying unless the user explicitly asks.
   - Treat permission locks as weak friction, not real DRM; never promise impossible protection.

6. Run iterative QA.
   - Compare each source against the draft for missing facts, links, images, and prompts.
   - Audit for AI-flavored filler and remove it.
   - Render PDF pages and inspect visually: TOC, images, typography, link styling, page breaks, and captions.
   - Inspect PDF outlines/bookmarks and permission labels in a real reader when navigation or anti-theft behavior matters.
   - When the user criticizes a layout, identify the visual intent before editing. Do not "fix" by removing content the user did not ask to remove.

## Non-Negotiables

- Do not replace source details with generic advice.
- Do not add defensive "补丁句" to explain prior mistakes.
- Do not use one-line-per-sentence poetry layout for prose.
- Do not create fake completeness by overusing small headings.
- Do not leave old links, duplicate images, or wrong captions after user corrections.
- Do not claim a PDF can be fully protected from redistribution. Use ownership marks and traceability instead.
- Do not generate the final PDF until validation, link checks, image checks, and visual spot checks pass.

## When Revising an Existing Booklet

Prefer root-cause edits over local patching. If a user points out one missing link or wrong image, inspect nearby related sources and repeated patterns, then migrate all affected instances. Rebuild the PDF and verify the final artifact, not just the Markdown.
