"""Reproducible static census of Foundation audit constructors and related call paths.

This is source inventory evidence only. It does not prove runtime reachability,
production composition, policy eligibility, transaction semantics or conformance.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any


AUDIT_LIKE_METHODS = {
    "append_audit",
    "record_audit",
    "record_audit_event",
    "record_event",
    "record_research_event",
    "record_security_event",
    "write_audit",
}


def _dotted_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _dotted_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return ""


def _import_maps(tree: ast.Module, path: Path) -> tuple[dict[str, tuple[str, str, bool]], dict[str, str], dict[str, str]]:
    event_aliases: dict[str, tuple[str, str, bool]] = {}
    module_aliases: dict[str, str] = {}
    symbol_aliases: dict[str, str] = {}
    in_foundation_package = "group_foundation" in path.parts

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            foundation_module = module.startswith("group_foundation") or (
                node.level > 0 and in_foundation_package
            )
            for alias in node.names:
                bound = alias.asname or alias.name
                if alias.name != "*":
                    symbol_aliases[bound] = alias.name
                if alias.name.endswith("AuditEvent"):
                    event_aliases[bound] = (module, alias.name, foundation_module and alias.name == "AuditEvent")
                if alias.name == "models" and module == "group_foundation":
                    module_aliases[bound] = "group_foundation.models"
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("group_foundation"):
                    bound = alias.asname or alias.name.split(".")[0]
                    module_aliases[bound] = alias.name if alias.asname else alias.name.split(".")[0]

    if in_foundation_package and any(
        isinstance(node, ast.ClassDef) and node.name == "AuditEvent"
        for node in tree.body
    ):
        event_aliases.setdefault("AuditEvent", ("", "AuditEvent", True))

    return event_aliases, module_aliases, symbol_aliases


def _is_foundation_audit_constructor(
    func: ast.AST,
    event_aliases: dict[str, tuple[str, str, bool]],
    module_aliases: dict[str, str],
) -> tuple[bool, str]:
    if isinstance(func, ast.Name):
        imported = event_aliases.get(func.id)
        if imported and imported[1] == "AuditEvent" and imported[2]:
            return True, f"{imported[0]}.AuditEvent".strip(".")
        return False, ""

    if isinstance(func, ast.Attribute) and func.attr == "AuditEvent":
        dotted = _dotted_name(func)
        if dotted.startswith("group_foundation."):
            return True, dotted
        root = dotted.split(".", 1)[0]
        mapped = module_aliases.get(root, "")
        if mapped.startswith("group_foundation"):
            suffix = dotted[len(root):].lstrip(".")
            return True, f"{mapped}.{suffix}".rstrip(".")
    return False, ""


def _is_non_foundation_audit_constructor(
    func: ast.AST,
    event_aliases: dict[str, tuple[str, str, bool]],
) -> tuple[bool, str, str]:
    if isinstance(func, ast.Name):
        imported = event_aliases.get(func.id)
        if imported and imported[1].endswith("AuditEvent") and not imported[2]:
            return True, imported[1], imported[0]
        return False, "", ""
    if isinstance(func, ast.Attribute) and func.attr.endswith("AuditEvent"):
        return True, func.attr, _dotted_name(func.value)
    return False, "", ""


class _SourceVisitor(ast.NodeVisitor):
    def __init__(
        self,
        *,
        source: str,
        relative_path: str,
        event_aliases: dict[str, tuple[str, str, bool]],
        module_aliases: dict[str, str],
        symbol_aliases: dict[str, str],
    ) -> None:
        self.source = source
        self.relative_path = relative_path
        self.event_aliases = event_aliases
        self.module_aliases = module_aliases
        self.symbol_aliases = symbol_aliases
        self.class_stack: list[str] = []
        self.callable_stack: list[str] = []
        self.callable_line_stack: list[int] = []
        self.foundation_constructors: list[dict[str, Any]] = []
        self.non_foundation_constructors: list[dict[str, Any]] = []
        self.calls: list[dict[str, Any]] = []
        self.require_scope_calls: list[dict[str, Any]] = []
        self.audit_like_calls: list[dict[str, Any]] = []
        self.audit_like_types: list[dict[str, Any]] = []
        self.audit_like_ports: list[dict[str, Any]] = []
        self.class_definitions: list[dict[str, Any]] = []

    def _context(self) -> tuple[str, str]:
        return ".".join(self.class_stack), ".".join(self.class_stack + self.callable_stack)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        class_name = node.name
        self.class_definitions.append({
            "path": self.relative_path,
            "line": node.lineno,
            "class_name": class_name,
            "qualified_name": ".".join(self.class_stack + [class_name]),
        })
        base_names = [_dotted_name(base) or ast.unparse(base) for base in node.bases]
        if "audit" in class_name.lower() or "witness" in class_name.lower():
            declaration = {
                "path": self.relative_path,
                "line": node.lineno,
                "class_name": class_name,
                "bases": base_names,
            }
            self.audit_like_types.append(declaration)
            if (
                class_name.endswith(("Sink", "Port"))
                or any(base.rsplit(".", 1)[-1] == "Protocol" for base in base_names)
            ):
                self.audit_like_ports.append(declaration)
        self.class_stack.append(node.name)
        self.generic_visit(node)
        self.class_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.callable_stack.append(node.name)
        self.callable_line_stack.append(node.lineno)
        self.generic_visit(node)
        self.callable_line_stack.pop()
        self.callable_stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.callable_stack.append(node.name)
        self.callable_line_stack.append(node.lineno)
        self.generic_visit(node)
        self.callable_line_stack.pop()
        self.callable_stack.pop()

    def visit_Call(self, node: ast.Call) -> None:
        class_path, callable_path = self._context()
        call_name = _dotted_name(node.func)
        leaf = call_name.rsplit(".", 1)[-1]
        resolved_leaf = self.symbol_aliases.get(leaf, leaf) if isinstance(node.func, ast.Name) else leaf

        if isinstance(node.func, ast.Attribute) and node.func.attr == "require_scope":
            receiver = _dotted_name(node.func.value)
            if self.relative_path in {
                "group_foundation/application.py",
                "ai_group_platform/foundation_context.py",
                "group_operating_systems/tools/foundation_context.py",
            }:
                classification = "direct_foundation_access"
            elif (
                self.relative_path == "group_operating_systems/tools/broker.py"
                and class_path.endswith("GroupToolBroker")
            ):
                classification = "group_tool_broker_adapter"
            else:
                classification = "injected_authorizer_port"
            self.require_scope_calls.append({
                "path": self.relative_path,
                "line": node.lineno,
                "receiver": receiver,
                "classification": classification,
                "enclosing_class": class_path,
                "enclosing_callable": callable_path,
                "positional_arguments": [
                    ast.get_source_segment(self.source, arg) or ast.unparse(arg)
                    for arg in node.args
                ],
                "keyword_arguments": {
                    keyword.arg: ast.get_source_segment(self.source, keyword.value) or ast.unparse(keyword.value)
                    for keyword in node.keywords
                    if keyword.arg is not None
                },
            })

        is_foundation, resolved_name = _is_foundation_audit_constructor(
            node.func, self.event_aliases, self.module_aliases,
        )
        is_other = False
        if is_foundation:
            keywords = {
                keyword.arg: ast.get_source_segment(self.source, keyword.value) or ""
                for keyword in node.keywords
                if keyword.arg is not None
            }
            self.foundation_constructors.append({
                "path": self.relative_path,
                "line": node.lineno,
                "constructor": resolved_name,
                "enclosing_class": class_path,
                "enclosing_callable": callable_path,
                "enclosing_callable_line": self.callable_line_stack[-1] if self.callable_line_stack else None,
                "keyword_expressions": keywords,
            })
        else:
            is_other, other_name, import_module = _is_non_foundation_audit_constructor(
                node.func, self.event_aliases,
            )
            if is_other:
                self.non_foundation_constructors.append({
                    "path": self.relative_path,
                    "line": node.lineno,
                    "constructor": other_name,
                    "import_module": import_module,
                    "enclosing_class": class_path,
                    "enclosing_callable": callable_path,
                })

        if call_name:
            call_record = {
                "path": self.relative_path,
                "line": node.lineno,
                "call": call_name,
                "leaf": leaf,
                "resolved_leaf": resolved_leaf,
                "enclosing_class": class_path,
                "enclosing_callable": callable_path,
            }
            self.calls.append(call_record)
            if not is_foundation and not is_other and (
                "audit" in call_name.lower() or leaf in AUDIT_LIKE_METHODS
            ):
                self.audit_like_calls.append(call_record)

        self.generic_visit(node)


def build_census(
    root: str | Path,
    *,
    reference_roots: list[str | Path] | None = None,
) -> dict[str, Any]:
    source_root = Path(root).resolve()
    if not source_root.exists() or not source_root.is_dir():
        raise ValueError("source root must be an existing directory")

    files = sorted(source_root.rglob("*.py"))
    foundation: list[dict[str, Any]] = []
    non_foundation: list[dict[str, Any]] = []
    all_calls: list[dict[str, Any]] = []
    audit_like_calls: list[dict[str, Any]] = []
    audit_like_types: list[dict[str, Any]] = []
    audit_like_ports: list[dict[str, Any]] = []
    require_scope_calls: list[dict[str, Any]] = []
    parse_errors: list[dict[str, Any]] = []
    class_definitions: list[dict[str, Any]] = []
    helper_contexts: dict[tuple[str, str, str], dict[str, Any]] = {}

    for path in files:
        relative = path.relative_to(source_root).as_posix()
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=relative, type_comments=True)
        except (OSError, UnicodeError, SyntaxError) as exc:
            parse_errors.append({
                "path": relative,
                "error": type(exc).__name__,
                "line": getattr(exc, "lineno", None),
                "message": str(exc),
            })
            continue

        event_aliases, module_aliases, symbol_aliases = _import_maps(tree, path)
        visitor = _SourceVisitor(
            source=source,
            relative_path=relative,
            event_aliases=event_aliases,
            module_aliases=module_aliases,
            symbol_aliases=symbol_aliases,
        )
        visitor.visit(tree)
        foundation.extend(visitor.foundation_constructors)
        non_foundation.extend(visitor.non_foundation_constructors)
        all_calls.extend(visitor.calls)
        audit_like_calls.extend(visitor.audit_like_calls)
        audit_like_types.extend(visitor.audit_like_types)
        audit_like_ports.extend(visitor.audit_like_ports)
        require_scope_calls.extend(visitor.require_scope_calls)

        for constructor in visitor.foundation_constructors:
            callable_path = constructor["enclosing_callable"]
            if not callable_path:
                continue
            class_path = constructor["enclosing_class"]
            helper_name = callable_path.rsplit(".", 1)[-1]
            key = (relative, class_path, helper_name)
            helper_contexts[key] = {
                "path": relative,
                "line": constructor["enclosing_callable_line"] or constructor["line"],
                "enclosing_class": class_path,
                "helper": helper_name,
                "qualified_callable": callable_path,
            }


    target_class_names = {
        item["enclosing_class"].split(".")[-1]
        for item in require_scope_calls
        if item["enclosing_class"]
    }
    constructor_call_candidates: list[dict[str, Any]] = []

    def collect_constructor_candidates(calls: list[dict[str, Any]], caller_root: str) -> None:
        for call in calls:
            target_class = call["leaf"]
            target_class = call.get("resolved_leaf", target_class)
            if target_class not in target_class_names:
                continue
            constructor_call_candidates.append({
                "target_class": target_class,
                "caller_root": caller_root,
                "caller_path": call["path"],
                "caller_line": call["line"],
                "call": call["call"],
                "enclosing_class": call["enclosing_class"],
                "enclosing_callable": call["enclosing_callable"],
            })

    collect_constructor_candidates(all_calls, "source")
    reference_files_scanned = 0
    reference_parse_errors: list[dict[str, Any]] = []
    reference_calls_all: list[dict[str, Any]] = []
    for reference_root_value in reference_roots or []:
        reference_root = Path(reference_root_value).resolve()
        if not reference_root.exists() or not reference_root.is_dir():
            raise ValueError("each reference root must be an existing directory")
        for reference_path in sorted(reference_root.rglob("*.py")):
            reference_files_scanned += 1
            relative = f"{reference_root.name}/{reference_path.relative_to(reference_root).as_posix()}"
            try:
                source = reference_path.read_text(encoding="utf-8")
                tree = ast.parse(source, filename=relative, type_comments=True)
            except (OSError, UnicodeError, SyntaxError) as exc:
                reference_parse_errors.append({
                    "path": relative,
                    "error": type(exc).__name__,
                    "line": getattr(exc, "lineno", None),
                    "message": str(exc),
                })
                continue
            event_aliases, module_aliases, symbol_aliases = _import_maps(tree, reference_path)
            visitor = _SourceVisitor(
                source=source,
                relative_path=relative,
                event_aliases=event_aliases,
                module_aliases=module_aliases,
                symbol_aliases=symbol_aliases,
            )
            visitor.visit(tree)
            reference_calls_all.extend(visitor.calls)
            collect_constructor_candidates(visitor.calls, reference_root.name)

    constructor_call_candidates.sort(key=lambda item: (
        item["target_class"], item["caller_root"], item["caller_path"],
        item["caller_line"], item["call"],
    ))
    source_constructor_classes = sorted({
        item["target_class"] for item in constructor_call_candidates
        if item["caller_root"] == "source"
    })
    reference_constructor_classes = sorted({
        item["target_class"] for item in constructor_call_candidates
        if item["caller_root"] != "source"
    })
    all_constructed_classes = set(source_constructor_classes) | set(reference_constructor_classes)
    constructor_classes_without_direct_callers = sorted(target_class_names - all_constructed_classes)

    source_factory_names = sorted({
        item["enclosing_callable"]
        for item in constructor_call_candidates
        if item["caller_root"] == "source" and not item["enclosing_class"]
    })
    factory_call_candidates: list[dict[str, Any]] = []

    def collect_factory_candidates(calls: list[dict[str, Any]], caller_root: str) -> None:
        for call in calls:
            resolved_factory = call.get("resolved_leaf", call["leaf"])
            if resolved_factory not in source_factory_names:
                continue
            factory_call_candidates.append({
                "factory_name": resolved_factory,
                "caller_root": caller_root,
                "caller_path": call["path"],
                "caller_line": call["line"],
                "call": call["call"],
                "enclosing_class": call["enclosing_class"],
                "enclosing_callable": call["enclosing_callable"],
            })

    collect_factory_candidates(all_calls, "source")
    for reference_root_value in reference_roots or []:
        reference_root = Path(reference_root_value).resolve()
        # Calls were already collected above; use their root label from the path prefix.
        root_label = reference_root.name
        collect_factory_candidates(
            [item for item in reference_calls_all if item["path"].startswith(f"{root_label}/")],
            root_label,
        )
    factory_call_candidates.sort(key=lambda item: (
        item["factory_name"], item["caller_root"], item["caller_path"],
        item["caller_line"], item["call"],
    ))
    source_factory_callers = sorted({
        item["factory_name"] for item in factory_call_candidates
        if item["caller_root"] == "source"
    })
    reference_factory_callers = sorted({
        item["factory_name"] for item in factory_call_candidates
        if item["caller_root"] != "source"
    })
    source_factories_without_source_callers = sorted(
        set(source_factory_names) - set(source_factory_callers)
    )
    classes_without_source_constructor_candidates = sorted(
        target_class_names - set(source_constructor_classes)
    )

    target_class_definitions = sorted(
        (item for item in class_definitions if item["class_name"] in target_class_names),
        key=lambda item: (item["path"], item["line"], item["qualified_name"]),
    )

    helper_definitions = sorted(
        helper_contexts.values(),
        key=lambda item: (item["path"], item["line"], item["qualified_callable"]),
    )
    helper_callers: list[dict[str, Any]] = []
    for helper in helper_definitions:
        for call in all_calls:
            if call.get("resolved_leaf", call["leaf"]) != helper["helper"]:
                continue
            if helper["enclosing_class"]:
                if call["enclosing_class"] != helper["enclosing_class"]:
                    continue
                if not call["call"].startswith(("self.", "cls.")):
                    continue
                confidence = "same_class_receiver_name_candidate"
            else:
                if call["path"] != helper["path"] or call["call"] != helper["helper"]:
                    continue
                confidence = "same_module_function_name_candidate"
            helper_callers.append({
                "helper_path": helper["path"],
                "helper_line": helper["line"],
                "helper_callable": helper["qualified_callable"],
                "caller_path": call["path"],
                "caller_line": call["line"],
                "caller_callable": call["enclosing_callable"],
                "call": call["call"],
                "match_basis": confidence,
            })

    sort_key = lambda item: (item.get("path", ""), item.get("line") or 0, item.get("call", ""))
    foundation.sort(key=sort_key)
    non_foundation.sort(key=sort_key)
    audit_like_calls.sort(key=sort_key)
    audit_like_types.sort(key=sort_key)
    audit_like_ports.sort(key=sort_key)
    require_scope_calls.sort(key=lambda item: (item["path"], item["line"], item["receiver"]))
    require_scope_classification_counts: dict[str, int] = {}
    for item in require_scope_calls:
        classification = item["classification"]
        require_scope_classification_counts[classification] = require_scope_classification_counts.get(classification, 0) + 1
    helper_callers.sort(key=lambda item: (
        item["helper_path"], item["helper_line"], item["caller_path"],
        item["caller_line"], item["call"],
    ))
    parse_errors.sort(key=lambda item: (item["path"], item["line"] or 0))

    return {
        "schema_version": 6,
        "source_root": Path(root).as_posix(),
        "files_scanned": len(files),
        "parse_error_count": len(parse_errors),
        "foundation_constructor_count": len(foundation),
        "foundation_constructors": foundation,
        "constructor_callable_count": len(helper_definitions),
        "constructor_callables": helper_definitions,
        "constructor_callable_caller_candidate_count": len(helper_callers),
        "constructor_callable_caller_candidates": helper_callers,
        "non_foundation_audit_event_constructor_count": len(non_foundation),
        "non_foundation_audit_event_constructors": non_foundation,
        "audit_like_call_candidate_count": len(audit_like_calls),
        "audit_like_call_candidates": audit_like_calls,
        "audit_like_type_declaration_count": len(audit_like_types),
        "audit_like_type_declarations": audit_like_types,
        "audit_like_port_declaration_count": len(audit_like_ports),
        "audit_like_port_declarations": audit_like_ports,
        "require_scope_call_count": len(require_scope_calls),
        "require_scope_caller_file_count": len({item["path"] for item in require_scope_calls}),
        "require_scope_classification_counts": require_scope_classification_counts,
        "require_scope_calls": require_scope_calls,
        "require_scope_target_class_count": len(target_class_names),
        "require_scope_target_class_definitions": target_class_definitions,
        "require_scope_constructor_call_candidate_count": len(constructor_call_candidates),
        "require_scope_constructor_call_candidates": constructor_call_candidates,
        "require_scope_classes_with_source_constructor_candidates": source_constructor_classes,
        "require_scope_classes_with_reference_constructor_candidates": reference_constructor_classes,
        "require_scope_classes_without_direct_constructor_candidates": constructor_classes_without_direct_callers,
        "require_scope_classes_without_source_constructor_candidates": classes_without_source_constructor_candidates,
        "require_scope_source_factory_names": source_factory_names,
        "require_scope_factory_call_candidate_count": len(factory_call_candidates),
        "require_scope_factory_call_candidates": factory_call_candidates,
        "require_scope_source_factories_with_source_callers": source_factory_callers,
        "require_scope_source_factories_with_reference_callers": reference_factory_callers,
        "require_scope_source_factories_without_source_callers": source_factories_without_source_callers,
        "reference_files_scanned": reference_files_scanned,
        "reference_parse_error_count": len(reference_parse_errors),
        "reference_parse_errors": reference_parse_errors,
        "parse_errors": parse_errors,
        "limitations": [
            "Static AST inventory does not prove runtime reachability or production composition.",
            "Helper fan-in is a candidate map; dynamic dispatch, decorators, aliases and indirect calls may remain unresolved.",
            "Constructor field expressions are source text, not evaluated runtime values.",
            "This report does not assign D05 policy eligibility, D02 conformance, witness status or transaction/acknowledgement proof.",
            "Non-Foundation audit models and ports are reported separately and are not included in the Foundation constructor count.",
            "require_scope callsites are static syntax records; classification is based on source path and receiver shape, not evaluated runtime binding.",
            "The require_scope census does not prove active permission catalogue membership, grants, session validity, runtime reachability or durable denial evidence.",
            "Constructor and factory call candidates resolve direct names and from-import symbol aliases; local assignment aliases, reflection, decorators and dynamic dispatch may remain unresolved.",
            "Module-qualified constructor calls are matched by their class leaf; this is a candidate match, not a resolved import or runtime binding.",
            "A source-root constructor candidate is not proof that the containing factory is itself reachable from a production entrypoint.",
        ],
    }


def compare_constructor_candidate_sets(
    base_report: dict[str, Any],
    head_report: dict[str, Any],
) -> dict[str, Any]:
    """Return a stable multiset delta for require_scope constructor candidates.

    Source line numbers are reported but excluded from identity so unrelated
    edits above a call do not create false additions/removals. Multiplicity is
    preserved, so two calls in the same callable remain two candidates.
    """
    fields = (
        "target_class",
        "caller_root",
        "caller_path",
        "call",
        "enclosing_class",
        "enclosing_callable",
    )

    def grouped(report: dict[str, Any]) -> dict[tuple[str, ...], list[dict[str, Any]]]:
        candidates = report.get("require_scope_constructor_call_candidates")
        if not isinstance(candidates, list):
            raise ValueError("report is missing require_scope_constructor_call_candidates")
        result: dict[tuple[str, ...], list[dict[str, Any]]] = {}
        for candidate in candidates:
            if not isinstance(candidate, dict):
                raise ValueError("constructor candidate entries must be objects")
            identity = tuple(str(candidate.get(field, "")) for field in fields)
            result.setdefault(identity, []).append(candidate)
        for entries in result.values():
            entries.sort(key=lambda item: (item.get("caller_line", 0), json.dumps(item, sort_keys=True)))
        return result

    base_groups = grouped(base_report)
    head_groups = grouped(head_report)
    added: list[dict[str, Any]] = []
    removed: list[dict[str, Any]] = []
    for identity in sorted(set(base_groups) | set(head_groups)):
        base_entries = base_groups.get(identity, [])
        head_entries = head_groups.get(identity, [])
        if len(head_entries) > len(base_entries):
            added.extend(head_entries[len(base_entries):])
        elif len(base_entries) > len(head_entries):
            removed.extend(base_entries[len(head_entries):])

    order = lambda item: (
        item.get("caller_root", ""),
        item.get("caller_path", ""),
        item.get("caller_line", 0),
        item.get("target_class", ""),
        item.get("call", ""),
    )
    added.sort(key=order)
    removed.sort(key=order)
    base_count = sum(len(items) for items in base_groups.values())
    head_count = sum(len(items) for items in head_groups.values())
    return {
        "base_candidate_count": base_count,
        "head_candidate_count": head_count,
        "added_count": len(added),
        "removed_count": len(removed),
        "net_delta": head_count - base_count,
        "identity_fields": list(fields),
        "line_number_is_identity": False,
        "added": added,
        "removed": removed,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="src", help="Python source root to scan (default: src)")
    parser.add_argument("--output", help="Optional JSON output path; stdout is used when omitted")
    parser.add_argument("--compare-report", help="Optional JSON census report from the PR base revision")
    parser.add_argument(
        "--reference-root", action="append", default=[],
        help="Additional Python root to scan for direct constructor-call candidates (repeatable)",
    )
    args = parser.parse_args(argv)

    report = build_census(args.root, reference_roots=args.reference_root)
    if args.compare_report:
        base_report = json.loads(Path(args.compare_report).read_text(encoding="utf-8"))
        report["candidate_delta"] = compare_constructor_candidate_sets(base_report, report)
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 1 if report["parse_error_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
