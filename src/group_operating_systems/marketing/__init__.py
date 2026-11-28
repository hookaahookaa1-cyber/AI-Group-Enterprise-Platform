"""Marketing & Communications reference operating system."""
from .models import (
    BrandProfile,MarketingStatus,ProductMarketingBrief,CreativeAssetRecord,
    AssetRightsStatus,CampaignPlan,CampaignChannel,MarketplaceListing,ListingStatus,
    CampaignPerformanceSnapshot,MarketingLeadRecord,LeadStatus,
)
from .repository import SQLiteMarketingRepository,MarketingRecordConflict,MarketingRecordNotFound
from .service import MarketingApplicationService,MarketingServiceError

__all__=[
    "BrandProfile","MarketingStatus","ProductMarketingBrief","CreativeAssetRecord",
    "AssetRightsStatus","CampaignPlan","CampaignChannel","MarketplaceListing","ListingStatus",
    "CampaignPerformanceSnapshot","MarketingLeadRecord","LeadStatus","SQLiteMarketingRepository",
    "MarketingRecordConflict","MarketingRecordNotFound","MarketingApplicationService","MarketingServiceError",
]
