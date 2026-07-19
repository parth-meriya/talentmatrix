import logging
from sqlalchemy.orm import Session
from app.models.business import Business
from app.models.audit import AuditReport
from app.services.ai_service import get_ai_service
from app.schemas.audit import AuditReportOut
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Pydantic schemas for structured Gemini calls
class PageItem(BaseModel):
    name: str
    description: str
    priority: str  # High, Medium, Low

class WebsiteRec(BaseModel):
    pages: list[PageItem]

class FeatureItem(BaseModel):
    name: str
    description: str
    type: str

class SuggestedFeatures(BaseModel):
    features: list[FeatureItem]

class SEOStrategy(BaseModel):
    keywords: list[str]
    meta_titles: Dict[str, str] = Field(description="Map of page names to recommended meta titles")
    meta_descriptions: Dict[str, str] = Field(description="Map of page names to recommended meta descriptions")
    schema_suggestions: list[str]
    content_strategy: list[str]

class BrandingSuggestions(BaseModel):
    color_palette: Dict[str, str] = Field(description="Keys like primary, secondary, accent, background and hex values")
    typography: Dict[str, str] = Field(description="Keys like headers, body and font names")
    visual_style: str
    cta_placement: str

class SectionItem(BaseModel):
    name: str
    components: list[str]

class PageBlueprint(BaseModel):
    sections: list[SectionItem]

class WebsiteBlueprint(BaseModel):
    homepage: PageBlueprint
    navigation_flow: str

class SecurityItem(BaseModel):
    category: str
    requirement: str
    severity: str  # Critical, High, Medium, Low

class SecurityChecklist(BaseModel):
    items: list[SecurityItem]

class FullAuditAIResponse(BaseModel):
    website_score: float
    seo_score: float
    brand_score: float
    trust_score: float
    performance_score: float
    mobile_score: float
    security_score: float
    overall_score: float
    
    website_recommendation: WebsiteRec
    suggested_features: SuggestedFeatures
    seo_strategy: SEOStrategy
    branding_suggestions: BrandingSuggestions
    website_blueprint: WebsiteBlueprint
    security_checklist: SecurityChecklist


class AnalysisService:
    def __init__(self):
        self.ai = get_ai_service()

    def scrape_business_info(
        self, name: str, maps_url: Optional[str] = None, website_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Simulate gathering public details (using web lookup mock).
        If website is provided, we simulate scraping metadata, headers, SSL.
        """
        logger.info(f"Scraping info for: {name}, website: {website_url}")
        
        # Set up realistic rating based on name length or generic seeding
        rating = 4.2
        review_count = 85
        if len(name) % 2 == 0:
            rating = 3.8
            review_count = 24
            
        return {
            "name": name,
            "category": "Local Business Service",
            "address": "123 Main Street, Austin, TX 78701" if "Austin" in name or not maps_url else "Street Location, US",
            "phone": "+1 (512) 555-0199",
            "website": website_url or "",
            "google_rating": rating,
            "review_count": review_count,
            "working_hours": {
                "Mon-Fri": "9:00 AM - 5:00 PM",
                "Sat": "10:00 AM - 2:00 PM",
                "Sun": "Closed"
            },
            "photos": [
                "https://images.unsplash.com/photo-1582213782179-e0d53f98f2ca?w=600",
                "https://images.unsplash.com/photo-1527689368864-3a821dbccc34?w=600"
            ],
            "location_lat": 30.2672,
            "location_lng": -97.7431,
            "description": f"A dedicated service provider offering professional support in {name}.",
            "services": ["General Consulting", "Emergency Support", "Quality Audits"]
        }

    def generate_audit_report(self, db: Session, business: Business) -> AuditReport:
        """
        Triggers AI analysis of the business presence, compiles scores and layouts.
        """
        logger.info(f"Generating audit report for Business ID: {business.id}")
        
        # Check if report already exists
        existing_report = db.query(AuditReport).filter(AuditReport.business_id == business.id).first()
        if existing_report:
            return existing_report

        prompt = f"""
        Analyze the digital online presence of the following business:
        Name: {business.name}
        Category: {business.category}
        Website: {business.website or 'No Website'}
        Google Maps Rating: {business.google_rating} ({business.review_count} reviews)
        Description: {business.description}
        Services: {business.services}

        Provide a complete web presence audit. If they have no website, website score should be 0.
        Generate all required page frameworks, branding directions, SEO improvements, and security concerns.
        """

        system_instruction = """
        You are GrowthAudit AI, an elite digital agency audit tool.
        Analyze the business input and generate scores (0-100) and recommendations.
        Be professional, analytical, and highly structured.
        """

        try:
            # structured call returns FullAuditAIResponse schema
            structured_data = self.ai.generate_structured(
                prompt=prompt,
                response_schema=FullAuditAIResponse,
                system_instruction=system_instruction
            )
            
            # Convert nested Pydantic responses to JSON dicts
            report_data = {
                "website_score": structured_data.website_score,
                "seo_score": structured_data.seo_score,
                "brand_score": structured_data.brand_score,
                "trust_score": structured_data.trust_score,
                "performance_score": structured_data.performance_score,
                "mobile_score": structured_data.mobile_score,
                "security_score": structured_data.security_score,
                "overall_score": structured_data.overall_score,
                
                "website_recommendation": structured_data.website_recommendation.model_dump(),
                "suggested_features": structured_data.suggested_features.model_dump(),
                "seo_strategy": structured_data.seo_strategy.model_dump(),
                "branding_suggestions": structured_data.branding_suggestions.model_dump(),
                "website_blueprint": structured_data.website_blueprint.model_dump(),
                "security_checklist": structured_data.security_checklist.model_dump()
            }
        except Exception as e:
            logger.error(f"Fallback to mock data due to AI generation failure: {e}")
            # If live Gemini fails or in mock mode, mock_mode returns mock_audit_report
            from app.services.ai_service import MockAIProvider
            m = MockAIProvider()
            report_data = m._mock_audit_report()

        # Create database record
        db_report = AuditReport(
            business_id=business.id,
            website_score=report_data["website_score"],
            seo_score=report_data["seo_score"],
            brand_score=report_data["brand_score"],
            trust_score=report_data["trust_score"],
            performance_score=report_data["performance_score"],
            mobile_score=report_data["mobile_score"],
            security_score=report_data["security_score"],
            overall_score=report_data["overall_score"],
            website_recommendation=report_data["website_recommendation"],
            suggested_features=report_data["suggested_features"],
            seo_strategy=report_data["seo_strategy"],
            branding_suggestions=report_data["branding_suggestions"],
            website_blueprint=report_data["website_blueprint"],
            security_checklist=report_data["security_checklist"]
        )
        
        db.add(db_report)
        db.commit()
        db.refresh(db_report)
        
        return db_report

analysis_service = AnalysisService()
