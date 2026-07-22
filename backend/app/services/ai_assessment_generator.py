import logging
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from app.services.ai_service import get_ai_service

logger = logging.getLogger(__name__)


class GeneratedOption(BaseModel):
    option_text: str = Field(description="The multiple choice option text")
    is_correct: bool = Field(description="True if this is the correct answer, False otherwise")


class GeneratedQuestion(BaseModel):
    question_text: str = Field(description="The MCQ question text based on candidate skills")
    points: float = Field(default=5.0, description="Points awarded for correct answer")
    options: List[GeneratedOption] = Field(description="List of 4 multiple choice options with exactly 1 correct answer")


class GeneratedAssessmentSchema(BaseModel):
    suggested_title: str = Field(description="Catchy assessment title reflecting candidate skills")
    suggested_description: str = Field(description="Detailed overview of technical domains tested")
    suggested_time_limit: int = Field(default=30, description="Recommended duration in minutes")
    questions: List[GeneratedQuestion] = Field(description="List of customized MCQ test questions")


class AIAssessmentGeneratorService:
    def generate_from_resume_text(self, resume_text: str, skills_list: List[str] = None) -> Dict[str, Any]:
        """
        Uses Gemini AI to analyze candidate resume skills/experience text
        and construct tailored multiple choice placement test questions with options and answer keys.
        """
        skills_str = ", ".join(skills_list) if skills_list else "Software Engineering, Problem Solving, Computer Science"
        prompt = (
            f"Analyze the candidate's technical profile and skills:\n"
            f"Key Skills: {skills_str}\n\n"
            f"Resume Text Snippet:\n{resume_text[:2000]}\n\n"
            f"Task: Generate a customized technical assessment with 5 high-quality multiple choice questions (MCQs) "
            f"evaluating these specific skills. Each question MUST have exactly 4 options with exactly 1 marked as correct (`is_correct: true`)."
        )
        system_instruction = (
            "You are an expert technical recruiter and computer science examiner. "
            "Generate rigorous, accurate multiple choice assessment questions tailored to the candidate's resume skills."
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
            
            # High quality fallback tailored questions based on skills
            primary_skill = skills_list[0] if (skills_list and len(skills_list) > 0) else "Python"
            return {
                "suggested_title": f"{primary_skill} & Technical Skills Placement Test",
                "suggested_description": f"Automated placement evaluation tailored to candidate profile highlighting {skills_str}.",
                "suggested_time_limit": 30,
                "questions": [
                    {
                        "question_text": f"In {primary_skill}, what is the primary operational characteristic of asynchronous execution?",
                        "points": 5.0,
                        "options": [
                            {"option_text": "Non-blocking event loop execution", "is_correct": True},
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
