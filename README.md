# Booklet Forge

**中文** · [한국어](README.ko.md)

Booklet Forge 是一个把文章、网页归档、Markdown 和本地图片整理成 PDF 小册子/手册的工作台。推荐仓库名：`booklet-forge`。

## 目录职责

- `projects/`：每一本手册一个独立项目。正文、图片、构建脚本、导出 PDF 都放在自己的项目目录里。
- `sources/`：原始资料和补充素材。这里保存下载归档、网页导出、用户上传图片、临时文本，不直接当成最终正文。
- `skills/`：Codex skill 真源。用 `tools/link_codex_skill.ps1` 可以把本地 Codex skill 桥接到这里。
- `templates/`：新手册项目模板。创建第二本书时，从这里复制一份到 `projects/`。
- `tools/`：公共采集、检查、归档脚本。
- `tmp/`：临时测试输出和一次性中间文件。

## Codex Skill

本仓库内置：

```text
skills/article-to-pdf-booklet/
```

把它链接到 Codex：

```powershell
.\tools\link_codex_skill.ps1
```

之后修改 `skills/article-to-pdf-booklet/` 就是在修改 Codex 实际读取的 skill。

## 新建一本手册

1. 复制模板：

```powershell
Copy-Item .\templates\manual-project .\projects\new-manual -Recurse
```

2. 把原始文章、图片、网页导出放到：

```text
sources/new-manual/
```

3. 修改：

```text
projects/new-manual/book.yml
projects/new-manual/meta/source-map.md
projects/new-manual/chapters/*.md
```

4. 在新项目目录构建：

```powershell
cd .\projects\new-manual
python validate_book.py
python build_pdf.py
```

如果本机 Python 缺依赖，先在工作台根目录安装：

```powershell
python -m pip install -r requirements.txt
```

## 规则

- 不改原始资料，只在项目正文里整理和重写。
- 每本书的 `assets/`、`chapters/`、`meta/`、`dist/` 互相隔离。
- 公共工具放 `tools/`，不要散落在根目录。
- 临时验证图、解压测试、一次性中间产物放 `tmp/`。
- `projects/`、`sources/`、`tmp/` 默认被 `.gitignore` 忽略，避免把私人资料、成书 PDF、原始归档提交到公开仓库。
