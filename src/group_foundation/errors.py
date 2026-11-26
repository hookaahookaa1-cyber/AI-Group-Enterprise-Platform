"""Domain exceptions exposed to application and API layers."""


class FoundationError(Exception):
    """Base exception for foundation-domain failures."""


class DuplicateRecordError(FoundationError):
    pass


class RecordNotFoundError(FoundationError):
    pass


class InvalidRecordError(FoundationError):
    pass


class AccessDeniedError(FoundationError):
    pass
