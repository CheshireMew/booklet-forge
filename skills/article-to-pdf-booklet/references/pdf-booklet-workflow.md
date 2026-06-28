# PDF Booklet Workflow

## 1. Source Archive

Create a durable local archive before writing.

- Save article HTML/Markdown, images, and uploaded screenshots under stable names.
- Prefer the Codex bundled Python for helper scripts when available. Local system Python often lacks PDF/image packages.
- For nested exports such as `ExportBlock-*.zip` containing another `Part-1.zip`, unpack into a stable workspace folder first. Use `scripts/unpack_export_blocks.py` when available to extract readable text, links, and image references.
- Inspect image contact sheets before writing so image-step mapping is not guessed from filenames. Use `scripts/make_contact_sheet.py` when available.
- Create a source coverage table with: source title, canonical URL, local archive path, images found, links found, target chapter, status.
- Treat live GitBook-style pages as mutable. They can be linked as further reading, but should not be used as fixed "coverage complete" evidence unless snapshotted.
- For each source, extract:
  - concrete steps
  - prices, dates, thresholds, quantities
  - tool names and project names
  - official URLs and referral URLs
  - screenshots and image captions
  - prompts and code blocks
  - personal experience and caveats

## 2. Book Structure

Use a real editorial structure:

```text
A. 大体领域
  - 详细章节 1
  - 详细章节 2
B. 大体领域
  - 详细章节 1
```

Avoid:

- turning natural paragraphs into TOC entries
- scattering related topics across distant chapters
- using AI-like headings such as "先给你一个心理预期" or "本章最后说一句"
- titles like "前言:为什么现在还值得做X"; use "前言" and put the rest in the body

Prefer reader urgency:

1. Basics and account setup
2. Profile/homepage
3. Engagement and reputation
4. Content system
5. AI/tooling and common prompts
6. Monetization and private domain
7. Risk response
8. Learning/resources and source coverage

Adjust this order when the user's goals differ.

Chapter migration:

- If the user says a file or topic is a separate chapter, rename the file to the project's chapter naming convention, add proper frontmatter and a single `#` chapter title, and insert it into the manifest at the requested position.
- Move ownership metadata with the content. Remove source references from the old chapter if that material is no longer there.
- After inserting or moving chapters, recompute internal anchors and links. Old links such as `#ch3_s4` can silently break when headings move.
- Do not preserve compatibility stubs, duplicate chapters, or old helper files unless the user explicitly asks for them.

## 3. TOC and Front Matter Layout

Treat front matter as designed pages, not automatic Markdown output.

Title/version source of truth:

- Store title, author, version, and cover path in a single manifest/config file.
- Generate the PDF filename from the manifest title and version, for example `柴郡的 𝕏 运营全面手册-v0.2.pdf`.
- Use the same manifest values for TOC title, page header, PDF metadata, and final output path.
- Do not leave old hardcoded filenames such as `v0.1` in the build script after a version change.
- Version bump convention: use a major bump for large structural rewrites, a minor bump for normal visible releases or batches of content/layout changes, and a patch bump for small typo/link/image fixes. If the project uses `v0.2` style versions, keep that style unless the user asks for full semver.

Clickable TOC:

- Keep the book title when the design already uses it; do not remove it just to save space unless the user asks.
- Use a two-level hierarchy: major chapter title, then concise subsection titles.
- Allow per-chapter control of visible TOC subsections. Dense utility chapters, prompt libraries, or basic registration tutorials may need only the chapter title in the visible TOC while still keeping real headings inside the chapter.
- Do not let one side of a two-column TOC look accidentally empty. Choose the column break by visual height and reading flow, not by chapter count alone.
- If the user says "left side should be filled," fill the left column first and put the remaining chapters on the right. Do not reinterpret this as "make both columns equal height."
- A professional TOC should look like grouped chapter blocks, not a compressed bullet list. Use spacing, lighter subsection color, and clear chapter numbering.
- Keep all TOC entries clickable after restyling. Verify link annotations on the rendered PDF page.
- Add the visible TOC page itself to the PDF reader outline/sidebar. A reader midway through the document should be able to jump back to the TOC page from the sidebar, not only from page thumbnails or manual page entry.
- Treat visible TOC and PDF reader outline as separate navigation surfaces. The visible TOC can suppress subsections for readability; the sidebar may still keep chapter/section hierarchy for in-reader navigation.
- Render the TOC page and inspect it. Text extraction cannot tell whether the page looks ugly.

Common TOC failure modes:

