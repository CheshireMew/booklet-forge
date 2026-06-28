# Tools

公共脚本放在这里。项目专用构建脚本放在各自 `projects/<slug>/` 里。

- `archive_sources.py`：下载和归档网页资料。可用 `--sources` 指定 URL 列表，用 `--out` 指定输出目录。
- `validate_archive.py`：检查归档完整性。可用 `--archive` 指定归档目录。
- `inspect_links.py`：检查归档中的重复链接和候选推广链接。可用 `--archive` 指定归档目录。

默认路径指向 `sources/archive`，新项目传参数即可，不需要改脚本源码。
