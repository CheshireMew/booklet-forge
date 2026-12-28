# Booklet Forge

[中文](README.md) · **한국어**

Booklet Forge는 글, 웹 페이지 보관본, Markdown 문서, 로컬 이미지를 모아 PDF 소책자나 매뉴얼을 만드는 작업 공간입니다. 저장소 이름은 `booklet-forge`를 권장합니다.

## 디렉터리별 역할

- `projects/`에는 책마다 독립된 프로젝트를 만듭니다. 본문, 이미지, 빌드 스크립트, 완성된 PDF를 해당 프로젝트 디렉터리에 보관합니다.
- `sources/`에는 다운로드한 아카이브, 내보낸 웹 페이지, 사용자가 올린 이미지, 임시 텍스트 등 원본과 보충 자료를 둡니다. 이 자료를 그대로 최종 본문으로 사용하지 않습니다.
- `skills/`에는 Codex 스킬의 원본이 있습니다. `tools/link_codex_skill.ps1`을 실행하면 로컬 Codex에서 이 디렉터리를 참조합니다.
- `templates/`에는 새 매뉴얼을 위한 프로젝트 템플릿이 있습니다. 다음 책을 만들 때 `projects/`로 복사하세요.
- `tools/`에는 자료 수집, 검사, 보관에 쓰는 공용 스크립트를 둡니다.
- `tmp/`에는 임시 테스트 결과와 일회성 중간 파일을 둡니다.

## Codex 스킬

저장소에 포함된 스킬의 경로는 다음과 같습니다.

```text
skills/article-to-pdf-booklet/
```

다음 명령으로 Codex에 연결합니다.

```powershell
.\tools\link_codex_skill.ps1
```

이제 `skills/article-to-pdf-booklet/`을 수정하면 Codex가 실제로 읽는 스킬에 바로 반영됩니다.

## 새 매뉴얼 만들기

1. 템플릿을 복사합니다.

```powershell
Copy-Item .\templates\manual-project .\projects\new-manual -Recurse
```

2. 원문, 이미지, 내보낸 웹 페이지를 다음 경로에 넣습니다.

```text
sources/new-manual/
```

3. 다음 파일을 수정합니다.

```text
projects/new-manual/book.yml
projects/new-manual/meta/source-map.md
projects/new-manual/chapters/*.md
```

4. 새 프로젝트 디렉터리에서 검사와 빌드를 실행합니다.

```powershell
cd .\projects\new-manual
python validate_book.py
python build_pdf.py
```

로컬 Python에 필요한 패키지가 없다면 먼저 작업 공간의 루트에서 설치합니다.

```powershell
python -m pip install -r requirements.txt
```

## 작업 규칙

- 원본 자료는 그대로 두고 프로젝트 본문에서만 편집하거나 다시 씁니다.
- 각 책의 `assets/`, `chapters/`, `meta/`, `dist/`를 다른 책과 분리합니다.
- 공용 도구는 루트에 흩어 놓지 않고 `tools/`에 모읍니다.
- 검사용 이미지, 압축 해제 테스트 결과, 일회성 중간 파일은 `tmp/`에 둡니다.
- 개인 자료, 완성된 PDF, 원본 아카이브가 공개 저장소에 커밋되지 않도록 기본 `.gitignore`에서 `projects/`, `sources/`, `tmp/`를 제외합니다.
