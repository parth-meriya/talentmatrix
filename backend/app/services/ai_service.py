import json
import logging
import time
from typing import Any, Dict, List, Optional, Type
import httpx
from pydantic import BaseModel
from google import genai
from google.genai import types
from app.core.config import settings

logger = logging.getLogger(__name__)

class AIServiceInterface:
    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        raise NotImplementedError

    def generate_structured(self, prompt: str, response_schema: Type[BaseModel], system_instruction: Optional[str] = None) -> Any:
        raise NotImplementedError


class GeminiProvider(AIServiceInterface):
    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-flash-latest"

    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        models_to_try = [self.model, "gemini-pro-latest", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
        last_error = None
        for m in models_to_try:
            try:
                config = types.GenerateContentConfig()
                if system_instruction:
                    config.system_instruction = system_instruction
                
                response = self.client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=config
                )
                return response.text or ""
            except Exception as e:
                logger.warning(f"Gemini API Model {m} Error (Text): {e}")
                last_error = e
        raise last_error

    def generate_structured(self, prompt: str, response_schema: Type[BaseModel], system_instruction: Optional[str] = None) -> Any:
        models_to_try = [self.model, "gemini-pro-latest", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
        last_error = None
        for m in models_to_try:
            try:
                config = types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema
                )
                if system_instruction:
                    config.system_instruction = system_instruction
                    
                response = self.client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=config
                )
                text_response = response.text or "{}"
                cleaned_text = self._clean_json_text(text_response)
                return response_schema.model_validate_json(cleaned_text)
            except Exception as e:
                logger.warning(f"Gemini API Model {m} Error (Structured): {e}")
                last_error = e

        # Fallback to standard prompt text generation if schema mode is unsupported
        for m in models_to_try:
            try:
                schema_prompt = f" Respond ONLY with a valid JSON object matching this schema: {json.dumps(response_schema.model_json_schema())}. Do not wrap in markdown or code blocks."
                full_prompt = f"{system_instruction or ''}\n\n{prompt}\n\n{schema_prompt}"
                response = self.client.models.generate_content(model=m, contents=full_prompt)
                cleaned_text = self._clean_json_text(response.text or "{}")
                return response_schema.model_validate_json(cleaned_text)
            except Exception as e:
                logger.warning(f"Gemini API Model {m} Error (Text Fallback Structured): {e}")
                last_error = e

        raise last_error

    def _clean_json_text(self, text: str) -> str:
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return text.strip()


