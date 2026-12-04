"""Guards for reuse rules that AGENTS.md states in prose.

Each guard passes on this tree. A seeded fixture in the same test shows the
violation the guard reports.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DECIDE = ROOT / "packages" / "prime-core" / "praxis_prime" / "decide"
GATEWAY = ROOT / "packages" / "prime-core" / "praxis_prime" / "gateway"
STUB_ROOTS = (ROOT / "packages", ROOT / "apps")
WEIGHT_SUFFIXES = (".onnx", ".tflite", ".ort")
ARCHITECTURE_TODO = "TODO: ARCHITECTURE §"
_URL = re.compile(r"https?://[^\s\"'`<>]+", re.IGNORECASE)
_STUB_LINE = re.compile(r"\bstubs?\b|\bplaceholders?\b", re.IGNORECASE)


def hosted_decision_urls(directory: Path) -> list[str]:
    """URLs under ``directory`` whose host is a TypeSafe or Jev service."""
    if not directory.is_dir():
        return []
    found: list[str] = []
    for path in sorted(directory.rglob("*")):
        if not path.is_file():
            continue
        text = path.read_bytes().decode("utf-8", "replace")
        for match in _URL.findall(text):
            raw = match.rstrip(").,;\"'")
            host = (urlsplit(raw).hostname or "").lower().rstrip(".")
            labels = host.split(".") if host else []
            if any("typesafe" in label for label in labels) or "jev" in labels:
                found.append(f"{path.relative_to(directory)}: {raw}")
    return found


def wake_word_weights(paths: list[str]) -> list[str]:
    """Tracked model weights. openWakeWord's pre-trained files use these suffixes."""
    return [path for path in paths if path.lower().endswith(WEIGHT_SUFFIXES)]


def tracked_paths(root: Path) -> list[str]:
    out = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"])
    return [path for path in out.decode("utf-8").split("\0") if path]


def _import_roots(tree: ast.AST) -> list[tuple[int, str]]:
    roots: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.extend((node.lineno, alias.name.split(".", 1)[0]) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.append((node.lineno, node.module.split(".", 1)[0]))
    return roots


def gateway_third_party_imports(directory: Path) -> list[str]:
    """Imports in ``directory`` that are neither the stdlib nor ``praxis_prime``."""
    allowed = set(sys.stdlib_module_names) | {"praxis_prime"}
    found: list[str] = []
    for path in sorted(directory.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for lineno, name in _import_roots(tree):
            if name not in allowed:
                found.append(f"{path.name}:{lineno}: {name}")
    return found


def stubs_missing_todo(roots: tuple[Path, ...] | list[Path]) -> list[str]:
    """Modules whose opening line calls the file a stub, with no blueprint TODO."""
    missing: list[str] = []
    for root in roots:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            doc = ast.get_docstring(tree) or ""
            first = doc.splitlines()[0] if doc else ""
            if not _STUB_LINE.search(first):
                continue
            if ARCHITECTURE_TODO not in path.read_text(encoding="utf-8"):
                missing.append(str(path))
    return missing


def test_decide_has_no_hosted_typesafe_or_jev_url() -> None:
    assert hosted_decision_urls(DECIDE) == []


def test_seeded_decision_url_is_reported(tmp_path: Path) -> None:
    target = tmp_path / "engine.py"
    target.write_text(
        'DOC = "https://api.typesafe.example/v1"\n'
        'OTHER = "https://jev.ai/decide"\n'
        'FINE = "https://example.com/jev-notes"\n',
        encoding="utf-8",
    )
    found = hosted_decision_urls(tmp_path)
    assert any("typesafe.example" in item for item in found)
    assert any("jev.ai" in item for item in found)
    assert all("example.com" not in item for item in found)


def test_no_wake_word_weights_are_tracked() -> None:
    assert wake_word_weights(tracked_paths(ROOT)) == []


def test_seeded_wake_word_names_are_reported() -> None:
    found = wake_word_weights(
        ["voice/hey_praxis.onnx", "models/wake.tflite", "a/b/model.ORT", "docs/note.md"]
    )
    assert found == ["voice/hey_praxis.onnx", "models/wake.tflite", "a/b/model.ORT"]


def test_gateway_imports_are_stdlib_or_praxis() -> None:
    assert gateway_third_party_imports(GATEWAY) == []


def test_seeded_gateway_import_is_reported(tmp_path: Path) -> None:
    (tmp_path / "extra.py").write_text(
        "import os\n"
        "import httpx\n"
        "from fastapi import FastAPI\n"
        "from praxis_prime.gateway import protocol\n",
        encoding="utf-8",
    )
    found = gateway_third_party_imports(tmp_path)
    assert found == ["extra.py:2: httpx", "extra.py:3: fastapi"]


def test_stub_modules_name_a_blueprint_section() -> None:
    assert stubs_missing_todo(STUB_ROOTS) == []


def test_seeded_stub_without_todo_is_reported(tmp_path: Path) -> None:
    bare = tmp_path / "voice.py"
    named = tmp_path / "desktop.py"
    bare.write_text('"""Voice stub.\n\nNot built.\n"""\n', encoding="utf-8")
    named.write_text(
        '"""Desktop placeholder.\n\nTODO: ARCHITECTURE §30.\n"""\n',
        encoding="utf-8",
    )
    (tmp_path / "notes.py").write_text(
        '"""Notes.\n\nThe swarm is still a stub.\n"""\n',
        encoding="utf-8",
    )
    assert stubs_missing_todo([tmp_path]) == [str(bare)]
