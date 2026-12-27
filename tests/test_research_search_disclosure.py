from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from group_operating_systems.research.search_disclosure import (
    SEARCH_DISCLOSURE_PURPOSE,
    AuthorizedSearchRequestClassificationResolver,
    SearchDisclosureDisposition,
    SearchRequestDisclosureAuthorization,
    search_request_payload_sha256,
)
from group_operating_systems.research.search_provider import SearchQuery, SearchRequest


NOW = datetime(2026, 12, 27, 5, 0, tzinfo=timezone.utc)


def request():
    return SearchRequest(
        request_id="REQ-SEARCH-DISCLOSURE-1",
        request_version=3,
        plan_digest="plan:sha256:request-plan",
        queries=(SearchQuery(
            query_id="query-1",
            query_text="fresh apples Poland producer registry",
            language="pl",
            country_code="PL",
            country_role="production",
            source_category="producer_packer_exporter",
            country_producer="TIA_REFERENCE_SNAPSHOT",
            language_producer="TIA_REFERENCE_SNAPSHOT",
            country_source_refs=("snapshot:country:PL",),
            language_source_refs=("snapshot:language:pl",),
        ),),
    )


class Reader:
    def __init__(self, authorization=None):
        self.authorization = authorization
        self.calls = []

    def find_current_authorization(self, **identity):
        self.calls.append(identity)
        return self.authorization


class Verifier:
    def __init__(self, valid=True):
        self.valid = valid
        self.calls = []

    def verify_authorization(self, authorization):
        self.calls.append(authorization)
        return self.valid


def authorization(req, **changes):
    values = dict(
        authorization_id="search-disclosure-1",
        authorization_version=1,
        business_id="business-1",
        actor_id="owner-1",
        task_id="task-1",
        request_id=req.request_id,
        request_version=req.request_version,
        plan_digest=req.plan_digest,
        payload_sha256=search_request_payload_sha256(req),
        provider_id="public-search",
        provider_version="2.1",
        service_id="search-api",
        purpose=SEARCH_DISCLOSURE_PURPOSE,
        disposition=SearchDisclosureDisposition.ALLOW,
        effective_classification="public",
        approved_query_ids=("query-1",),
        source_lineage_refs=("trade-request:REQ-SEARCH-DISCLOSURE-1", "reference-snapshot:v3"),
        reviewer_id="owner-1",
        reviewer_authority_ref="foundation:owner-authority:v1",
        approval_ref="owner-approval:search-disclosure:1",
        reviewed_at=(NOW - timedelta(minutes=5)).isoformat(),
        expires_at=(NOW + timedelta(hours=1)).isoformat(),
        record_digest="a" * 64,
        authority_evidence_ref="evidence://search-disclosure:1",
    )
    values.update(changes)
    return SearchRequestDisclosureAuthorization(**values)


def resolver(req, decision=None, *, valid=True):
    reader = Reader(decision if decision is not None else authorization(req))
    verifier = Verifier(valid)
    service = AuthorizedSearchRequestClassificationResolver(
        authorization_reader=reader,
        authority_verifier=verifier,
        clock=lambda: NOW,
    )
    return service, reader, verifier


def resolve(service, req=None, **overrides):
    identity = dict(
        business_id="business-1",
        actor_id="owner-1",
        task_id="task-1",
        provider_id="public-search",
        provider_version="2.1",
        service_id="search-api",
    )
    identity.update(overrides)
    return service.resolve(req or request(), **identity)


def test_exact_current_verified_owner_authorization_resolves_public():
    req = request()
    service, reader, verifier = resolver(req)
    assert resolve(service, req) == "public"
    assert len(reader.calls) == 1
    assert reader.calls[0]["payload_sha256"] == search_request_payload_sha256(req)
    assert reader.calls[0]["provider_id"] == "public-search"
    assert reader.calls[0]["purpose"] == SEARCH_DISCLOSURE_PURPOSE
    assert len(verifier.calls) == 1


def test_missing_authorization_fails_closed():
    req = request()
    service, reader, verifier = resolver(req, decision=None)
    reader.authorization = None
    with pytest.raises(ValueError, match="record is missing"):
        resolve(service, req)
    assert verifier.calls == []


def test_payload_change_invalidates_exact_authorization():
    req = request()
    service, _, verifier = resolver(req)
    changed = replace(req, queries=(replace(req.queries[0], query_text="different public query"),))
    with pytest.raises(ValueError, match="binding mismatch"):
        resolve(service, changed)
    assert verifier.calls == []


def test_query_lineage_change_changes_payload_digest():
    req = request()
    changed = replace(req, queries=(replace(
        req.queries[0], country_source_refs=("snapshot:country:OTHER",),
    ),))
    assert search_request_payload_sha256(req) != search_request_payload_sha256(changed)


def test_provider_destination_must_match_approved_destination():
    req = request()
    service, _, verifier = resolver(req)
    with pytest.raises(ValueError, match="binding mismatch"):
        resolve(service, req, provider_id="another-search-provider")
    assert verifier.calls == []


def test_business_actor_and_task_scope_are_exact():
    req = request()
    service, _, verifier = resolver(req)
    with pytest.raises(ValueError, match="binding mismatch"):
        resolve(service, req, business_id="another-business")
    assert verifier.calls == []


def test_authorization_must_include_every_query_source_lineage_reference():
    req = request()
    decision = authorization(req, source_lineage_refs=("trade-request:REQ-SEARCH-DISCLOSURE-1",))
    service, _, verifier = resolver(req, decision=decision)
    with pytest.raises(ValueError, match="omits query source lineage"):
        resolve(service, req)
    assert verifier.calls == []


def test_signature_and_owner_authority_must_verify():
    req = request()
    service, _, verifier = resolver(req, valid=False)
    with pytest.raises(ValueError, match="Owner authority or evidence integrity"):
        resolve(service, req)
    assert len(verifier.calls) == 1


def test_denied_or_unknown_decision_does_not_resolve_public():
    req = request()
    for disposition in (SearchDisclosureDisposition.DENY, SearchDisclosureDisposition.UNKNOWN):
        service, _, verifier = resolver(req, decision=authorization(req, disposition=disposition))
        with pytest.raises(ValueError, match="does not allow"):
            resolve(service, req)
        assert len(verifier.calls) == 1


def test_expired_authorization_is_rejected():
    req = request()
    decision = authorization(
        req,
        reviewed_at=(NOW - timedelta(hours=2)).isoformat(),
        expires_at=(NOW - timedelta(seconds=1)).isoformat(),
    )
    service, _, verifier = resolver(req, decision=decision)
    with pytest.raises(ValueError, match="not current"):
        resolve(service, req)
    assert len(verifier.calls) == 1


def test_query_set_must_match_approved_query_ids():
    req = request()
    decision = authorization(req, approved_query_ids=("other-query",))
    service, _, verifier = resolver(req, decision=decision)
    with pytest.raises(ValueError, match="binding mismatch"):
        resolve(service, req)
    assert verifier.calls == []


def test_only_effective_public_projection_is_accepted_by_contract():
    req = request()
    with pytest.raises(ValueError, match="effective public projection"):
        authorization(req, effective_classification="business_confidential")


def test_non_utc_or_naive_decision_timestamps_are_rejected():
    req = request()
    with pytest.raises(ValueError, match="UTC"):
        authorization(req, reviewed_at="2026-12-27T05:00:00")