class OpenAIProvider(AIServiceInterface):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.model = "gpt-4o-mini"
        self.url = "https://api.openai.com/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages
        }

        try:
            with httpx.Client(timeout=15.0) as client:
                response = client.post(self.url, headers=self.headers, json=payload)
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"] or ""
        except Exception as e:
            logger.error(f"OpenAI API Error (Text): {e}")
            raise e

    def generate_structured(self, prompt: str, response_schema: Type[BaseModel], system_instruction: Optional[str] = None) -> Any:
        messages = []
        system_content = system_instruction or "You are a helpful assistant."
        schema_prompt = f" Respond ONLY with a JSON object matching this schema: {json.dumps(response_schema.model_json_schema())}. Do not include markdown code block backticks."
        
        messages.append({"role": "system", "content": system_content + schema_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "response_format": {"type": "json_object"}
        }

        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(self.url, headers=self.headers, json=payload)
                response.raise_for_status()
                result = response.json()
                text_response = result["choices"][0]["message"]["content"] or "{}"
                return response_schema.model_validate_json(text_response)
        except Exception as e:
            logger.error(f"OpenAI API Error (Structured): {e}")
            raise e


class DeepSeekProvider(AIServiceInterface):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.model = "deepseek-chat"
        self.url = "https://api.deepseek.com/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages
        }

        try:
            with httpx.Client(timeout=15.0) as client:
                response = client.post(self.url, headers=self.headers, json=payload)
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"] or ""
        except Exception as e:
            logger.error(f"DeepSeek API Error (Text): {e}")
            raise e

    def generate_structured(self, prompt: str, response_schema: Type[BaseModel], system_instruction: Optional[str] = None) -> Any:
        messages = []
        system_content = system_instruction or "You are a helpful assistant."
        schema_prompt = f" Respond ONLY with a JSON object matching this schema: {json.dumps(response_schema.model_json_schema())}. Do not include markdown code block backticks."
        
        messages.append({"role": "system", "content": system_content + schema_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "response_format": {"type": "json_object"}
        }

        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(self.url, headers=self.headers, json=payload)
                response.raise_for_status()
                result = response.json()
                text_response = result["choices"][0]["message"]["content"] or "{}"
                return response_schema.model_validate_json(text_response)
        except Exception as e:
            logger.error(f"DeepSeek API Error (Structured): {e}")
            raise e


class ClaudeProvider(AIServiceInterface):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.model = "claude-3-5-haiku-20241022"
        self.url = "https://api.anthropic.com/v1/messages"
        self.headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }

    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        payload = {
            "model": self.model,
            "max_tokens": 4000,
            "messages": [{"role": "user", "content": prompt}]
        }
        if system_instruction:
            payload["system"] = system_instruction

        try:
            with httpx.Client(timeout=15.0) as client:
                response = client.post(self.url, headers=self.headers, json=payload)
                response.raise_for_status()
                result = response.json()
                return result["content"][0]["text"] or ""
        except Exception as e:
            logger.error(f"Claude API Error (Text): {e}")
            raise e

    def generate_structured(self, prompt: str, response_schema: Type[BaseModel], system_instruction: Optional[str] = None) -> Any:
        schema_prompt = f" Respond ONLY with a JSON object matching this schema: {json.dumps(response_schema.model_json_schema())}. Do not wrap the JSON in markdown formatting or code blocks."
        system_content = (system_instruction + schema_prompt) if system_instruction else schema_prompt

        payload = {
            "model": self.model,
            "max_tokens": 4000,
            "system": system_content,
            "messages": [{"role": "user", "content": prompt}]
        }

        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(self.url, headers=self.headers, json=payload)
                response.raise_for_status()
                result = response.json()
                raw_text = result["content"][0]["text"] or "{}"
                cleaned_text = self._clean_json_text(raw_text)
                return response_schema.model_validate_json(cleaned_text)
        except Exception as e:
            logger.error(f"Claude API Error (Structured): {e}")
            raise e

    def _clean_json_text(self, text: str) -> str:
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return text.strip()


