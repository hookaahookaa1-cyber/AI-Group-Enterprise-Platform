"""TIA website intelligence ingestion public interface."""

from .inspection import WebsiteInspectionError, WebsiteInspectionService
from .models import ExtractedWebsiteFact, WebsiteInspectionResult
from .ports import WebsiteInspectionAdapter
from .url_policy import UnsafeWebsiteURLError, WebsiteFetchLimits, validate_public_website_url, validate_redirect_chain

__all__ = [
    "ExtractedWebsiteFact", "WebsiteInspectionResult", "WebsiteInspectionAdapter",
    "WebsiteInspectionService", "WebsiteInspectionError",
    "UnsafeWebsiteURLError", "WebsiteFetchLimits",
    "validate_public_website_url", "validate_redirect_chain",
]