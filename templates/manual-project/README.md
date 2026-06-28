# Manual Project Template

复制这个目录后，先改 `book.yml`，尤其是书名、版本、来源目录和 `pdf.owner_password`，再替换 `assets/cover.png` 和 `chapters/` 里的内容。

## 目录

- `book.yml`：书名、版本、封面、章节顺序。
- `chapters/`：正文 Markdown。
- `assets/`：正文配图和封面。
- `meta/`：资料覆盖表、写作规则、链接规则。
- `build/`：构建中间文件。
- `dist/`：最终 PDF。

## 构建

```powershell
python validate_book.py
python build_pdf.py
```
