"""Provider-neutral voice command and Owner call authorization contracts.

No media provider, signaling server, transcription vendor or network behavior is
implemented here. These contracts keep voice input and live calls behind
explicit identity, scope and policy boundaries.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class VoiceInputError(ValueError):
    """A voice item cannot be safely interpreted."""


class CallAuthorizationDenied(PermissionError):
    """A call is not allowed by the Owner communication policy."""


class VoiceReviewStatus(StrEnum):
    READY_FOR_OWNER_REVIEW = "ready_for_owner_review"
    NEEDS_CLARIFICATION = "needs_clarification"
    REJECTED = "rejected"


class CallStatus(StrEnum):
    REQUESTED = "requested"
    RINGING = "ringing"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    MISSED = "missed"
    ENDED = "ended"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class VoiceTranscription:
    transcript: str
    language: str
    confidence: float

    def __post_init__(self) -> None:
        if not isinstance(self.transcript, str) or not self.transcript.strip():
            raise VoiceInputError("A non-empty transcript is required")
        if not isinstance(self.language, str) or not self.language.strip():
            raise VoiceInputError("A detected language is required")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not 0 <= self.confidence <= 1:
            raise VoiceInputError("confidence must be between 0 and 1")


class VoiceTranscriptionPort(Protocol):
    def transcribe(self, *, internal_audio_ref: str, language_hint: str | None = None) -> VoiceTranscription:
        """Transcribe quarantined, internally referenced audio; never accept a raw URL."""
        ...


@dataclass(frozen=True, slots=True)
class VoiceAddressingDraft:
    """Semantic extraction result; addressed recipient differs from a mere mention."""

    utterance: str
    addressed_person_name: str | None = None
    mentioned_person_names: tuple[str, ...] = ()
    confidence: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.utterance, str) or not self.utterance.strip():
            raise VoiceInputError("utterance is required")
        if self.addressed_person_name is not None and not self.addressed_person_name.strip():
            raise VoiceInputError("addressed_person_name cannot be blank")
        if any(not isinstance(name, str) or not name.strip() for name in self.mentioned_person_names):
            raise VoiceInputError("mentioned names must be non-empty strings")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not 0 <= self.confidence <= 1:
            raise VoiceInputError("confidence must be between 0 and 1")


class VoiceAddressingInterpreterPort(Protocol):
    def interpret(self, *, transcript: str, language: str) -> VoiceAddressingDraft:
        """Extract intent/addressing only; must not execute tools or issue commands."""
        ...


@dataclass(frozen=True, slots=True)
class DirectoryPerson:
    principal_ref: str
    display_name: str
    aliases: tuple[str, ...] = ()
    active: bool = True

    def __post_init__(self) -> None:
        if not self.principal_ref.strip() or not self.display_name.strip():
            raise ValueError("principal_ref and display_name are required")


class EmployeeDirectoryPort(Protocol):
    def find_people(self, *, name_or_alias: str, business_id: str) -> tuple[DirectoryPerson, ...]:
        """Return active and inactive exact/approved alias matches in the authorized Business."""
        ...


@dataclass(frozen=True, slots=True)
class VoiceCommandReview:
    status: VoiceReviewStatus
    transcript: str
    utterance: str
    addressed_to_ref: str | None
    mentioned_person_refs: tuple[str, ...]
    confidence: float
    requires_owner_confirmation: bool = True
    clarification: str | None = None


class VoiceCommandDraftService:
    """Builds a reviewable draft; it never executes or enqueues the spoken request."""

    def __init__(
        self,
        *,
        transcriber: VoiceTranscriptionPort,
        interpreter: VoiceAddressingInterpreterPort,
        directory: EmployeeDirectoryPort,
        minimum_confidence: float = 0.80,
    ) -> None:
        if not 0 < minimum_confidence <= 1:
            raise ValueError("minimum_confidence must be between 0 and 1")
        self.transcriber = transcriber
        self.interpreter = interpreter
        self.directory = directory
        self.minimum_confidence = minimum_confidence

    def draft(self, *, internal_audio_ref: str, business_id: str, language_hint: str = "ar") -> VoiceCommandReview:
        if not internal_audio_ref.strip() or not business_id.strip():
            raise ValueError("internal_audio_ref and business_id are required")
        transcription = self.transcriber.transcribe(
            internal_audio_ref=internal_audio_ref, language_hint=language_hint
        )
        interpreted = self.interpreter.interpret(
            transcript=transcription.transcript, language=transcription.language
        )
        confidence = min(float(transcription.confidence), float(interpreted.confidence))
        if confidence < self.minimum_confidence:
            return VoiceCommandReview(
                status=VoiceReviewStatus.NEEDS_CLARIFICATION,
                transcript=transcription.transcript,
                utterance=interpreted.utterance,
                addressed_to_ref=None,
                mentioned_person_refs=(),
                confidence=confidence,
                clarification="The voice request was not understood confidently; please repeat or edit it.",
            )

        addressed_ref = None
        if interpreted.addressed_person_name:
            matches = self.directory.find_people(
                name_or_alias=interpreted.addressed_person_name, business_id=business_id
            )
            active = tuple(person for person in matches if person.active)
            if len(active) != 1:
                return VoiceCommandReview(
                    status=VoiceReviewStatus.NEEDS_CLARIFICATION,
                    transcript=transcription.transcript,
                    utterance=interpreted.utterance,
                    addressed_to_ref=None,
                    mentioned_person_refs=(),
                    confidence=confidence,
                    clarification="The addressed person is missing or ambiguous; choose the exact directory entry.",
                )
            addressed_ref = active[0].principal_ref

        mentioned_refs: list[str] = []
        for name in interpreted.mentioned_person_names:
            matches = tuple(
                person for person in self.directory.find_people(
                    name_or_alias=name, business_id=business_id
                ) if person.active
            )
            if len(matches) == 1:
                mentioned_refs.append(matches[0].principal_ref)
            # Ambiguous mentions are deliberately not resolved to a guessed person.

        return VoiceCommandReview(
            status=VoiceReviewStatus.READY_FOR_OWNER_REVIEW,
            transcript=transcription.transcript,
            utterance=interpreted.utterance,
            addressed_to_ref=addressed_ref,
            mentioned_person_refs=tuple(mentioned_refs),
            confidence=confidence,
            requires_owner_confirmation=True,
        )


@dataclass(frozen=True, slots=True)
class CallRequest:
    call_id: str
    initiator_ref: str
    recipient_ref: str
    business_id: str
    requested_at: str
    reason: str

    def __post_init__(self) -> None:
        for field_name in (
            "call_id", "initiator_ref", "recipient_ref", "business_id", "requested_at", "reason",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} is required")
        if self.initiator_ref == self.recipient_ref:
            raise ValueError("A call cannot target the initiating principal")


class OwnerCallPolicy:
    """Owner may call scoped colleagues; only the configured CEO may call the Owner.

    Owner/CEO references are provisioned configuration, never values supplied by
    a client or call request. The initiator reference must come from trusted auth.
    """

    def __init__(self, *, owner_ref: str, ceo_ref: str) -> None:
        if not owner_ref.strip() or not ceo_ref.strip() or owner_ref == ceo_ref:
            raise ValueError("Distinct Owner and CEO principal references are required")
        self.owner_ref = owner_ref
        self.ceo_ref = ceo_ref

    def authorize(self, request: CallRequest, *, recipient_is_active_and_in_scope: bool) -> None:
        if not recipient_is_active_and_in_scope:
            raise CallAuthorizationDenied("The recipient is inactive or outside the authorized Business scope")
        if request.recipient_ref == self.owner_ref:
            if request.initiator_ref != self.ceo_ref:
                raise CallAuthorizationDenied("Only the designated CEO may initiate an incoming call to the Owner")
            return
        if request.initiator_ref == self.owner_ref:
            return
        raise CallAuthorizationDenied("Only the Owner may initiate calls to other internal participants")


class InAppCallSignalingPort(Protocol):
    def invite(self, request: CallRequest) -> str:
        """Create an authenticated in-app call invitation; return a provider-neutral session ref."""
        ...

    def accept(self, *, session_ref: str, principal_ref: str) -> None:
        ...

    def reject(self, *, session_ref: str, principal_ref: str, reason: str | None = None) -> None:
        ...

    def end(self, *, session_ref: str, principal_ref: str) -> None:
        ...


@dataclass(frozen=True, slots=True)
class VoiceIdentityProfile:
    """Stable synthetic voice assignment for one internal principal.

    provider_voice_key is an opaque catalog voice ID, not a person's biometric
    voiceprint or a cloned recording. The same principal keeps the same profile
    across supported languages and sessions.
    """

    principal_ref: str
    provider_voice_key: str
    locale: str
    speaking_style: str = "natural"
    speaking_rate: float = 1.0

    def __post_init__(self) -> None:
        if not self.principal_ref.strip() or not self.provider_voice_key.strip() or not self.locale.strip():
            raise ValueError("principal_ref, provider_voice_key and locale are required")
        if isinstance(self.speaking_rate, bool) or not isinstance(self.speaking_rate, (int, float)) or not 0.75 <= self.speaking_rate <= 1.25:
            raise ValueError("speaking_rate must be between 0.75 and 1.25")
        if not self.speaking_style.strip():
            raise ValueError("speaking_style cannot be blank")


class VoiceIdentityDirectoryPort(Protocol):
    def get_voice_profile(self, *, principal_ref: str) -> VoiceIdentityProfile:
        """Return the approved, stable voice profile for this authenticated principal."""
        ...


class SpeechSynthesisPort(Protocol):
    def synthesize(
        self, *, text: str, voice_profile: VoiceIdentityProfile, language: str
    ) -> bytes:
        """Synthesize speech using an approved catalog voice; never clone a real person's voice."""
        ...