- mechanical split at chapter 6/7 while one column has obvious blank space
- over-tight leading that makes chapters visually merge
- section headings that are too similar to subsection text
- deleting the book title, subtitle, or other front matter because the layout is cramped
- adding decorative elements that do not fix the hierarchy problem
- forgetting to add the TOC page to the reader outline
- showing low-value utility subsections in the visible TOC just because they are `##` headings in the chapter

Contact/front-matter pages:

- Make contact pages self-contained and compact. They often need to fit on one page.
- Prefer labeled links over naked URLs when the label matters: X homepage, Telegram group, Substack, tutorial, exchange registration.
- QR codes should be large enough to scan but not dominate the page. If the supplied QR image has too much white margin, replace it with a cropped/smaller-margin version or reduce displayed size.
- Put community QR codes before conversion/affiliate sections when the user asks for that order.
- Do not duplicate tutorial links. If a tutorial link appears both in the general contact list and in a later exchange-registration sentence, keep the more contextual mention.
- Re-render the contact page after every QR or link-layout change and confirm it still fits on one page.

## 4. Writing Rules

Preserve the author's tone.

- Use natural paragraphs, not one sentence per line.
- Keep specific examples, even if messy.
- Keep the user's direct experience: "我当时...", "后来...", "我用的是...".
- Keep prompts in full. Prompt text is often the product, not decoration.
- Use bold, color, or callouts sparingly for useful emphasis.
- Prompt/code blocks can use a distinct color, but must not interrupt the reading flow.

Do not write:

- "原文中提到"
- "旧文里写过"
- "GitBook 里讲过"
- "这类内容不适合展开"
- "这里还是要提醒一句"
- "总之这类东西"
- "工具只是放大器"
- "真正重要的是..."
- "不是 X，而是 Y" when it is only rhetorical padding

## 5. Link Handling

Checklist:

- Preserve source official links and referral links.
- If replacing old links with user-supplied links, replace all occurrences consistently.
- Distinguish X `t.co` links from Telegram links. Do not assume shortened links are Telegram.
- Do not remove tool links from source material:
  - MediaFlow
  - SubtitleEdit
  - cobalt
  - VideoCaptioner
  - Whisper
  - FasterWhisper
  - FxTwitter / FxEmbed
  - Grok Build
  - X Pro
- In the PDF, links should be visible and underlined.
- Verify PDF annotations, not just extracted text, because URLs may not appear in text extraction.
- Verify internal anchors after any chapter reorder, rename, or heading change. A build failure for an undefined target is a structural error; fix the stale link at the source instead of removing the linked text.
- Preserve affiliate and referral links exactly unless the user asks to change them.
- When a user supplies exchange registration links, keep invitation codes and contract invitation codes as plain readable text near the link.

## 6. Image Handling

Images must be content, not decoration.

- Insert screenshots near the exact content they support.
- Use accurate captions. If the user corrects a caption, update both Markdown and rendered PDF.
- Avoid duplicate-image sections. If two sections use the same image, merge the description or remove one.
- If the user uploads a replacement image, copy it into assets with a stable descriptive filename.
- Keep source images out of the PDF only when unrelated or explicitly removed.
- When replacing an image that had the correct placement but wrong version, keep the placement and only swap the asset.
- If a screenshot has too much border or margin, prefer a tighter source image or controlled display size over awkward two-column hacks.

Visual QA:

- Render PDF pages to PNG.
- Inspect pages containing new images, TOC pages, dense prompt/code pages, and pages after large deletions.
- Check for text/image overlap, orphan captions, tiny images, washed-out text, and awkward page breaks.

## 7. AI-Filler Audit

Run a dedicated pass before final PDF generation.

Delete or compress:

- defensive repair sentences added after a correction
- generic chapter conclusions
- broad "this is important" statements without facts
- "not X but Y" rhetoric that does not add a concrete distinction
- "迟早会遇到", "有意义", "真正重要", "本质上" when not tied to a concrete action
- "这里不鼓励..." moralizing unless the source requires a compliance warning
- "不适合放在主线里..." when the user asked to organize all materials

Keep:

- personal anecdotes
- costs and thresholds
- exact steps
- links
- screenshots
- prompts
- tool comparisons
- platform caveats based on lived experience

## 8. PDF Anti-Theft and Ownership Marks

Use anti-theft features to raise unauthorized redistribution cost and preserve attribution. Do not present them as unbreakable DRM.

Recommended layers:

1. Visible ownership
   - Put author/brand name and official URL on cover.
   - Add a copyright/usage note near the front or back.
   - Add footer text such as author handle, site, or newsletter URL.
   - Add a subtle diagonal or background watermark only if it does not hurt readability.

