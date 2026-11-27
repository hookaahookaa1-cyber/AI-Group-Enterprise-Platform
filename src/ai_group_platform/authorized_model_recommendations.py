"""Owner-authorized advisory model recommendations from persisted evidence."""
from .model_recommendations import recommend_models


class ModelRecommendationAccessDenied(PermissionError):
    pass


class AuthorizedModelRecommendationService:
    """Read-only Owner facade; recommendations cannot mutate routes or providers."""

    def __init__(self, catalog, reports, request_guard, *, owner_employee_id: str):
        from .model_catalog import SQLiteModelCandidateCatalog
        from .model_evaluation_store import SQLiteModelEvaluationReportStore
        if not isinstance(catalog, SQLiteModelCandidateCatalog):
            raise ValueError("model candidate catalogue is required")
        if not isinstance(reports, SQLiteModelEvaluationReportStore):
            raise ValueError("model evaluation report store is required")
        if request_guard is None:
            raise ValueError("trusted request guard is required")
        if not isinstance(owner_employee_id, str) or not owner_employee_id.strip():
            raise ValueError("explicit Owner employee ID is required")
        self.catalog = catalog
        self.reports = reports
        self.request_guard = request_guard
        self.owner_employee_id = owner_employee_id

    def get_recommendations(self, request, *, dataset_version: str, policy=None):
        with self.request_guard.bind(request) as context:
            if context.principal.employee_id != self.owner_employee_id:
                raise ModelRecommendationAccessDenied(
                    "Only the verified Owner employee may read model recommendations"
                )
            candidates = self.catalog.list_current(limit=500)
            reports = self.reports.list_reports(dataset_version=dataset_version, limit=200)
            return recommend_models(
                candidates, reports, dataset_version=dataset_version, policy=policy,
            )
