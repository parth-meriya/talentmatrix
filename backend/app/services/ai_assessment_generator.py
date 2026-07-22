import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from app.services.ai_service import get_ai_service

logger = logging.getLogger(__name__)


class GeneratedOption(BaseModel):
    option_text: str = Field(description="The multiple choice option text")
    is_correct: bool = Field(description="True if this is the correct answer, False otherwise")


class GeneratedQuestion(BaseModel):
    question_text: str = Field(description="The MCQ question text based on candidate skills or custom prompt instructions")
    points: float = Field(default=5.0, description="Points awarded for correct answer")
    options: List[GeneratedOption] = Field(description="List of 4 multiple choice options with exactly 1 correct answer")


class GeneratedAssessmentSchema(BaseModel):
    suggested_title: str = Field(description="Catchy assessment title reflecting test domain")
    suggested_description: str = Field(description="Detailed overview of technical domains or topics tested")
    suggested_time_limit: int = Field(default=30, description="Recommended duration in minutes")
    questions: List[GeneratedQuestion] = Field(description="List of customized MCQ test questions")


class AIAssessmentGeneratorService:
    def generate_from_resume_text(
        self,
        resume_text: str = "",
        skills_list: List[str] = None,
        custom_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Uses Gemini AI to construct tailored multiple choice placement test questions with options and answer keys
        using a custom topic prompt, a candidate resume, or a combination of both.
        """
        skills_str = ", ".join(skills_list) if skills_list else ""
        
        prompt_parts = []
        if custom_prompt and custom_prompt.strip():
            prompt_parts.append(f"Institute Custom Instruction/Topic: {custom_prompt.strip()}")
            
        if skills_str:
            prompt_parts.append(f"Candidate Key Skills: {skills_str}")
            
        if resume_text and resume_text.strip():
            prompt_parts.append(f"Candidate Resume Context:\n{resume_text[:2000]}")
            
        combined_context = "\n\n".join(prompt_parts) if prompt_parts else "Generate a General Aptitude and Technical Placement Assessment."
        
        prompt = (
            f"Generate a customized technical or placement assessment based on the following input parameters:\n\n"
            f"{combined_context}\n\n"
            f"Task: Generate a customized test with 5 high-quality multiple choice questions (MCQs) "
            f"evaluating these topics. Each question MUST have exactly 4 options with exactly 1 marked as correct (`is_correct: true`)."
        )
        system_instruction = (
            "You are an expert computer science examiner and aptitude test creator. "
            "Generate rigorous, accurate multiple choice assessment questions tailored to the requested topic or candidate resume."
        )

        try:
            ai = get_ai_service()
            result = ai.generate_structured(
                prompt=prompt,
                response_schema=GeneratedAssessmentSchema,
                system_instruction=system_instruction
            )
            return result.model_dump()
        except Exception as e:
            logger.error(f"Gemini AI assessment generation failed: {e}")
            
            topic = custom_prompt.strip() if (custom_prompt and custom_prompt.strip()) else (skills_list[0] if (skills_list and len(skills_list) > 0) else "General Technical & Aptitude")
            return {
                "suggested_title": f"{topic} Placement Assessment",
                "suggested_description": f"Automated evaluation covering {topic} for candidate placement readiness.",
                "suggested_time_limit": 30,
                "questions": [
                    {
                        "question_text": f"In {topic}, what is the primary operational objective?",
                        "points": 5.0,
                        "options": [
                            {"option_text": "Non-blocking event loop execution & logical consistency", "is_correct": True},
                            {"option_text": "Synchronous single-thread blocking execution", "is_correct": False},
                            {"option_text": "Multiprocessing hardware memory lock", "is_correct": False},
                            {"option_text": "Static type casting check at compilation", "is_correct": False}
                        ]
                    },
                    {
                        "question_text": "Which HTTP status code indicates a successful resource creation in RESTful APIs?",
                        "points": 5.0,
                        "options": [
                            {"option_text": "201 Created", "is_correct": True},
                            {"option_text": "200 OK", "is_correct": False},
                            {"option_text": "404 Not Found", "is_correct": False},
                            {"option_text": "500 Internal Server Error", "is_correct": False}
                        ]
                    },
                    {
                        "question_text": "In relational databases (PostgreSQL), which SQL constraint enforces data uniqueness across rows?",
                        "points": 5.0,
                        "options": [
                            {"option_text": "UNIQUE / PRIMARY KEY", "is_correct": True},
                            {"option_text": "FOREIGN KEY", "is_correct": False},
                            {"option_text": "CHECK (column > 0)", "is_correct": False},
                            {"option_text": "NOT NULL", "is_correct": False}
                        ]
                    },
                    {
                        "question_text": "What design principle ensures software modules have high cohesion and loose coupling?",
                        "points": 5.0,
                        "options": [
                            {"option_text": "SOLID Principles", "is_correct": True},
                            {"option_text": "Waterfall Methodology", "is_correct": False},
                            {"option_text": "Monolithic Coupling", "is_correct": False},
                            {"option_text": "Direct Heap Allocation", "is_correct": False}
                        ]
                    },
                    {
                        "question_text": "What is the time complexity of searching an element in a balanced Binary Search Tree (BST)?",
                        "points": 5.0,
                        "options": [
                            {"option_text": "O(log n)", "is_correct": True},
                            {"option_text": "O(n)", "is_correct": False},
                            {"option_text": "O(n^2)", "is_correct": False},
                            {"option_text": "O(1)", "is_correct": False}
                        ]
                    }
                ]
            }


ai_assessment_generator = AIAssessmentGeneratorService()
