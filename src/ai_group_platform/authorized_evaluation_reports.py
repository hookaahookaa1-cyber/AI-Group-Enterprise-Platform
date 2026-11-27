"""Verified-Owner read access to archived model evaluation reports."""
from .model_evaluation_store import SQLiteModelEvaluationReportStore


class EvaluationReportAccessDenied(PermissionError):
    pass


class AuthorizedEvaluationReportService:
    def __init__(self, store: SQLiteModelEvaluationReportStore, request_guard, *, owner_id: str):
        if not isinstance(store, SQLiteModelEvaluationReportStore) or request_guard is None:
            raise ValueError("evaluation report store and request guard are required")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("configured Owner ID is required")
        self.store, self.request_guard, self.owner_id = store, request_guard, owner_id

    def list_reports(self, request, *, provider_id=None, model_id=None, dataset_version=None, limit=50):
        with self.request_guard.bind(request) as context:
            if context.principal.employee_id != self.owner_id:
                raise EvaluationReportAccessDenied("Only the verified Owner may access evaluation reports")
        return self.store.list_reports(
            provider_id=provider_id, model_id=model_id,
            dataset_version=dataset_version, limit=limit,
        )