class MockAIProvider(AIServiceInterface):
    """
    Mock AI Service that returns pre-compiled, highly detailed mock responses
    for demonstration and offline development when GEMINI_API_KEY is not configured.
    """
    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        logger.info("Mock AI: Text prompt received.")
        if "Cursor" in prompt or "Antigravity" in prompt:
            return self._mock_cursor_prompt(prompt)
        return "Mock response for the requested prompt."

    def generate_structured(self, prompt: str, response_schema: Type[BaseModel], system_instruction: Optional[str] = None) -> Any:
        logger.info(f"Mock AI: Structured request for schema: {response_schema.__name__}")
        
        schema_name = response_schema.__name__.lower()
        
        if "audit" in schema_name or "report" in schema_name:
            mock_data = self._mock_audit_report(prompt)
        elif "proposal" in schema_name:
            mock_data = self._mock_proposal(prompt)
        elif "resume" in schema_name:
            mock_data = self._mock_resume_analysis(prompt)
        elif "question" in schema_name or "assessment" in schema_name:
            mock_data = self._mock_questions(prompt)
        try:
            return response_schema.model_validate(mock_data)
        except Exception as e:
            logger.error(f"Error validating mock schema {response_schema.__name__}: {e}")
            return response_schema.model_construct(**mock_data)

    def _mock_questions(self, prompt: str = "") -> Dict[str, Any]:
        match = re.search(r'(\d+)\s*(?:q|qns|question|questions|qution|qutions|items|mcq|mcqs)?', prompt, re.IGNORECASE)
        num_q = int(match.group(1)) if match and 1 <= int(match.group(1)) <= 30 else 5

        pool = [
            {
                "question_text": "If a train 150m long passes a pole in 15 seconds, what is the speed of the train in km/h?",
                "points": 5.0,
                "options": [
                    {"option_text": "36 km/h", "is_correct": True},
                    {"option_text": "45 km/h", "is_correct": False},
                    {"option_text": "50 km/h", "is_correct": False},
                    {"option_text": "30 km/h", "is_correct": False}
                ]
            },
            {
                "question_text": "A man buys an article for $120 and sells it for $150. What is his profit percentage?",
                "points": 5.0,
                "options": [
                    {"option_text": "25%", "is_correct": True},
                    {"option_text": "20%", "is_correct": False},
                    {"option_text": "30%", "is_correct": False},
                    {"option_text": "15%", "is_correct": False}
                ]
            },
            {
                "question_text": "What comes next in the sequence: 2, 6, 12, 20, 30, ___?",
                "points": 5.0,
                "options": [
                    {"option_text": "42", "is_correct": True},
                    {"option_text": "40", "is_correct": False},
                    {"option_text": "36", "is_correct": False},
                    {"option_text": "48", "is_correct": False}
                ]
            },
            {
                "question_text": "In a class of 60 students, 40% are female. How many male students are in the class?",
                "points": 5.0,
                "options": [
                    {"option_text": "36", "is_correct": True},
                    {"option_text": "24", "is_correct": False},
                    {"option_text": "30", "is_correct": False},
                    {"option_text": "40", "is_correct": False}
                ]
            },
            {
                "question_text": "If A can finish a work in 10 days and B in 15 days, how many days will they take together?",
                "points": 5.0,
                "options": [
                    {"option_text": "6 days", "is_correct": True},
                    {"option_text": "8 days", "is_correct": False},
                    {"option_text": "7.5 days", "is_correct": False},
                    {"option_text": "5 days", "is_correct": False}
                ]
            },
            {
                "question_text": "Which data structure uses LIFO (Last In First Out) ordering?",
                "points": 5.0,
                "options": [
                    {"option_text": "Stack", "is_correct": True},
                    {"option_text": "Queue", "is_correct": False},
                    {"option_text": "Linked List", "is_correct": False},
                    {"option_text": "Binary Search Tree", "is_correct": False}
                ]
            },
            {
                "question_text": "In Python, which built-in function returns the length of a sequence or collection?",
                "points": 5.0,
                "options": [
                    {"option_text": "len()", "is_correct": True},
                    {"option_text": "length()", "is_correct": False},
                    {"option_text": "count()", "is_correct": False},
                    {"option_text": "size()", "is_correct": False}
                ]
            },
            {
                "question_text": "In relational databases (PostgreSQL), which SQL statement retrieves distinct records from a table?",
                "points": 5.0,
                "options": [
                    {"option_text": "SELECT DISTINCT", "is_correct": True},
                    {"option_text": "SELECT UNIQUE", "is_correct": False},
                    {"option_text": "SELECT DIFFERENT", "is_correct": False},
                    {"option_text": "SELECT GROUP", "is_correct": False}
                ]
            },
            {
                "question_text": "What is the average of first 5 prime numbers (2, 3, 5, 7, 11)?",
                "points": 5.0,
                "options": [
                    {"option_text": "5.6", "is_correct": True},
                    {"option_text": "5.0", "is_correct": False},
                    {"option_text": "6.2", "is_correct": False},
                    {"option_text": "4.8", "is_correct": False}
                ]
            },
            {
                "question_text": "If CAT is coded as 3120, how is DOG coded in alphabet positions (D=4, O=15, G=7)?",
                "points": 5.0,
                "options": [
                    {"option_text": "4157", "is_correct": True},
                    {"option_text": "4147", "is_correct": False},
                    {"option_text": "3157", "is_correct": False},
                    {"option_text": "4167", "is_correct": False}
                ]
            },
            {
                "question_text": "What is the compound interest on $1000 at 10% per annum for 2 years?",
                "points": 5.0,
                "options": [
                    {"option_text": "$210", "is_correct": True},
                    {"option_text": "$200", "is_correct": False},
                    {"option_text": "$220", "is_correct": False},
                    {"option_text": "$255", "is_correct": False}
                ]
            },
            {
                "question_text": "Which HTTP status code indicates 'Unauthorized' client authentication failure?",
                "points": 5.0,
                "options": [
                    {"option_text": "401 Unauthorized", "is_correct": True},
                    {"option_text": "403 Forbidden", "is_correct": False},
                    {"option_text": "404 Not Found", "is_correct": False},
                    {"option_text": "500 Internal Server Error", "is_correct": False}
                ]
            },
            {
                "question_text": "Find the odd one out: Apple, Banana, Orange, Potato",
                "points": 5.0,
                "options": [
                    {"option_text": "Potato (Vegetable)", "is_correct": True},
                    {"option_text": "Apple", "is_correct": False},
                    {"option_text": "Banana", "is_correct": False},
                    {"option_text": "Orange", "is_correct": False}
                ]
            },
            {
                "question_text": "What is the worst-case time complexity of QuickSort algorithm?",
                "points": 5.0,
                "options": [
                    {"option_text": "O(n^2)", "is_correct": True},
                    {"option_text": "O(n log n)", "is_correct": False},
                    {"option_text": "O(n)", "is_correct": False},
                    {"option_text": "O(log n)", "is_correct": False}
                ]
            },
            {
                "question_text": "If a card is drawn at random from a standard deck of 52 cards, what is the probability of getting an Ace?",
                "points": 5.0,
                "options": [
                    {"option_text": "1/13", "is_correct": True},
                    {"option_text": "1/52", "is_correct": False},
                    {"option_text": "1/4", "is_correct": False},
                    {"option_text": "4/13", "is_correct": False}
                ]
            }
        ]

        questions = []
        for i in range(num_q):
            item = pool[i % len(pool)].copy()
            if i >= len(pool):
                item["question_text"] = f"[Item #{i+1}] {item['question_text']}"
            questions.append(item)

        return {
            "suggested_title": f"Aptitude & Technical Placement Test ({num_q} Questions)",
            "suggested_description": f"Automated placement evaluation containing {num_q} questions.",
            "suggested_time_limit": max(15, num_q * 2),
            "questions": questions
        }

    def _mock_resume_analysis(self, prompt: str = "") -> Dict[str, Any]:
        return {
            "skills": ["Python", "FastAPI", "React", "TypeScript", "SQLAlchemy", "Git", "REST APIs"],
            "education": [
                {
                    "degree": "Bachelor of Technology",
                    "major": "Computer Science & Engineering",
                    "graduation_year": "2025"
                }
            ],
            "experience": [
                {
                    "title": "Software Engineering Candidate / Intern",
                    "company": "Tech Innovations Ltd",
                    "duration": "6 Months"
                }
            ],
            "overall_score": 88.5,
            "feedback": [
                "Strong technical foundation in modern Python & Full-Stack Web Architecture.",
                "Good project indexation and clean CV formatting.",
                "Recommended: Add additional cloud deployment project highlights (Docker, Render, Vercel)."
            ]
        }

    def _mock_cursor_prompt(self, prompt: str = "") -> str:
        biz_name = "Austin Dentists Co"
        biz_category = "Dental Clinic"
        biz_website = "No Website"
        
        for line in prompt.split("\n"):
            line_str = line.strip()
            if line_str.startswith("Name:"):
                biz_name = line_str.replace("Name:", "").strip()
            elif line_str.startswith("Category:"):
                biz_category = line_str.replace("Category:", "").strip()
            elif line_str.startswith("Website:"):
                biz_website = line_str.replace("Website:", "").strip()

        cat_lower = biz_category.lower()
        if "dent" in cat_lower or "clinic" in cat_lower or "health" in cat_lower:
            primary_color = "#0D9488" # Teal
            secondary_color = "#0F172A" # Dark Slate
            accent_color = "#F59E0B" # Amber
        elif "bake" in cat_lower or "cafe" in cat_lower or "food" in cat_lower or "sweet" in cat_lower:
            primary_color = "#B45309" # Brown
            secondary_color = "#1E293B" # Slate
            accent_color = "#F59E0B" # Yellow
        else:
            primary_color = "#2563EB" # Blue
            secondary_color = "#1E293B" # Dark Slate
            accent_color = "#EF4444" # Red

        return f"""# Copy & Paste this Prompt into ChatGPT to Start your Design Session:

```text
You are a Senior SaaS Software Architect and Full-Stack Web Engineer.
Your goal is to help me design and bootstrap a high-converting digital storefront for '{biz_name}' (Category: {biz_category}).

Here is the digital presence audit context for '{biz_name}':
- Existing Website: {biz_website}
- Brand Score: 60.0
- SEO Score: 48.0
- Performance Score: 41.0
- Suggested Features: WhatsApp Chat, Live Booking Calendar, Google Reviews Widget.
- Branding Directions: Primary Color '{primary_color}', Secondary Color '{secondary_color}', Accent '{accent_color}'. Typography headers 'Outfit' and body 'Inter'.

Your Mission:
Act as my interactive co-pilot. Before creating the developer blueprint, ask me 3-4 simple questions (one-by-one, wait for my response after each question) to clarify:
1. Target Audience: Are we targeting younger tech-savvy clients, busy working professionals, or local families?
2. Design Style: Should we go with a dark sleek glassmorphism aesthetic or a bright, clean, warm corporate look?
3. Core Conversion Action: Should the primary focus be direct online appointment scheduling, phone call triggers, or lead capture forms?

Once I answer your questions, compile the ultimate developer master prompt that I can paste into Cursor or Antigravity to build, test, and deploy this complete project (Next.js frontend, FastAPI backend, SQLAlchemy ORM, and Vercel/Render hosting setups).

Let's begin! Ask me the first question now.
```
"""

    def _mock_audit_report(self, prompt: str = "") -> Dict[str, Any]:
        biz_name = "Austin Dentists Co"
        biz_website = "No Website"
        biz_category = "Dental Clinic"
        
        for line in prompt.split("\n"):
            line_str = line.strip()
            if line_str.startswith("Name:"):
                biz_name = line_str.replace("Name:", "").strip()
            elif line_str.startswith("Website:"):
                biz_website = line_str.replace("Website:", "").strip()
            elif line_str.startswith("Category:"):
                biz_category = line_str.replace("Category:", "").strip()

        has_website = biz_website != "No Website" and len(biz_website) > 0
        
        # Calculate realistic scores based on properties
        web_score = 55.0 if has_website else 0.0
        seo_score = 48.0 if has_website else 0.0
        overall = round((web_score + seo_score + 60.0 + 38.0 + 41.0 + 50.0 + 30.0) / 7, 1)

        rec_pages = [
            {"name": "Homepage", "description": f"Needs a clear call-to-action (booking button) and trust badges for {biz_name}.", "priority": "High"},
            {"name": "Services", "description": f"Individual pages for specific {biz_category} offerings.", "priority": "High"},
            {"name": "About Us", "description": f"Showcase the {biz_name} team and qualifications to build local customer trust.", "priority": "Medium"}
        ]
        if not has_website:
            rec_pages.append({"name": "Full Landing Page", "description": f"Build a single-page landing site for {biz_name} to capture organic search leads.", "priority": "High"})
        
        # Adjust branding colors dynamically based on category
        cat_lower = biz_category.lower()
        if "dent" in cat_lower or "clinic" in cat_lower or "health" in cat_lower:
            primary_color = "#0D9488" # Teal
            secondary_color = "#0F172A" # Dark Slate
            accent_color = "#F59E0B" # Amber
        elif "bake" in cat_lower or "cafe" in cat_lower or "food" in cat_lower or "sweet" in cat_lower:
            primary_color = "#B45309" # Warm Brown
            secondary_color = "#1E293B" # Slate
            accent_color = "#F59E0B" # Yellow
        elif "plumb" in cat_lower or "repair" in cat_lower or "auto" in cat_lower or "pipe" in cat_lower:
            primary_color = "#2563EB" # Electric Blue
            secondary_color = "#1F2937" # Dark Grey
            accent_color = "#EF4444" # Red
        else:
            primary_color = "#0284C7" # Sky Blue
            secondary_color = "#0F172A" # Slate
            accent_color = "#F43F5E" # Rose

        return {
            "website_score": web_score,
            "seo_score": seo_score,
            "brand_score": 60.0,
            "trust_score": 38.0,
            "performance_score": 41.0,
            "mobile_score": 50.0,
            "security_score": 30.0,
            "overall_score": overall,
            
            "website_recommendation": {
                "pages": rec_pages
            },
            
            "suggested_features": {
                "features": [
                    {"name": "WhatsApp Direct Chat", "description": f"Allows visitors to message {biz_name} instantly on mobile.", "type": "Engagement"},
                    {"name": "Online Appointment Booking", "description": "Integrates direct calendar booking to cut down phone calls.", "type": "Lead Generation"},
                    {"name": "Click-to-Call Emergency Button", "description": "Crucial for urgent inquiries or requests.", "type": "UX/Utility"},
                    {"name": "Review Stream Widget", "description": f"Embeds live Google Reviews for {biz_name} directly on the site.", "type": "Social Proof"}
                ]
            },
            
            "seo_strategy": {
                "keywords": [f"{biz_category} in local area", f"best {biz_category}", f"affordable {biz_category}"],
                "meta_titles": {
                    "homepage": f"Top-Rated {biz_category} | {biz_name}"
                },
                "meta_descriptions": {
                    "homepage": f"Looking for professional {biz_category}? {biz_name} offers quality services. Contact us today!"
                },
                "schema_suggestions": ["LocalBusiness", "PostalAddress", "Review"],
                "content_strategy": [f"Publish 2 blogs per month on local {biz_category} tips.", f"Optimize Google Business Profile description for {biz_name}."]
            },
            
            "branding_suggestions": {
                "color_palette": {
                    "primary": primary_color,
                    "secondary": secondary_color,
                    "accent": accent_color,
                    "background": "#FAFAFA"
                },
                "typography": {
                    "headers": "Outfit",
                    "body": "Inter"
                },
                "visual_style": f"Modern Clean & Trustworthy, using custom visual markers styled for {biz_name}.",
                "cta_placement": "Top header (right side) and hero center-left."
            },
            
            "website_blueprint": {
                "homepage": {
                    "sections": [
                        {"name": "Header/Navbar", "components": ["Logo", "Navigation Links", "Book Appointment CTA"]},
                        {"name": "Hero Section", "components": [f"High-res banner for {biz_name}", f"Heading 'Your Trusted Local {biz_category}'", "Quick Booking Form", "Trust badges"]},
                        {"name": "Services Grid", "components": [f"Service cards outlining {biz_category} services", "Hover zoom micro-animations"]},
                        {"name": "Social Proof", "components": ["Google Rating Badge", "Patient review slider"]},
                        {"name": "Footer", "components": ["Contact details", "Working hours", "Map integration"]}
                    ]
                },
                "navigation_flow": "Homepage -> Service Detail -> Booking Form -> Thank You Confirmation"
            },
            
            "security_checklist": {
                "items": [
                    {"category": "HTTPS", "requirement": "Enforce SSL certificate across all pages.", "severity": "Critical"},
                    {"category": "Input Validation", "requirement": "Validate and sanitize all inputs on contact/booking forms to prevent SQL injection.", "severity": "High"},
                    {"category": "Form Rate Limiting", "requirement": "Limit form submissions to 5 per IP address per hour to prevent spam.", "severity": "Medium"}
                ]
            }
        }

    def _mock_proposal(self, prompt: str = "") -> Dict[str, Any]:
        biz_name = "Austin Dentists Co"
        biz_category = "Dental Clinic"
        
        for line in prompt.split("\n"):
            line_str = line.strip()
            if line_str.startswith("Name:"):
                biz_name = line_str.replace("Name:", "").strip()
            elif line_str.startswith("Category:"):
                biz_category = line_str.replace("Category:", "").strip()

        return {
            "title": f"Premium Website Redesign Proposal for {biz_name}",
            "summary": f"This proposal outlines the strategy, deliverables, timeline, and pricing for designing and developing a high-converting, modern website for {biz_name}.",
            "website_scope": {
                "pages": ["Homepage", "About Us", "Services Overview", "Individual Service Pages (4)", "Testimonials / Reviews", "Contact & Booking"],
                "features": [f"Online Appointment Booking customized for {biz_category}", "WhatsApp Business Integration", "Google Reviews Widget", "Responsive Design", "Basic Local SEO Setup"]
            },
            "timeline": "4 Weeks (Phase 1: Design & Mockups - Week 1, Phase 2: Frontend & Core Dev - Week 2-3, Phase 3: Integration & Content - Week 3, Phase 4: SEO, Testing & Launch - Week 4)",
            "pricing": {
                "design_and_dev": 2500.0,
                "seo_setup": 500.0,
                "hosting_and_maintenance": 150.0  # monthly
            },
            "deliverables": [
                "Custom web design with mobile-first layouts",
                "Full interactive appointment scheduler integration",
                "On-page SEO optimization for local keywords",
                "SSL certificate and security hardening",
                "1 Month post-launch support and handoff training"
            ],
            "technology_stack": {
                "frontend": "Next.js, Tailwind CSS, TypeScript",
                "backend": "FastAPI, PostgreSQL",
                "hosting": "Vercel / Render"
            },
            "maintenance_plan": "Monthly updates including plugin updates, security monitoring, daily backups, and up to 2 hours of content modifications."
        }


