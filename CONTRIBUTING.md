# Contributing

Thanks for looking at this. A few notes that keep changes easy to review:

- Run the tests before opening a pull request: `python -m pytest -q`.
- If you change weights, caps, categories, or the tag mapping, say why in the
  pull request and show the rankings before and after
  (`python -m riyadh_livability.cli rankings`).
- Data changes need a source. If you refresh the snapshot, use the fetch
  command and keep the provenance metadata intact — do not hand-edit counts.
- Keep the core library dependency-free. FastAPI is only for the API layer.
- Small, focused pull requests are easier to merge than large ones.
