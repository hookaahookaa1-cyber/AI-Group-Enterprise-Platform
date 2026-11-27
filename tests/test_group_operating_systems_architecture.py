"""Architecture guards for modular Group Operating Systems packages."""

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "group_operating_systems"
FORBIDDEN_PROVIDER_ROOTS = {
    "fastapi", "django", "flask", "telegram", "openai", "google",
    "requests", "httpx", "boto3",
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


def test_group_operating_systems_files_remain_small_and_reviewable():
    modules = list(PACKAGE.rglob("*.py"))
    assert modules, "Group Operating Systems package must contain Python modules"
    for path in modules:
        line_count = len(path.read_text(encoding="utf-8").splitlines())
        assert line_count <= 450, (
            f"{path.relative_to(ROOT)} has {line_count} lines; split the responsibility "
            "instead of growing a catch-all module"
        )


def test_domain_and_application_modules_do_not_import_provider_frameworks():
    for path in PACKAGE.rglob("*.py"):
        imports = _imports(path)
        forbidden = {
            item for item in imports
            if item.split(".")[0] in FORBIDDEN_PROVIDER_ROOTS
        }
        assert not forbidden, (
            f"{path.relative_to(ROOT)} imports provider/framework packages: {sorted(forbidden)}"
        )


def test_sqlite_is_confined_to_explicit_repository_adapters():
    for path in PACKAGE.rglob("*.py"):
        if path.name == "sqlite_repository.py":
            continue
        assert "sqlite3" not in _imports(path), (
            f"{path.relative_to(ROOT)} imports sqlite3 outside a repository adapter"
        )


def test_legacy_services_module_is_a_small_compatibility_facade():
    facade = ROOT / "src" / "group_foundation" / "services.py"
    assert len(facade.read_text(encoding="utf-8").splitlines()) <= 40
