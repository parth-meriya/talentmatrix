import logging
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from app.services.ai_service import get_ai_service

logger = logging.getLogger(__name__)

class OptionSchema(BaseModel):
    option_text: str
    is_correct: bool

class QuestionSchema(BaseModel):
    question_text: str
    points: int = Field(default=5, description="Points awarded for a correct response")
    question_type: str = Field(default="mcq", description="Always set to 'mcq'")
    options: List[OptionSchema]

class AssessmentQuestionsSchema(BaseModel):
    questions: List[QuestionSchema]

class QuestionGeneratorService:
    def generate_questions(self, topic: str, difficulty: str = "medium", count: int = 5) -> List[Dict[str, Any]]:
        """
        Generates test questions dynamically based on topic, difficulty, and count parameters.
        Leverages structured AI generation with full fallback stability.
        """
        ai = get_ai_service()
        system_instruction = (
            "You are a professional educational examiner. Generate high-quality multiple choice "
            "questions on the requested topic. Each question must have points and multiple options, "
            "where exactly one option is marked as correct."
        )
        
        prompt = (
            f"Generate exactly {count} multiple choice questions (MCQ) on the topic: '{topic}' "
            f"at a '{difficulty}' difficulty level."
        )
        
        try:
            result = ai.generate_structured(
                prompt=prompt,
                response_schema=AssessmentQuestionsSchema,
                system_instruction=system_instruction
            )
            # Return list of question dicts matching the schemas
            return [q.model_dump() for q in result.questions]
        except Exception as e:
            logger.error(f"Live AI question generation failed: {e}")
            
            # Fallback structure matching database mappings
            fallback_questions = []
            for i in range(1, count + 1):
                fallback_questions.append({
                    "question_text": f"Evaluate your core concepts of '{topic}' ({difficulty} level - Question {i}).",
                    "points": 5,
                    "question_type": "mcq",
                    "options": [
                        {"option_text": "Correct answer (verified design principle)", "is_correct": True},
                        {"option_text": "Incorrect option (inefficient complexity)", "is_correct": False},
                        {"option_text": "Alternative incorrect option", "is_correct": False}
                    ]
                })
            return fallback_questions

question_generator_service = QuestionGeneratorService()
