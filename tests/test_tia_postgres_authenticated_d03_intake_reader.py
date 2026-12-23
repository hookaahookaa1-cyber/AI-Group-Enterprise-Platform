from __future__ import annotations

from types import SimpleNamespace

import pytest

from group_foundation.models import Scope
from tia.agents.postgres_authenticated_d03_intake_reader import (
    AuthenticatedD03IntakeReaderError,
    PostgreSQLAuthenticatedD03TaskProvenanceReader,
)
from tia.research_integration.contracts import ResearchReadOutcome, ResearchReadPage


class _Repository:
    def __init__(self, connection):
        self.connection = connection

    def get_for_business(self, *_args, **_kwargs):
        raise AssertionError("not called")

    def get_for_request(self, *_args, **_kwargs):
        raise AssertionError("not called")

    def get_evidence(self, *_args, **_kwargs):
        raise AssertionError("not called")


class _D03:
    def read_active_project(self, *_args, **_kwargs):
        raise AssertionError("not called")

    def list_project_evidence(self, *_args, **_kwargs):
        raise AssertionError("not called")

    def list_approved_sources(self, *_args, **_kwargs):
        raise AssertionError("not called")


class _Readback:
    def read_and_verify_evidence_objects(self, *_args, **_kwargs):
        raise AssertionError("not called")


def _reader(*, connection=None, project_connection=None):
    connection = connection or object()
    return PostgreSQLAuthenticatedD03TaskProvenanceReader(
        trade_requests=_Repository(connection),
        project_links=_Repository(project_connection or connection),
        tia_evidence=_Repository(connection),
        d03_research=_D03(),
        evidence_readback=_Readback(),
    )


def _page(scope, *, outcome, snapshot="snapshot-1", cursor=None, terminal=False, items=()):
    return ResearchReadPage(
        outcome=outcome,
        scope=scope,
        query_fingerprint="query-1",
        snapshot_ref=snapshot,
        ordering="evidence_id ASC",
        terminal_page=terminal,
        next_cursor=cursor,
        items=items,
    )


def test_tia_request_link_and_evidence_repositories_must_share_exact_connection():
    with pytest.raises(ValueError, match="share one exact PostgreSQL connection"):
        _reader(project_connection=object())


def test_collect_complete_pages_preserves_one_exact_snapshot_and_order():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    calls = []

    def fetch(cursor):
        calls.append(cursor)
        if cursor is None:
            return _page(
                scope, outcome=ResearchReadOutcome.INCOMPLETE,
                cursor="next-page", terminal=False, items=("EVD-1",),
            )
        return _page(
            scope, outcome=ResearchReadOutcome.COMPLETE,
            terminal=True, items=("EVD-2",),
        )

    assert _reader()._collect_complete_pages(fetch, scope=scope) == ("EVD-1", "EVD-2")
    assert calls == [None, "next-page"]


def test_collect_complete_pages_rejects_snapshot_drift():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    pages = iter((
        _page(
            scope, outcome=ResearchReadOutcome.INCOMPLETE,
            snapshot="snapshot-1", cursor="next-page", terminal=False,
        ),
        _page(
            scope, outcome=ResearchReadOutcome.COMPLETE,
            snapshot="snapshot-2", terminal=True,
        ),
    ))

    with pytest.raises(AuthenticatedD03IntakeReaderError, match="changed its exact query or snapshot"):
        _reader()._collect_complete_pages(lambda _cursor: next(pages), scope=scope)


def test_collect_complete_pages_rejects_missing_continuation_for_incomplete_result():
    scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    page = _page(
        scope, outcome=ResearchReadOutcome.INCOMPLETE,
        cursor=None, terminal=False,
    )

    with pytest.raises(AuthenticatedD03IntakeReaderError, match="incomplete without a continuation"):
        _reader()._collect_complete_pages(lambda _cursor: page, scope=scope)
