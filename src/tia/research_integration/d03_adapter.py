"""TIA adapter for the D03 ResearchIntelligenceApplicationService.

This is the only cross-domain adapter. It accepts a D03 application service,
never a D03 repository or database connection, and converts D03-owned records
into TIA reference DTOs without copying source/evidence masters.
"""
from __future__ import annotations

from group_foundation.models import Scope
from group_operating_systems.research.retrieval_policy import (
    SourcePolicyVerificationReceipt,
    SourceRetrievalAuthorizationGrant,
)

from .contracts import (
    D03EvidenceStatus,
    D03SourcePolicyVerificationReceipt,
    ResearchCoverageAssertionReference,
    ResearchEvidenceReference,
    ResearchProjectReference,
    ResearchFindingReference,
    ResearchReadOutcome,
    ResearchReadPage,
    ResearchSourceMetadata,
    ResearchSourceReference,
)
from .source_retrieval_contracts import ApprovedSourceRetrievalMetadata


class D03ResearchAdapterError(RuntimeError):
    """The D03 application service returned a contract-incompatible result."""


class D03ResearchApplicationServiceAdapter:
    def __init__(self, application_service) -> None:
        required = (
            "list_approved_sources", "read_active_project", "list_project_evidence",
            "read_source_retrieval_grant",
        )
        if any(not callable(getattr(application_service, name, None)) for name in required):
            raise TypeError("D03 ResearchIntelligenceApplicationService read surface is required")
        self._service = application_service

    @staticmethod
    def _map_page(page, *, scope: Scope, mapper) -> ResearchReadPage:
        try:
            if page.scope != scope:
                raise D03ResearchAdapterError(
                    "D03 response scope does not match the requested exact scope"
                )
            outcome = ResearchReadOutcome(page.outcome.value)
            if not isinstance(page.items, tuple):
                raise TypeError("D03 page items must be an immutable tuple")
            validated_envelope = ResearchReadPage(
                outcome=outcome,
                scope=page.scope,
                query_fingerprint=page.query_fingerprint,
                snapshot_ref=page.snapshot_ref,
                ordering=page.ordering,
                terminal_page=page.terminal_page,
                next_cursor=page.next_cursor,
                items=(),
            )
            items = tuple(mapper(item) for item in page.items)
            if any(item.scope != scope for item in items):
                raise D03ResearchAdapterError(
                    "D03 record scope does not match the requested exact scope"
                )
            return ResearchReadPage(
                outcome=validated_envelope.outcome,
                scope=validated_envelope.scope,
                query_fingerprint=validated_envelope.query_fingerprint,
                snapshot_ref=validated_envelope.snapshot_ref,
                ordering=validated_envelope.ordering,
                terminal_page=validated_envelope.terminal_page,
                next_cursor=validated_envelope.next_cursor,
                items=items,
            )
        except D03ResearchAdapterError:
            raise
        except (AttributeError, TypeError, ValueError) as exc:
            raise D03ResearchAdapterError(
                "D03 response does not satisfy the agreed read contract"
            ) from exc

    @staticmethod
    def _source(source) -> ResearchSourceMetadata:
        return ResearchSourceMetadata(
            source_id=source.source_id,
            source_version=source.version,
            status=source.status.value,
            scope=source.scope,
            trust_tier=source.trust_tier.value,
            permitted_use=source.permitted_use,
            coverage={},
            metadata_version=f"research-source-v{source.version}",
        )

    @staticmethod
    def _approved_source_retrieval(source) -> ApprovedSourceRetrievalMetadata:
        if source.status.value != "approved":
            raise D03ResearchAdapterError("Only an exact D03 APPROVED source can be read")
        try:
            return ApprovedSourceRetrievalMetadata(
                source_id=source.source_id,
                source_version=source.version,
                scope=source.scope,
                source_locator=source.source_locator,
                retrieval_mode=source.retrieval_mode,
                rate_limit_per_minute=source.rate_limit_per_minute,
                permitted_use=source.permitted_use,
                terms_ref=source.terms_ref,
                license_ref=source.license_ref,
                access_policy_ref=source.access_policy_ref,
                robots_policy_ref=source.robots_policy_ref,
                trust_tier=source.trust_tier.value,
                reviewed_by=source.reviewed_by,
                reviewed_at=source.reviewed_at,
                owner_approval_ref=source.owner_approval_ref,
            )
        except (AttributeError, TypeError, ValueError) as exc:
            raise D03ResearchAdapterError(
                "D03 approved source is missing required retrieval-policy metadata"
            ) from exc

    @staticmethod
    def _coverage_assertion(assertion) -> ResearchCoverageAssertionReference:
        return ResearchCoverageAssertionReference(
            assertion_id=assertion.assertion_id,
            source_id=assertion.source_id,
            source_version=assertion.source_version,
            assertion_version=assertion.assertion_version,
            scope=assertion.scope,
            dimension=assertion.dimension.value,
            coverage_disposition=assertion.coverage_disposition.value,
            claim_label=assertion.claim_label,
            evidence_refs=assertion.evidence_refs,
            freshness_state=assertion.freshness_state.value,
            status=assertion.status.value,
            version=assertion.version,
            canonical_ref=assertion.canonical_ref,
            taxonomy_id=assertion.taxonomy_id,
            taxonomy_version=assertion.taxonomy_version,
            coverage_period_start=assertion.coverage_period_start,
            coverage_period_end=assertion.coverage_period_end,
            limitations=assertion.limitations,
        )

    @staticmethod
    def _project(project) -> ResearchProjectReference:
        return ResearchProjectReference(
            project_id=project.project_id,
            project_version=project.version,
            status=project.status.value,
            scope=project.scope,
        )

    @staticmethod
    def _source_reference(source) -> ResearchSourceReference:
        return ResearchSourceReference(
            source_id=source.source_id,
            source_version=source.version,
            status=source.status.value,
            scope=source.scope,
            source_type=source.source_type.value,
            trust_tier=source.trust_tier.value,
        )

    @staticmethod
    def _finding(finding) -> ResearchFindingReference:
        if finding.status.value != "reviewed":
            raise D03ResearchAdapterError("Only independently REVIEWED D03 findings can cross into TIA")
        return ResearchFindingReference(
            finding_id=finding.finding_id,
            project_id=finding.project_id,
            scope=finding.scope,
            claim=finding.claim,
            claim_type=finding.claim_type,
            evidence_refs=finding.evidence_refs,
            confidence=finding.confidence,
            confidence_rationale=finding.confidence_rationale,
            limitations=finding.limitations,
            prepared_by=finding.prepared_by,
            created_at=finding.created_at,
            reviewed_by=finding.reviewed_by,
            reviewed_at=finding.reviewed_at,
            version=finding.version,
            status=finding.status.value,
        )

    @staticmethod
    def _evidence(evidence) -> ResearchEvidenceReference:
        return ResearchEvidenceReference(
            evidence_id=evidence.evidence_id,
            project_id=evidence.project_id,
            source_id=evidence.source_id,
            version=evidence.version,
            status=D03EvidenceStatus(evidence.status.value),
            scope=evidence.scope,
            source_url=evidence.source_url,
            document_ref=evidence.document_ref,
            content_hash=evidence.content_hash,
            source_version=evidence.source_version,
            publisher=evidence.publisher,
            title=evidence.title,
            published_at=evidence.published_at,
            retrieved_at=evidence.retrieved_at,
            verified_by=getattr(evidence, "verified_by", None),
            verified_at=getattr(evidence, "verified_at", None),
        )

    def list_approved_sources(
        self, trusted_context, *, scope, purpose, correlation_id, cursor=None, page_size=100,
    ) -> ResearchReadPage:
        page = self._service.list_approved_sources(
            trusted_context, scope=scope, purpose=purpose, correlation_id=correlation_id,
            cursor=cursor, page_size=page_size,
        )
        return self._map_page(page, scope=scope, mapper=self._source)

    def read_approved_source(
        self, trusted_context, *, scope, source_id, expected_source_version,
        purpose, correlation_id,
    ) -> ResearchReadPage:
        """Read exact approved D03 source policy metadata; does not authorize retrieval."""
        if (
            isinstance(expected_source_version, bool)
            or not isinstance(expected_source_version, int)
            or expected_source_version < 1
        ):
            raise ValueError("expected_source_version must be a positive integer")
        reader = getattr(self._service, "read_approved_source", None)
        if not callable(reader):
            raise D03ResearchAdapterError("D03 exact approved-source read is not configured")
        page = reader(
            trusted_context, source_id, scope=scope, purpose=purpose,
            correlation_id=correlation_id,
        )
        mapped = self._map_page(
            page, scope=scope, mapper=self._approved_source_retrieval,
        )
        if any(item.source_id != source_id for item in mapped.items):
            raise D03ResearchAdapterError(
                "D03 source record does not belong to the requested source"
            )
        if mapped.outcome is ResearchReadOutcome.COMPLETE and len(mapped.items) != 1:
            raise D03ResearchAdapterError("D03 exact source read must return exactly one source record")
        if mapped.outcome is not ResearchReadOutcome.COMPLETE and mapped.items:
            raise D03ResearchAdapterError("Non-complete D03 exact source read cannot expose source records")
        if any(item.source_version != expected_source_version for item in mapped.items):
            raise D03ResearchAdapterError("D03 approved source version does not match the expected version")
        return mapped

    def list_approved_source_coverage(
        self, trusted_context, *, scope, source_refs, purpose, correlation_id,
        cursor=None, page_size=100,
    ) -> ResearchReadPage:
        reader = getattr(self._service, "list_approved_source_coverage", None)
        if not callable(reader):
            raise D03ResearchAdapterError("D03 coverage-read application service is not configured")
        page = reader(
            trusted_context,
            scope=scope,
            source_refs=source_refs,
            purpose=purpose,
            correlation_id=correlation_id,
            cursor=cursor,
            page_size=page_size,
        )
        mapped = self._map_page(page, scope=scope, mapper=self._coverage_assertion)
        if any(
            (item.source_id, item.source_version) not in source_refs
            for item in mapped.items
        ):
            raise D03ResearchAdapterError(
                "D03 coverage assertion does not match a requested source version"
            )
        return mapped


    def verify_source_policy_for_use(
        self, trusted_context, *, scope, source_id, expected_source_version,
        purpose, correlation_id,
    ) -> D03SourcePolicyVerificationReceipt:
        """Expose only D03's trusted source-policy result through the application boundary."""
        if (
            isinstance(expected_source_version, bool)
            or not isinstance(expected_source_version, int)
            or expected_source_version < 1
        ):
            raise ValueError("expected_source_version must be a positive integer")
        verifier = getattr(self._service, "verify_source_policy_for_use", None)
        if not callable(verifier):
            raise D03ResearchAdapterError("D03 SourcePolicyVerifier application operation is not configured")
        receipt = verifier(
            trusted_context, source_id,
            expected_source_version=expected_source_version,
            scope=scope, purpose=purpose, correlation_id=correlation_id,
        )
        if not isinstance(receipt, SourcePolicyVerificationReceipt):
            raise D03ResearchAdapterError("D03 source policy verifier returned an invalid receipt")
        if (
            receipt.source_id != source_id
            or receipt.source_version != expected_source_version
            or receipt.scope != scope
            or receipt.purpose != purpose
        ):
            raise D03ResearchAdapterError("D03 source policy receipt does not bind the exact requested source use")
        return D03SourcePolicyVerificationReceipt(
            verification_ref=receipt.verification_ref,
            verifier_id=receipt.verifier_id,
            source_id=receipt.source_id,
            source_version=receipt.source_version,
            scope=receipt.scope,
            source_locator=receipt.source_locator,
            permitted_use=receipt.permitted_use,
            retrieval_mode=receipt.retrieval_mode,
            purpose=receipt.purpose,
            terms_ref=receipt.terms_ref,
            license_ref=receipt.license_ref,
            access_policy_ref=receipt.access_policy_ref,
            robots_policy_ref=receipt.robots_policy_ref,
            terms_verification=receipt.terms_verification.value,
            license_verification=receipt.license_verification.value,
            access_verification=receipt.access_verification.value,
            robots_verification=receipt.robots_verification.value,
            terms_evidence_refs=(receipt.terms_evidence_ref,),
            license_evidence_refs=(receipt.license_evidence_ref,),
            access_evidence_refs=(receipt.access_evidence_ref,),
            robots_evidence_refs=(receipt.robots_evidence_ref,),
            verified_at=receipt.verified_at,
            expires_at=receipt.expires_at,
        )

    def read_source_retrieval_grant(
        self, trusted_context, *, grant_id, source_id, source_version,
        scope, purpose, correlation_id,
    ) -> SourceRetrievalAuthorizationGrant | None:
        """Read one persisted grant through D03; never infer it from source approval."""
        reader = getattr(self._service, "read_source_retrieval_grant", None)
        if not callable(reader):
            raise D03ResearchAdapterError("D03 retrieval-grant read operation is not configured")
        grant = reader(
            trusted_context, grant_id, source_id=source_id,
            source_version=source_version, scope=scope, purpose=purpose,
            correlation_id=correlation_id,
        )
        if grant is None:
            return None
        if not isinstance(grant, SourceRetrievalAuthorizationGrant):
            raise D03ResearchAdapterError("D03 retrieval-grant response has an unsupported contract type")
        if (
            grant.grant_id != grant_id or grant.source_id != source_id
            or grant.source_version != source_version or grant.scope != scope
        ):
            raise D03ResearchAdapterError("D03 retrieval grant does not match the exact requested identity and scope")
        return grant

    def read_active_project(
        self, trusted_context, *, scope, purpose, correlation_id, project_id,
    ) -> ResearchReadPage:
        page = self._service.read_active_project(
            trusted_context, project_id, scope=scope, purpose=purpose,
            correlation_id=correlation_id,
        )
        mapped = self._map_page(page, scope=scope, mapper=self._project)
        if any(item.project_id != project_id for item in mapped.items):
            raise D03ResearchAdapterError(
                "D03 project record does not belong to the requested project"
            )
        return mapped

    def list_project_evidence(
        self, trusted_context, *, scope, purpose, correlation_id, project_id,
        cursor=None, page_size=100,
    ) -> ResearchReadPage:
        page = self._service.list_project_evidence(
            trusted_context, project_id=project_id, scope=scope, purpose=purpose,
            correlation_id=correlation_id, cursor=cursor, page_size=page_size,
        )
        mapped = self._map_page(page, scope=scope, mapper=self._evidence)
        if any(item.project_id != project_id for item in mapped.items):
            raise D03ResearchAdapterError(
                "D03 evidence record does not belong to the requested project"
            )
        return mapped

    def list_project_findings(
        self, trusted_context, *, scope, purpose, correlation_id, project_id,
        cursor=None, page_size=100,
    ) -> ResearchReadPage:
        """Read exact-scope reviewed D03 findings; drafts/rejections remain hidden."""
        reader = getattr(self._service, "list_project_findings", None)
        if not callable(reader):
            raise D03ResearchAdapterError("D03 reviewed-finding read operation is not configured")
        page = reader(
            trusted_context, project_id=project_id, scope=scope, purpose=purpose,
            correlation_id=correlation_id, cursor=cursor, page_size=page_size,
        )
        mapped = self._map_page(page, scope=scope, mapper=self._finding)
        if any(item.project_id != project_id for item in mapped.items):
            raise D03ResearchAdapterError(
                "D03 finding record does not belong to the requested project"
            )
        return mapped

    def read_research_source(
        self, trusted_context, *, scope, source_id, purpose, correlation_id,
    ) -> ResearchReadPage:
        """Read exact REVIEWED/APPROVED source identity; does not authorize retrieval."""
        reader = getattr(self._service, "read_research_source", None)
        if not callable(reader):
            raise D03ResearchAdapterError("D03 reviewed-source read operation is not configured")
        page = reader(
            trusted_context, source_id, scope=scope, purpose=purpose,
            correlation_id=correlation_id,
        )
        mapped = self._map_page(page, scope=scope, mapper=self._source_reference)
        if any(item.source_id != source_id for item in mapped.items):
            raise D03ResearchAdapterError(
                "D03 source record does not belong to the requested source"
            )
        if mapped.outcome is ResearchReadOutcome.COMPLETE and len(mapped.items) != 1:
            raise D03ResearchAdapterError("D03 exact source read must return exactly one source record")
        return mapped

