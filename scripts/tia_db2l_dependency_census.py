"""Read-only AST census for TIA persistence and transaction dependencies."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Iterable

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOTS = (Path("src/tia"), Path("src/group_foundation"), Path("src/group_operating_systems"))
TEST_ROOTS = (Path("tests"),)
TARGET_SYMBOLS = {
    "build_tia_agent_runtime", "TIAAgentRuntime",
    "build_sqlite_tia_usage_overrun_service",
    "SQLiteAgentTaskStore", "PostgreSQLAgentTaskStore",
    "ToolInvocationLedger", "SQLiteTIAToolInvocationLedger",
    "PostgreSQLTIAToolInvocationLedger", "ModelInvocationLedger",
    "PostgreSQLModelInvocationLedger", "SQLiteModelUsageAuditOutboxRelay",
    "PostgreSQLModelUsageAuditOutboxRelay", "PostgreSQLModelUsageGuard",
    "SQLiteTIAReconciliationStore", "PostgreSQLTIAReconciliationStore",
    "PostgreSQLDiscoveryCandidateToolAdapter",
}
CONNECTION_NAMES = {
    "connection", "conn", "db", "database", "cursor",
    "repository", "store", "ledger", "usage_guard",
}
TRANSACTION_METHODS = {"commit", "rollback", "transaction", "executescript", "execute", "executemany"}


def _name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _name(node.value)
        return f"{parent}.{node.attr}" if parent else node.attr
    return None


def _files(root: Path, roots: Iterable[Path]) -> list[Path]:
    found = []
    for relative in roots:
        directory = root / relative
        if directory.is_dir():
            found.extend(directory.rglob("*.py"))
    return sorted(path for path in found if "__pycache__" not in path.parts)


def _scan(path: Path, root: Path, kind: str) -> dict:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imports, aliases, connection_functions, transaction_calls = set(), {}, [], []
    assignments, symbol_calls = [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
            for alias in node.names:
                aliases[alias.asname or alias.name.split(".")[0]] = alias.name
        elif isinstance(node, ast.ImportFrom):
            module = "." * node.level + (node.module or "")
            imports.add(module)
            for alias in node.names:
                aliases[alias.asname or alias.name] = f"{module}.{alias.name}"
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs)
            params = [
                {"name": arg.arg, "annotation": ast.unparse(arg.annotation) if arg.annotation else None}
                for arg in args if arg.arg in CONNECTION_NAMES
            ]
            if params:
                connection_functions.append({"scope": node.name, "line": node.lineno, "parameters": params})
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in TRANSACTION_METHODS:
                transaction_calls.append({
                    "method": node.func.attr, "receiver": _name(node.func.value), "line": node.lineno,
                })
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            value = node.value
            for target in targets:
                target_name = _name(target)
                if target_name and (
                    target_name.endswith(".connection") or target_name.endswith(".db")
                    or target_name in {"connection", "db"}
                ):
                    assignments.append({
                        "target": target_name, "value": _name(value) if value else None,
                        "line": node.lineno,
                    })
        if isinstance(node, ast.Call):
            called = _name(node.func)
            if called:
                parts = called.split(".")
                resolved = aliases.get(parts[0], parts[0]) + (
                    "." + ".".join(parts[1:]) if len(parts) > 1 else ""
                )
                symbol = resolved.rsplit(".", 1)[-1]
                if symbol in TARGET_SYMBOLS:
                    symbol_calls.append({
                        "symbol": symbol, "expression": called, "resolved": resolved,
                        "line": node.lineno,
                    })
    return {
        "path": path.relative_to(root).as_posix(), "kind": kind,
        "imports": sorted(imports),
        "connection_functions": sorted(connection_functions, key=lambda x: (x["line"], x["scope"])),
        "transaction_calls": sorted(transaction_calls, key=lambda x: (x["line"], x["method"])),
        "connection_assignments": sorted(assignments, key=lambda x: x["line"]),
        "target_symbol_calls": sorted(symbol_calls, key=lambda x: (x["line"], x["symbol"])),
    }


def build_report(root: Path) -> dict:
    root = root.resolve()
    sources, tests = _files(root, SOURCE_ROOTS), _files(root, TEST_ROOTS)
    records = [_scan(path, root, "source") for path in sources]
    records += [_scan(path, root, "test") for path in tests]
    consumers, call_sites = [], {}
    for record in records:
        sqlite_imports = [x for x in record["imports"] if x == "sqlite3" or x.startswith("sqlite3.")]
        postgres_imports = [x for x in record["imports"] if x == "psycopg" or x.startswith("psycopg.")]
        if sqlite_imports or postgres_imports or any(record[key] for key in (
            "connection_functions", "transaction_calls", "connection_assignments", "target_symbol_calls"
        )):
            consumers.append({
                "path": record["path"], "kind": record["kind"],
                "sqlite_imports": sqlite_imports, "postgres_imports": postgres_imports,
                "connection_functions": record["connection_functions"],
                "transaction_calls": record["transaction_calls"],
                "connection_assignments": record["connection_assignments"],
                "target_symbol_calls": record["target_symbol_calls"],
            })
        for call in record["target_symbol_calls"]:
            call_sites.setdefault(call["symbol"], []).append({
                "path": record["path"], "kind": record["kind"],
                "line": call["line"], "expression": call["expression"],
            })
    for sites in call_sites.values():
        sites.sort(key=lambda x: (x["path"], x["line"]))
    return {
        "schema_version": 1, "analysis": "static_ast_repository_bounded",
        "limitations": [
            "Does not resolve reflection, dynamic imports, runtime-generated factories, or external repositories.",
            "Connection-like parameter names and transaction calls are indicators, not proof of shared identity or transaction ownership.",
            "A call-site match does not establish production reachability or runtime activation.",
        ],
        "source_file_count": len(sources), "test_file_count": len(tests),
        "consumer_file_count": len(consumers), "consumers": consumers,
        "target_symbol_call_sites": call_sites,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rendered = json.dumps(build_report(args.root), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
