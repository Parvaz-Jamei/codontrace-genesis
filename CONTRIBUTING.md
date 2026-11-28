# Contributing

## Product naming

- Public product name: **CodonTrace Genesis**
- PyPI / import package: `codontrace`
- Do not drop the Genesis qualifier in docs, PRs, issues, or papers
- `codontrace.genesis` is a module path, not a second product name
- Do not put internal naming-order lists in the README

See [`STYLE.md`](STYLE.md).

## Development setup

```bash
python -m pip install -e ".[dev]"
```

## Required checks

These are the commands that CI runs (see `.github/workflows/ci.yml`). The full
`pytest` run takes a long time; CI runs it on Python 3.11 to 3.14.

```bash
python -m ruff check src tests scripts
python -m mypy --strict --platform linux src
lint-imports --no-cache
python -m pytest
python -m build
python -m twine check dist/*
```

Keep codontrace compact, testable, research-oriented, PyPI-ready, honest about limitations, and free of scope creep.

## Reporting problems and asking questions

- Bugs, feature requests and usage questions go to the
  [issue tracker](https://github.com/Parvaz-Jamei/codontrace-genesis/issues).
  Pick the matching template; a bug report needs the version, the Python
  version and operating system, and the shortest command that shows the
  problem (with the seed, since runs are deterministic).
- Suspected security problems are not reported in public issues. See
  [`SECURITY.md`](SECURITY.md).
- This is a single-maintainer project. Expect a first reply on an issue or
  pull request within about two weeks; there is no guaranteed response time.

## Proposing a change

1. Open an issue first for anything larger than a typo or a small bug fix.
2. Fork, branch from `main`, and keep the change focused.
3. Add or update tests, and run the checks listed under "Required checks".
   The full test suite is long; while iterating, run the tests for the module
   you touched (for example `python -m pytest tests/test_claimgate_cli.py`) and
   leave the full run to CI.
4. Do not change recorded digests, pinned results or claim ceilings as a side
   effect. A change that moves a pinned digest must say so and explain why in
   the pull request.
5. Open the pull request against `main`. CI must be green before it is merged.

## Code of conduct

Participation in this project is governed by the
[Code of Conduct](CODE_OF_CONDUCT.md).
