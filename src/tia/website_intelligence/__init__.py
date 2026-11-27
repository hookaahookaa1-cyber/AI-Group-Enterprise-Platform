"""TIA website intelligence ingestion public interface."""

from .inspection import WebsiteInspectionError, WebsiteInspectionService
from .models import ExtractedWebsiteFact, WebsiteInspectionResult
from .ports import WebsiteInspectionAdapter

__all__ = [
    "ExtractedWebsiteFact", "WebsiteInspectionResult", "WebsiteInspectionAdapter",
    "WebsiteInspectionService", "WebsiteInspectionError",
]