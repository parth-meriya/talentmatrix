import logging
from app.models.business import Business
from app.models.audit import AuditReport
from app.services.ai_service import get_ai_service

logger = logging.getLogger(__name__)

class PromptService:
    def __init__(self):
        self.ai = get_ai_service()

    def generate_developer_prompt(self, business: Business, audit: AuditReport) -> str:
        """
        Creates a structured developer prompt tailored for AI coding assistants (Cursor, Antigravity).
        """
        logger.info(f"Generating developer prompt for business: {business.name}")

        prompt_context = f"""
        Generate an interactive ChatGPT System Roleplay Meta-Prompt.
        This meta-prompt will be copied by the user and pasted into ChatGPT to initiate a design interview.
        ChatGPT will act as a senior SaaS architect, ask the user clarifying design questions about building a site for this business, and finally compile the Cursor developer prompt.
        
        Use these details:
        Business Name: {business.name}
        Category: {business.category}
        Website: {business.website or 'No Website'}
        
        Scores from audit:
        SEO: {audit.seo_score}/100, Mobile: {audit.mobile_score}/100, Security: {audit.security_score}/100
        
        Branding Suggestions:
        {audit.branding_suggestions}
        
        Website Blueprint (Pages & Structure):
        {audit.website_blueprint}
        
        Website Recommendations & Suggested Features:
        {audit.website_recommendation}
        {audit.suggested_features}

        The output should be a copy-pasteable ChatGPT system prompt. It must instruct ChatGPT to:
        - 1. Adopt a senior SaaS full-stack architect persona.
        - 2. Interview the user interactively (ask 3-4 design and audience questions, one-by-one, waiting for responses).
        - 3. Based on user replies, compile a comprehensive developer prompt for Cursor/Antigravity from Next.js, FastAPI, database, to Vercel/Render deployment.
        """

        system_instruction = """
        You are a master AI Meta-Prompt Engineer.
        Your goal is to write a copy-pasteable ChatGPT system prompt. This prompt will turn ChatGPT into an interactive design co-pilot that interviews the user about this business website, and then compiles the final developer prompt.
        Format the output in Markdown. Wrap the final copy-pasteable prompt inside a Markdown code-fence block for easy copying.
        """

        try:
            prompt_result = self.ai.generate_text(
                prompt=prompt_context,
                system_instruction=system_instruction
            )
            return prompt_result
        except Exception as e:
            logger.error(f"Failed to generate custom AI prompt, using fallback: {e}")
            from app.services.ai_service import MockAIProvider
            m = MockAIProvider()
            return m._mock_cursor_prompt()

prompt_service = PromptService()