class AIRouter(AIServiceInterface):
    def __init__(self):
        self.providers: Dict[str, AIServiceInterface] = {}
        self.cooldowns: Dict[str, float] = {}
        self.consecutive_failures: Dict[str, int] = {}
        self.max_failures = 3
        self.cooldown_duration = 300.0  # 5 minutes
        self.mock_provider = MockAIProvider()

        # Initialize providers if keys are present
        if getattr(settings, "DEEPSEEK_API_KEY", None):
            self.providers["deepseek"] = DeepSeekProvider(settings.DEEPSEEK_API_KEY)
        if getattr(settings, "GEMINI_API_KEY", None):
            self.providers["gemini"] = GeminiProvider(settings.GEMINI_API_KEY)
        if getattr(settings, "OPENAI_API_KEY", None):
            self.providers["openai"] = OpenAIProvider(settings.OPENAI_API_KEY)
        if getattr(settings, "CLAUDE_API_KEY", None):
            self.providers["claude"] = ClaudeProvider(settings.CLAUDE_API_KEY)

        logger.info(f"AIRouter initialized with providers: {list(self.providers.keys())}")

    def _get_prioritized_providers(self) -> List[str]:
        # Priority Order: deepseek -> gemini -> openai -> claude
        priority_order = ["deepseek", "gemini", "openai", "claude"]
        active_and_healthy = []
        current_time = time.time()

        for name in priority_order:
            if name in self.providers:
                # Check if in cooldown
                cooldown_until = self.cooldowns.get(name, 0.0)
                if current_time >= cooldown_until:
                    active_and_healthy.append(name)
                else:
                    logger.warning(f"Provider {name} is on cooldown for another {int(cooldown_until - current_time)}s")
        
        return active_and_healthy

    def _handle_failure(self, name: str, error: Exception):
        self.consecutive_failures[name] = self.consecutive_failures.get(name, 0) + 1
        failures = self.consecutive_failures[name]
        logger.error(f"Provider {name} failed: {error}. Consecutive failures: {failures}/{self.max_failures}")

        if failures >= self.max_failures:
            self.cooldowns[name] = time.time() + self.cooldown_duration
            logger.critical(f"Provider {name} has failed {failures} times consecutively. Marking unhealthy/cooldown for {self.cooldown_duration}s.")

    def _handle_success(self, name: str):
        self.consecutive_failures[name] = 0

    def generate_text(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        priority_list = self._get_prioritized_providers()

        if not priority_list:
            logger.warning("No healthy active providers available in AIRouter. Falling back to MockAIProvider.")
            return self.mock_provider.generate_text(prompt, system_instruction)

        for name in priority_list:
            provider = self.providers[name]
            # Retry loop
            for attempt in range(3):
                try:
                    logger.info(f"AIRouter routing generate_text to provider: {name} (attempt {attempt+1})")
                    result = provider.generate_text(prompt, system_instruction)
                    self._handle_success(name)
                    return result
                except Exception as e:
                    logger.warning(f"Attempt {attempt+1} failed for provider {name}: {e}")
                    if attempt < 2:
                        time.sleep(2 ** attempt)
                    else:
                        self._handle_failure(name, e)

        logger.error("All active AI Router providers failed text generation. Final fallback to MockAIProvider.")
        return self.mock_provider.generate_text(prompt, system_instruction)

    def generate_structured(self, prompt: str, response_schema: Type[BaseModel], system_instruction: Optional[str] = None) -> Any:
        priority_list = self._get_prioritized_providers()

        if not priority_list:
            logger.warning("No healthy active providers available in AIRouter. Falling back to MockAIProvider.")
            return self.mock_provider.generate_structured(prompt, response_schema, system_instruction)

        for name in priority_list:
            provider = self.providers[name]
            for attempt in range(3):
                try:
                    logger.info(f"AIRouter routing generate_structured to provider: {name} (attempt {attempt+1})")
                    result = provider.generate_structured(prompt, response_schema, system_instruction)
                    self._handle_success(name)
                    return result
                except Exception as e:
                    logger.warning(f"Attempt {attempt+1} failed for provider {name} during structured call: {e}")
                    if attempt < 2:
                        time.sleep(2 ** attempt)
                    else:
                        self._handle_failure(name, e)

        logger.error("All active AI Router providers failed structured generation. Final fallback to MockAIProvider.")
        return self.mock_provider.generate_structured(prompt, response_schema, system_instruction)


_ai_router_instance = None

def get_ai_service() -> AIServiceInterface:
    """
    Factory function returning the live AIRouter (handling dynamic fallbacks),
    or the high-fidelity MockAIProvider if no providers are active.
    """
    global _ai_router_instance
    if _ai_router_instance is None:
        _ai_router_instance = AIRouter()
    return _ai_router_instance
