"""Owner-authorized facade for AI model configuration management."""

from tia.agents.model_routing import ModelRoute, ModelTarget
from .model_registry import SQLiteModelConfigurationStore


class ModelConfigurationAccessDenied(PermissionError):
    pass


class AuthorizedModelConfigurationService:
    """Expose configuration management only to the verified Owner principal.

    HTTP/session authentication is delegated to RequestAuthenticationGuard.
    The caller cannot submit an actor ID; it is derived from the trusted context.
    """

    def __init__(self, store: SQLiteModelConfigurationStore, request_guard, *, owner_id: str):
        if not isinstance(store, SQLiteModelConfigurationStore) or request_guard is None:
            raise ValueError("model configuration store and request guard are required")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("configured Owner ID is required")
        self.store = store
        self.request_guard = request_guard
        self.owner_id = owner_id

    def _owner_context(self, request):
        return self.request_guard.bind(request)

    def get_current(self, request, *, scope_id: str):
        with self._owner_context(request) as context:
            actor_id = context.principal.employee_id
            if actor_id != self.owner_id:
                raise ModelConfigurationAccessDenied("Only the verified Owner may manage AI model configuration")
            return self.store.get_current(scope_id)

    def save(self, request, *, scope_id: str, targets: tuple[ModelTarget, ...],
             routes: tuple[ModelRoute, ...], change_reason: str, expected_version: int):
        with self._owner_context(request) as context:
            actor_id = context.principal.employee_id
            if actor_id != self.owner_id:
                raise ModelConfigurationAccessDenied("Only the verified Owner may manage AI model configuration")
            return self.store.save(
                scope_id=scope_id, targets=targets, routes=routes, actor_id=actor_id,
                change_reason=change_reason, expected_version=expected_version,
            )

    def rollback(self, request, *, scope_id: str, to_version: int,
                 change_reason: str, expected_version: int):
        with self._owner_context(request) as context:
            actor_id = context.principal.employee_id
            if actor_id != self.owner_id:
                raise ModelConfigurationAccessDenied("Only the verified Owner may manage AI model configuration")
            return self.store.rollback(
                scope_id=scope_id, to_version=to_version, actor_id=actor_id,
                change_reason=change_reason, expected_version=expected_version,
            )
