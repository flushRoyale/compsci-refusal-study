# Share package: refusal study progress (2026-12-02)

- `progress_report.pdf`: full progress report: what's observed, the setup record, proposed tests, rubric, results schema, how to read disagreement, open decisions, and the master prompt in the appendix
- `progress_deck.pdf` / `progress_deck.pptx`: the same story as 11 slides (the .pptx is editable)
- `master_prompt.md`: paste into Claude Code or Codex to rebuild the setup on your Mac; it stops before any study prompt
- `source/`: build script and HTML used to make the PDFs (rebuild: `python build.py <study folder> <out folder>`, needs python-pptx; PDFs printed with headless Chrome)
