# Release process

[Русский](../../ru/maintainers/releasing.md) | **English**

`main` is the stable channel and `dev` is the development channel. `CHANGELOG.md` is the single source of user-visible release history and the GitHub Release body.

Verify four conditions for version `X.Y.Z`.

- `pyproject.toml` and `andycraft.__version__` contain `X.Y.Z`.
- `CHANGELOG.md` contains a non-empty `## [X.Y.Z]` section.
- The verified `dev` candidate is merged into `main`.
- Tag `vX.Y.Z` points to the current verified `main` commit.

Before merging into `main`, replace `X.Y.Z` with the candidate version and run these checks.

```bash
uv sync --locked --group dev
uv audit --locked
uv run --locked python scripts/check_release.py --tag vX.Y.Z
uv run --locked ruff check src scripts/check_release.py scripts/smoke_wheel.py
uv run --locked mypy src/andycraft
uv run --locked bandit -q -r src
uv run --locked pytest -q
uv run --locked python -m compileall -q src
uv build
uv run --isolated --no-project --with dist/andycraft-X.Y.Z-py3-none-any.whl python scripts/smoke_wheel.py
```

`.github/workflows/ci.yml` checks pull requests and pushes to `main` and `dev` on Windows and Ubuntu with Python 3.13 and 3.14. The dependency audit runs on Ubuntu with Python 3.13. CI does not publish artifacts.

`check_release.py` verifies the package name, entry point, description, repository URL and MIT license. `smoke_wheel.py` exercises the installed CLI in two temporary directories. The new `ai-app` project for OpenCode covers `compact` mode, on-demand guidance, facts output, sync, diagnostics and preservation of `project.md` on uninstall. The `.ai-rules.toml` project checks that sync retains `full` mode, legacy paths and user text. It also checks that `migrate --dry-run` leaves the project untouched and `migrate --yes` moves the files while preserving the mode and instructions. Neither test launches an agent.

Pushing the tag triggers `.github/workflows/release.yml`. After validation, build and wheel tests it creates or updates the GitHub Release with notes extracted from `CHANGELOG.md`, then uploads the wheel and source distribution. This workflow does not publish to PyPI.
