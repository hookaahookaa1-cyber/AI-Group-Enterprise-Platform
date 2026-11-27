"""Static architecture guards for the shared domain foundation.

These tests deliberately check dependency direction rather than prescribing a
large framework or a microservice topology.
"""

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOMAIN_FILES = (
    ROOT / "src" / "group_foundation" / "models.py",
    ROOT / "src" / "group_foundation" / "errors.py",
    ROOT / "src" / "group_foundation" / "correlation.py",
)
FORBIDDEN_DOMAIN_MODULES = {
    "application",
    "repository",
    "sqlite_repository",
    "services",
    "trusted_identity",
    "governance",
    "evidence",
    "filesystem_evidence_store",
}


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                found.add("." * node.level + module)
            else:
                found.add(module)
    return found


def test_domain_modules_do_not_depend_on_application_or_infrastructure():
    for path in DOMAIN_FILES:
        imports = _imports(path)
        forbidden = {
            item for item in imports
            if item.lstrip(".").split(".")[0] in FORBIDDEN_DOMAIN_MODULES
            or item.startswith("..")
            or item.startswith("ai_group_platform")
        }
        assert not forbidden, f"{path.name} has inward dependency violations: {sorted(forbidden)}"


def test_domain_models_remain_provider_and_framework_neutral():
    imports = _imports(DOMAIN_FILES[0])
    forbidden_roots = {
        "fastapi", "django", "flask", "sqlalchemy", "sqlite3",
        "requests", "httpx", "telegram", "openai", "google",
    }
    found = {
        item for item in imports
        if item.split(".")[0] in forbidden_roots
    }
    assert not found, f"Domain models import infrastructure/provider packages: {sorted(found)}"


def test_domain_boundary_files_are_present_and_independently_reviewable():
    for path in DOMAIN_FILES:
        assert path.is_file(), f"Expected domain boundary module is missing: {path}"
        assert path.stat().st_size < 20_000, (
            f"{path.name} is unexpectedly large; split cohesive domain concepts "
            "instead of expanding a catch-all module"
        )
