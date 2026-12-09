"""Mobile-first executive command and dashboard contracts."""

from .dashboard import MobileDashboardBuilder
from .contracts import CommandResult, CommandSource, CommandStatus, MobileCommand, MobileDashboardSnapshot
from .telegram_adapter import TelegramIncomingMessage, TelegramNormalizationError, TelegramUpdateAdapter
from .telegram_gateway import (
    TelegramCommandAuthorizationPort, TelegramCommandDenied, TelegramDocumentIntakePort,
    TelegramDuplicateUpdate, TelegramInboundUpdate, TelegramOwnerCommandGateway,
    TelegramPairingDenied, TelegramPairingPort, TelegramPrincipal, TelegramWebhookAuthenticator,
    TelegramWebhookDenied,
)

__all__ = [
    "CommandResult", "CommandSource", "CommandStatus", "MobileCommand",
    "MobileDashboardBuilder", "MobileDashboardSnapshot", "TelegramIncomingMessage",
    "TelegramNormalizationError", "TelegramUpdateAdapter", "TelegramCommandAuthorizationPort",
    "TelegramCommandDenied", "TelegramDocumentIntakePort", "TelegramDuplicateUpdate",
    "TelegramInboundUpdate", "TelegramOwnerCommandGateway", "TelegramPairingDenied",
    "TelegramPairingPort", "TelegramPrincipal", "TelegramWebhookAuthenticator",
    "TelegramWebhookDenied",
]

from .voice_and_calls import (
    CallAuthorizationDenied, CallRequest, CallStatus, DirectoryPerson,
    EmployeeDirectoryPort, InAppCallSignalingPort, OwnerCallPolicy,
    VoiceAddressingDraft, VoiceAddressingInterpreterPort, VoiceCommandDraftService,
    VoiceCommandReview, VoiceInputError, VoiceReviewStatus, VoiceTranscription,
    VoiceTranscriptionPort,
)

__all__ += [
    "CallAuthorizationDenied", "CallRequest", "CallStatus", "DirectoryPerson",
    "EmployeeDirectoryPort", "InAppCallSignalingPort", "OwnerCallPolicy",
    "VoiceAddressingDraft", "VoiceAddressingInterpreterPort", "VoiceCommandDraftService",
    "VoiceCommandReview", "VoiceInputError", "VoiceReviewStatus", "VoiceTranscription",
    "VoiceTranscriptionPort",
]

from .voice_and_calls import (
    SpeechSynthesisPort, VoiceIdentityDirectoryPort, VoiceIdentityProfile,
)

__all__ += [
    "SpeechSynthesisPort", "VoiceIdentityDirectoryPort", "VoiceIdentityProfile",
]

from .telegram_owner_messages import (
    OWNER_MESSAGE_EVENT_TYPE,
    TelegramDuplicateOwnerMessage,
    TelegramOwnerMessageAuthorizationPort,
    TelegramOwnerMessageDenied,
    TelegramOwnerMessageGateway,
    TelegramOwnerMessageIntent,
    TelegramOwnerMessageUpdate,
    TelegramVoiceNoteIntakePort,
    telegram_owner_message_event_contract,
)

__all__ += [
    "OWNER_MESSAGE_EVENT_TYPE",
    "TelegramDuplicateOwnerMessage",
    "TelegramOwnerMessageAuthorizationPort",
    "TelegramOwnerMessageDenied",
    "TelegramOwnerMessageGateway",
    "TelegramOwnerMessageIntent",
    "TelegramOwnerMessageUpdate",
    "TelegramVoiceNoteIntakePort",
    "telegram_owner_message_event_contract",
]
