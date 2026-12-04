# Contributing to Praxis Prime

Thanks for looking. Feature work should follow [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [AGENTS.md](AGENTS.md). Usage for the agent loop is in [docs/USAGE.md](docs/USAGE.md).

## Setup

Python 3.12 or newer.

```bash
git clone https://github.com/smfworks/praxis-prime.git
cd praxis-prime
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

With [uv](https://docs.astral.sh/uv/):

```bash
uv venv
uv pip install -e ".[dev]"
```

## Pull requests

Use the pull request template. Say which blueprint section you are implementing. Keep the change focused.

Required checks on the default branch are `ruff and pytest (3.12)`, `ruff and pytest (3.13)`, `ruff and pytest (3.14)`, `spa build and browser smoke`, `deb package build and install smoke`, `attribution`, and `GitGuardian Security Checks`. Dials, secrets, vendored code, and the `prime` command name are covered in [AGENTS.md](AGENTS.md).

The daemon must not bind a public address. The default listen address is `127.0.0.1:18790`.

## Code of conduct

This project uses the [Contributor Covenant](CODE_OF_CONDUCT.md).

## Security

See [SECURITY.md](SECURITY.md). Please report vulnerabilities privately.
