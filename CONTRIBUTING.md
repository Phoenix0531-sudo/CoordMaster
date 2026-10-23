# Contributing to CoordMaster

Thanks for your interest! This is a small desktop survey/GIS helper and contributions are welcome.

## How to report a bug

Open a [GitHub Issue](https://github.com/Phoenix0531-sudo/CoordMaster/issues/new?template=bug_report.yml)
and include:

- CoordMaster version (from `pyproject.toml` or the release tag)
- Python version and operating system
- Steps to reproduce
- Expected vs. actual behaviour

## How to propose a feature

Open a [Feature Request](https://github.com/Phoenix0531-sudo/CoordMaster/issues/new?template=feature_request.yml)
and describe the use case, not just the solution.

## Development setup

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
# Python 3.12+
uv sync --frozen --extra dev
```

### Running tests

```bash
uv run pytest -q
```

### Code style

The project uses **ruff** for both linting and formatting. Run before committing:

```bash
ruff check .
ruff format .
```

A pre-commit config is available (`.pre-commit-config.yaml`) — run `pre-commit install` to activate it.

### License headers

Every `.py` file (except `ui.py` which is generated) must carry the SPDX MIT header.
`scripts/check_license_headers.py` checks this locally through pre-commit.

## Pull request process

1. Fork the repo and create a branch from `master`.
2. Make your changes — keep them focused on one concern.
3. Add or update tests as needed.
4. Run `ruff check .` and `pytest tests/` — both must pass.
5. Open a PR. CI runs Ruff and pytest on Python 3.12–3.14 and checks the Windows portable build.

## Code of conduct

Be respectful. This is a volunteer project.
