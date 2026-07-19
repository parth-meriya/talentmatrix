import os
import logging
from sqlalchemy.orm import Session
from app.models.client import Client
from app.models.business import Business
from app.models.proposal import Proposal
from app.services.ai_service import get_ai_service
from app.schemas.proposal import ProposalOut
from typing import Dict, Any, Optional
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

logger = logging.getLogger(__name__)

class ProposalService:
    def __init__(self):
        self.ai = get_ai_service()

    def generate_proposal_content(
        self, client: Client, business: Business, custom_notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Calls AI to draft proposal specifics.
        """
        logger.info(f"Generating proposal content for client: {client.name}, business: {business.name}")

        prompt = f"""
        Generate a professional website development proposal.
        Client Name: {client.name}
        Client Company: {client.company or 'Local business'}
        Business to audit/redesign: {business.name}
        Category: {business.category}
        Additional client notes: {custom_notes or 'None'}

        Produce a structured proposal in JSON format containing:
        - title: String
        - summary: Text (overview of client's problems and how we solve them)
        - website_scope: Dict containing "pages" (List) and "features" (List)
        - timeline: Text (length, phases, e.g. '4 Weeks')
        - pricing: Dict containing pricing line items (e.g. Design: 1000, Dev: 1500)
        - deliverables: List of strings
        - technology_stack: Dict with "frontend", "backend", "hosting" keys
        - maintenance_plan: Text description of ongoing support
        """

        system_instruction = "You are a senior digital agency sales executive. Generate a highly polished, realistic sales proposal."

        try:
            # We can use our structured schema parser or fallback to JSON load
            class ProposalSchema(BaseModel):
                title: str
                summary: str
                website_scope: Dict[str, Any]
                timeline: str
                pricing: Dict[str, Any]
                deliverables: list[str]
                technology_stack: Dict[str, Any]
                maintenance_plan: str

            structured_proposal = self.ai.generate_structured(
                prompt=prompt,
                response_schema=ProposalSchema,
                system_instruction=system_instruction
            )
            return structured_proposal.model_dump()
        except Exception as e:
            logger.error(f"Failed to generate custom proposal via AI, using fallback: {e}")
            from app.services.ai_service import MockAIProvider
            m = MockAIProvider()
            return m._mock_proposal()

    def create_pdf(self, proposal: Proposal, filepath: str) -> str:
        """
        Generates a clean, professional PDF file using reportlab.
        """
        logger.info(f"Compiling PDF proposal at {filepath}")
        
        # Ensure directories exist
        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        doc = SimpleDocTemplate(filepath, pagesize=letter,
                                rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
        story = []
        styles = getSampleStyleSheet()

        # Custom Palette
        primary_color = colors.HexColor("#0D9488")  # Teal 600
        secondary_color = colors.HexColor("#0F172A") # Slate 900
        text_color = colors.HexColor("#334155")     # Slate 700

        # Custom Styles
        title_style = ParagraphStyle(
            'ProposalTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=primary_color,
            spaceAfter=15,
            fontName="Helvetica-Bold"
        )
        
        h2_style = ParagraphStyle(
            'ProposalH2',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=secondary_color,
            spaceBefore=15,
            spaceAfter=8,
            fontName="Helvetica-Bold"
        )

        body_style = ParagraphStyle(
            'ProposalBody',
            parent=styles['Normal'],
            fontSize=10.5,
            textColor=text_color,
            leading=14,
            spaceAfter=8
        )

        # Header Info
        story.append(Paragraph(proposal.title, title_style))
        story.append(Spacer(1, 10))
        story.append(Paragraph(f"<b>Prepared for:</b> {proposal.client.name}", body_style))
        if proposal.client.company:
            story.append(Paragraph(f"<b>Company:</b> {proposal.client.company}", body_style))
        story.append(Paragraph(f"<b>Date:</b> {proposal.created_at.strftime('%B %d, %Y')}", body_style))
        story.append(Spacer(1, 15))
        
        # Divider Line
        story.append(Table([[""]], colWidths=[520], rowHeights=[2], 
                           style=TableStyle([
                               ('BACKGROUND', (0,0), (-1,-1), primary_color),
                               ('PADDING', (0,0), (-1,-1), 0),
                               ('BOTTOMPADDING', (0,0), (-1,-1), 0)
                           ])))
        story.append(Spacer(1, 15))

        # Summary Section
        story.append(Paragraph("1. Executive Summary", h2_style))
        story.append(Paragraph(proposal.summary or "No summary available.", body_style))
        story.append(Spacer(1, 10))

        # Scope Section
        story.append(Paragraph("2. Scope of Work", h2_style))
        scope = proposal.website_scope or {}
        pages = scope.get("pages", [])
        features = scope.get("features", [])

        if pages:
            story.append(Paragraph("<b>Planned Pages:</b>", body_style))
            for page in pages:
                story.append(Paragraph(f"• {page}", body_style))
        
        if features:
            story.append(Paragraph("<b>Core Functionalities:</b>", body_style))
            for feat in features:
                story.append(Paragraph(f"• {feat}", body_style))
        story.append(Spacer(1, 10))

        # Timeline Section
        story.append(Paragraph("3. Project Timeline & Phases", h2_style))
        story.append(Paragraph(proposal.timeline or "To be agreed upon.", body_style))
        story.append(Spacer(1, 10))

        # Pricing Section
        story.append(Paragraph("4. Investment & Budget", h2_style))
        pricing = proposal.pricing or {}
        pricing_data = [["Task/Phase", "Cost (USD)"]]
        total = 0.0
        
        for item, price in pricing.items():
            try:
                val = float(price)
                pricing_data.append([item.replace("_", " ").title(), f"${val:,.2f}"])
                total += val
            except ValueError:
                pricing_data.append([item.replace("_", " ").title(), str(price)])

        pricing_data.append(["<b>Total Investment</b>", f"<b>${total:,.2f}</b>"])

        t = Table(pricing_data, colWidths=[350, 150])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), primary_color),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
            ('TOPPADDING', (0, 0), (-1, 0), 6),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.HexColor("#F8FAFC"), colors.white]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ('LINEABOVE', (0, -1), (-1, -1), 1.5, primary_color),
            ('PADDING', (0, 0), (-1, -1), 8)
        ]))
        story.append(t)
        story.append(Spacer(1, 15))

        # Tech Stack Section
        story.append(Paragraph("5. Technical Architecture", h2_style))
        stack = proposal.technology_stack or {}
        story.append(Paragraph(f"• <b>Frontend:</b> {stack.get('frontend', 'React/Next.js')}", body_style))
        story.append(Paragraph(f"• <b>Backend API:</b> {stack.get('backend', 'Python FastAPI')}", body_style))
        story.append(Paragraph(f"• <b>Cloud Hosting:</b> {stack.get('hosting', 'Vercel / Render')}", body_style))
        story.append(Spacer(1, 10))

        # Maintenance Section
        story.append(Paragraph("6. Maintenance & Support", h2_style))
        story.append(Paragraph(proposal.maintenance_plan or "Included post-launch support.", body_style))

        doc.build(story)
        return filepath

proposal_service = ProposalService()
from pydantic import BaseModel
