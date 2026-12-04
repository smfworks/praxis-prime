"""AGENTS.md identifier rows stay aligned with the code.

Same idea as ``tests/test_theme_authoring.py``: parse the documented facts
and compare them with the constants the program actually uses.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from praxis_prime.config import default_config_document
from praxis_prime.gateway.protocol import DEFAULT_LISTEN
from praxis_prime.paths import APP_DIRNAME
from praxis_prime.sandbox.bwrap import scrub_env

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "AGENTS.md"
README = ROOT / "README.md"
CREDITS_LINK = "[CREDITS.md](CREDITS.md)"


def identifier_rows(text: str) -> dict[str, str]:
    """Parse the Identifiers table. Values keep their backticks."""
    start = text.index("Identifiers:")
    rows: dict[str, str] = {}
    for line in text[start:].splitlines():
        if not line.startswith("|"):
            if rows:
                break
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 2 or cells[0] in {"Thing", ""} or cells[0].startswith("-"):
            continue
        rows[cells[0]] = cells[1]
    return rows


def _plain(cell: str) -> str:
    return cell.replace("`", "")


def _project() -> dict[str, object]:
    parsed = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = parsed["project"]
    assert isinstance(project, dict)
    return project


def identifier_problems(text: str) -> list[str]:
    """Names of identifier rows that disagree with the code. Empty means aligned."""
    rows = identifier_rows(text)
    project = _project()
    scripts = project["scripts"]
    assert isinstance(scripts, dict)
    gateway = default_config_document()["gateway"]
    assert isinstance(gateway, dict)
    prefix = _plain(rows.get("Env prefix", ""))
    problems: list[str] = []
    if _plain(rows.get("Distribution", "")) != project["name"]:
        problems.append("distribution")
    if _plain(rows.get("Import package", "")) != "praxis_prime":
        problems.append("import")
    if _plain(rows.get("CLI", "")) != "praxis-prime, alias pprime":
        problems.append("cli")
    if _plain(rows.get("Daemon", "")) != "praxis-primed":
        problems.append("daemon")
    if scripts != {
        "praxis-prime": "praxis_prime.cli:main",
        "pprime": "praxis_prime.cli:main",
        "praxis-primed": "praxis_prime.daemon:main",
    }:
        problems.append("scripts")
    expected_config = f"$XDG_CONFIG_HOME/{APP_DIRNAME}/ or ~/.config/{APP_DIRNAME}/"
    if _plain(rows.get("Config", "")) != expected_config:
        problems.append("config")
    documented_port = _plain(rows.get("Loopback port", ""))
    if gateway["listen"] != DEFAULT_LISTEN or documented_port != DEFAULT_LISTEN:
        problems.append("port")
    scrubbed = scrub_env({f"{prefix}TOKEN": "secret", "HOME": "/tmp"})
    if prefix != "PRAXIS_PRIME_" or scrubbed != {"HOME": "/tmp"}:
        problems.append("env")
    return problems


def has_credits_link(text: str) -> bool:
    return CREDITS_LINK in text


def test_agents_identifiers_match_the_code() -> None:
    assert identifier_problems(AGENTS.read_text(encoding="utf-8")) == []
    assert DEFAULT_LISTEN == "127.0.0.1:18790"
    assert APP_DIRNAME == "praxis-prime"


def test_seeded_wrong_port_is_reported() -> None:
    text = AGENTS.read_text(encoding="utf-8").replace("`127.0.0.1:18790`", "`0.0.0.0:80`", 1)
    assert identifier_problems(text) == ["port"]


def test_seeded_wrong_config_dir_is_reported() -> None:
    text = AGENTS.read_text(encoding="utf-8").replace("praxis-prime/", "other-app/", 2)
    assert "config" in identifier_problems(text)


def test_readme_links_credits() -> None:
    assert has_credits_link(README.read_text(encoding="utf-8"))


def test_seeded_readme_without_credits_link() -> None:
    assert not has_credits_link("## Credits\nPeople helped.\n")
