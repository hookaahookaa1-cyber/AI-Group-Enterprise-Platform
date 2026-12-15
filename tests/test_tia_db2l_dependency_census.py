""""Conformance tests for the bounded TIA DB2-L AST census."""
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "tia_db2l_dependency_census.py"
SPEC = importlib.util.spec_from_file_location("tia_db2l_dependency_census", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
CENSUS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CENSUS)


def test_census_finds_connection_consumers_and_transaction_calls(tmp_path):
    source = tmp_path / "src" / "tia" / "agents"
    source.mkdir(parents=True)
    (source / "store.py").write_text(
        "from psycopg import Connection\\n"
        "class Store:\\n"
        "    def __init__(self, connection: Connection):\\n"
        "        self.connection = connection\\n"
        "    def save(self):\\n"
        "        self.connection.execute('SELECT 1')\\n"
        "        self.connection.commit()\\n",
        encoding="utf-8",
    )
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_store.py").write_text(
        "from tia.agents.store import Store\\n"
        "def test_store(connection):\\n"
        "    Store(connection)\\n",
        encoding="utf-8",
    )
    report = CENSUS.build_report(tmp_path)
    record = next(item for item in report["consumers"] if item["path"].endswith("store.py"))
    assert record["postgres_imports"] == ["psycopg"]
    assert record["connection_functions"][0]["parameters"][0]["name"] == "connection"
    assert {item["method"] for item in record["transaction_calls"]} == {"execute", "commit"}


def test_census_maps_runtime_factory_call_sites(tmp_path):
    source = tmp_path / "src" / "tia" / "agents"
    source.mkdir(parents=True)
    (source / "runtime.py").write_text(
        "def build_tia_agent_runtime():\\n    return object()\\n", encoding="utf-8",
    )
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_runtime.py").write_text(
        "from tia.agents.runtime import build_tia_agent_runtime as build_runtime\\n"
        "runtime = build_runtime()\\n", encoding="utf-8",
    )
    sites = CENSUS.build_report(tmp_path)["target_symbol_call_sites"]["build_tia_agent_runtime"]
    assert sites == [{
        "path": "tests/test_runtime.py", "kind": "test",
        "line": 2, "expression": "build_runtime",
        "resolved": "tia.agents.runtime.build_tia_agent_runtime",
    }]


def test_report_is_deterministic_and_explicit_about_limits(tmp_path):
    (tmp_path / "src" / "tia").mkdir(parents=True)
    first = CENSUS.build_report(tmp_path)
    assert first == CENSUS.build_report(tmp_path)
    assert first["analysis"] == "static_ast_repository_bounded"
    assert any("external repositories" in item for item in first["limitations"])


def test_current_repository_census_keeps_runtime_reference_and_production_gap_visible():
    root = Path(__file__).resolve().parents[1]
    report = CENSUS.build_report(root)
    runtime = next(
        item for item in report["consumers"]
        if item["path"] == "src/tia/agents/runtime.py"
    )
    assert "sqlite3" in runtime["sqlite_imports"]
    factory_sites = report["target_symbol_call_sites"].get("build_tia_agent_runtime", [])
    assert factory_sites
    assert all(site["kind"] == "test" for site in factory_sites)
    postgres_task_sites = report["target_symbol_call_sites"].get("PostgreSQLAgentTaskStore", [])
    assert postgres_task_sites
    assert all(site["kind"] == "test" for site in postgres_task_sites)
    assert report["analysis"] == "static_ast_repository_bounded"
"