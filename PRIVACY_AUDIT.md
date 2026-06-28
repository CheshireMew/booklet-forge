# Privacy Audit

Last checked: 2026-06-28

## Do Not Commit

The following paths contain user-specific drafts, source archives, screenshots, referral links, QR codes, PDFs, or local test outputs. They are ignored by `.gitignore`:

- `projects/*`
- `sources/*`
- `tmp/*`
- `**/build/`
- `**/dist/`
- `*.pdf`
- `*.zip`
- `tools/.python-packages/`

## Public-Safe Paths

These paths are intended to be safe for a public repository:

- `README.md`
- `requirements.txt`
- `.gitignore`
- `PRIVACY_AUDIT.md`
- `skills/article-to-pdf-booklet/`
- `templates/manual-project/`
- `tools/*.py`
- `tools/*.ps1`
- `tools/README.md`

## Notes

- The template PDF builder must stay generic. Do not copy a personal project's `build_pdf.py` into `templates/` without removing hard-coded contact pages, referral links, QR codes, and metadata.
- Keep real projects local unless they are deliberately prepared as public examples.
