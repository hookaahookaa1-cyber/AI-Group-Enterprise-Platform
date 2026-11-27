"""Owner-authorized read access to the model research catalogue."""
from .model_catalog import SQLiteModelCandidateCatalog


class ModelCatalogAccessDenied(PermissionError):
    pass


class AuthorizedModelCatalogService:
    """Read-only catalogue facade; approval and activation remain separate controls."""

    def __init__(self, catalog: SQLiteModelCandidateCatalog, request_guard, *, owner_id: str):
        if not isinstance(catalog, SQLiteModelCandidateCatalog) or request_guard is None:
            raise ValueError("model catalogue and request guard are required")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("configured Owner ID is required")
        self.catalog = catalog
        self.request_guard = request_guard
        self.owner_id = owner_id

    def _authorize(self, request):
        with self.request_guard.bind(request) as context:
            actor_id = context.principal.employee_id
            if actor_id != self.owner_id:
                raise ModelCatalogAccessDenied("Only the verified Owner may access model research")
            return actor_id

    def list_current(self, request, *, status=None, limit=100):
        self._authorize(request)
        return self.catalog.list_current(status=status, limit=limit)

    def get_current(self, request, *, candidate_id):
        self._authorize(request)
        return self.catalog.get_current(candidate_id)

    def list_audit(self, request, *, candidate_id, limit=100):
        self._authorize(request)
        return self.catalog.list_audit(candidate_id, limit=limit)
