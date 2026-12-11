"""TIA evidence-backed verification public interface."""

from .models import VerificationCheck, VerificationOutcome
from .service import CounterpartyVerificationService, VerificationError
from .repository import VerificationRepository, VerificationRepositoryError, VerificationAlreadyExists
from .sqlite_repository import SQLiteVerificationRepository
from .postgres_repository import VERIFICATION_POSTGRES_MIGRATIONS, PostgreSQLVerificationRepository

__all__ = [
    "VerificationCheck", "VerificationOutcome",
    "CounterpartyVerificationService", "VerificationError",
    "VerificationRepository", "VerificationRepositoryError", "VerificationAlreadyExists",
    "SQLiteVerificationRepository", "PostgreSQLVerificationRepository",
    "VERIFICATION_POSTGRES_MIGRATIONS",
]
