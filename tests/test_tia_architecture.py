"""Lightweight architecture guards for TIA business modules."""

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "tia"
FORBIDDEN_PROVIDER_ROOTS = {
    "fastapi", "django", "flask", "telegram", "openai", "google",
    "requests", "httpx", "boto3", "playwright",
}


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


def test_tia_modules_are_small_and_reviewable():
    modules = list(PACKAGE.rglob("*.py"))
    assert modules
    for path in modules:
        assert len(path.read_text(encoding="utf-8").splitlines()) <= 450, (
            f"{path.relative_to(ROOT)} is too large for a cohesive module"
        )


def test_tia_domain_modules_do_not_depend_on_external_providers_or_frameworks():
    for path in PACKAGE.rglob("*.py"):
        forbidden = {
            item for item in _imports(path)
            if item.split(".")[0] in FORBIDDEN_PROVIDER_ROOTS
        }
        assert not forbidden, (
            f"{path.relative_to(ROOT)} imports provider/framework packages: {sorted(forbidden)}"
        )


def test_sqlite_is_confined_to_explicit_tia_repository_adapters():
    for path in PACKAGE.rglob("*.py"):
        if path.name.endswith("_repository.py"):
            continue
        assert "sqlite3" not in _imports(path), (
            f"{path.relative_to(ROOT)} imports sqlite3 outside a repository adapter"
        )