2. Link-based attribution
   - Keep official homepage, subscription page, Telegram/community, and tutorial links clickable.
   - Use canonical links, not plain pasted URLs without labels.
   - Preserve referral links when the user uses them for attribution or monetization.

3. Metadata
   - Set PDF title, author, subject, keywords, creator, and producer fields when the PDF generator supports it.
   - Include version/date in metadata or inside the booklet so leaked copies can be identified.
   - Confirm metadata title matches the generated filename version.

4. Per-recipient traceability
   - When distributing privately, ask whether to generate individualized copies.
   - Add a small footer or watermark like `Licensed to: {name/email/order_id}`.
   - Keep a simple distribution log mapping recipient identifier to file hash and timestamp.
   - Use unique download links if the publishing platform supports them.

5. Permission flags
   - Set PDF permissions to discourage editing, modifying, page extraction, and annotation changes.
   - Keep text copying enabled by default.
   - Optionally restrict printing only if the user asks for it.
   - Explain permission labels plainly when asked. "Saving a copy" means the reader can save/duplicate the opened PDF; it is generally hard to prevent and should not be treated as real copy protection.
   - State clearly that permission flags are weak and can be bypassed by many PDF tools.
   - Do not let permission locks break accessibility, text selection/copying, link clicking, or legitimate reading.
   - After applying permissions, verify the PDF is encrypted and that link annotations are still present on TOC and contact pages.

6. Content fingerprinting
   - Add tiny version markers in the copyright page, footer, or metadata.
   - For paid/private copies, vary a harmless string per recipient so leaks are traceable.

Avoid:

- heavy watermarks that make screenshots ugly
- DRM claims that cannot be enforced
- disabling features the user needs, such as clickable links
- hiding attribution only in metadata; visible attribution matters more

Anti-theft QA:

- Render pages to confirm watermark/footer does not obscure text or images.
- Check PDF metadata after generation.
- Check link annotations still work after applying permissions or watermarking.
- For recipient-specific PDFs, verify the recipient mark appears on multiple pages and the output filename/hash is logged.

## 9. Revision Behavior After User Corrections

When the user points out a layout or content problem:

- Restate the intended fix in terms of the user's actual visual/content goal before editing.
- Do not make adjacent design changes, remove titles, or rewrite copy unless the correction requires it.
- If interrupted or corrected, assume the prior edit may be wrong and inspect the current rendered page before continuing.
- Prefer root-cause fixes in the generator or layout rules over hand-patching one page.
- Preserve already-approved elements: cover, wording, QR placement, permissions, link behavior, and image choices should not drift during later edits.

Examples:

- If the user says "联系方式只占一页," adjust image size, spacing, and page-specific layout. Do not delete required links.
- If the user says "目录左右两栏," decide where the column break should fall visually. Do not merely split the chapter list in half if that leaves one side ugly.
- If the user says "不要去掉大书名," restore it and do not reinterpret the request as a new visual redesign.

## 10. Final Validation

Before delivering:

1. Run source coverage checks.
2. Search for banned filler phrases and old wrong captions.
3. Check all required source URLs and promotion links.
4. Check image files exist and are referenced.
5. Apply requested ownership marks, watermark, metadata, and optional permission flags.
6. Build the PDF.
7. Inspect PDF metadata: page count, page size, file size, title, author, and creator fields.
8. Extract text for key terms that should/should not appear.
9. Inspect PDF link annotations for important URLs.
10. Inspect PDF outline/sidebar entries. Confirm the first navigation entry includes the TOC page when a visible TOC exists, and confirm chapter order matches the manifest. Use `scripts/inspect_pdf.py` when available.
11. Render representative pages and view them.
12. Verify watermark/footer visibility and readability.
13. Specifically render and inspect the TOC page and any contact/CTA page after layout changes.
14. When a build increments the version before failing, do not bump again blindly. Fix the structural problem and rebuild the already-incremented version unless the user asked for another version increment.
15. Report what changed, where the PDF is, and any known remaining risks.

## 11. Useful Search Patterns

Search for likely problems:

```text
原文中|旧文|GitBook 里|这里还是要提醒|总之|真正重要|本质上|不适合|工具只是放大器|AI 味通常
```

Search for missing source links by known domains:

```text
github.com|x.com|t.me|substack.com|example.com|gitbook.io|cobalt.tools|fxtwitter.com|api.fxtwitter.com
```

Search for image problems:

```text
示例|截图|配图|TODO|image|旧|记录示例
```
