import logging
import re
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


def extract_requested_question_count(text: Optional[str]) -> int:
    """
    Extracts numerical question count from user prompt (e.g. '15 questions', '10 qution', '20 MCQs').
    Defaults to 5 if unspecified or outside 1-50 range.
    """
    if not text:
        return 5
    
    match = re.search(r'(\d+)\s*(?:q|qns|question|questions|qution|qutions|items|mcq|mcqs)?', text, re.IGNORECASE)
    if match:
        val = int(match.group(1))
        if 1 <= val <= 50:
            return val
    return 5


class AIAssessmentGeneratorService:
    def generate_from_resume_text(
        self,
        resume_text: str = "",
        skills_list: List[str] = None,
        custom_prompt: Optional[str] = None,
        num_questions: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Uses Gemini AI to construct tailored multiple choice placement test questions with options and answer keys
        using a custom topic prompt, a candidate resume, or a combination of both.
        Dynamically adjusts question count based on user prompt or direct num_questions argument (e.g. 7, 12, 25).
        """
        if num_questions and 1 <= num_questions <= 50:
            num_questions_count = num_questions
        else:
            num_questions_count = extract_requested_question_count(custom_prompt)
        skills_str = ", ".join(skills_list) if skills_list else ""
        
        prompt_parts = []
        if custom_prompt and custom_prompt.strip():
            prompt_parts.append(f"Institute Custom Instruction/Topic: {custom_prompt.strip()}")
            
        if skills_str:
            prompt_parts.append(f"Candidate Key Skills: {skills_str}")
            
        if resume_text and resume_text.strip():
            prompt_parts.append(f"Candidate Resume Context:\n{resume_text[:2000]}")
            
        combined_context = "\n\n".join(prompt_parts) if prompt_parts else "Generate an Aptitude and Technical Placement Assessment."
        
        prompt = (
            f"Generate a customized technical or placement assessment based on the following input parameters:\n\n"
            f"{combined_context}\n\n"
            f"Task: Generate a customized test with EXACTLY {num_questions_count} high-quality multiple choice questions (MCQs) "
            f"evaluating these topics. Each question MUST have exactly 4 options with exactly 1 marked as correct (`is_correct: true`)."
        )
        system_instruction = (
            f"You are an expert computer science examiner and aptitude test creator. "
            f"Generate exactly {num_questions_count} rigorous, accurate multiple choice assessment questions tailored to the requested topic or candidate resume."
        )

        try:
            ai = get_ai_service()
            result = ai.generate_structured(
                prompt=prompt,
                response_schema=GeneratedAssessmentSchema,
                system_instruction=system_instruction
            )
            data = result.model_dump()
            if data and "questions" in data and len(data["questions"]) > 0:
                return data
        except Exception as e:
            logger.error(f"Gemini AI assessment generation failed: {e}")
            
        # Fallback question builder generating exact requested quantity
        topic = custom_prompt.strip() if (custom_prompt and custom_prompt.strip()) else (skills_list[0] if (skills_list and len(skills_list) > 0) else "Aptitude & Technical")
        
        fallback_pool = [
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
                "question_text": "In relational databases (PostgreSQL), which statement retrieves distinct records from a table?",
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
        
        # Multiply/slice fallback items up to requested num_questions
        selected_questions = []
        for i in range(num_questions):
            q_template = fallback_pool[i % len(fallback_pool)].copy()
            if i >= len(fallback_pool):
                q_template["question_text"] = f"[{topic} Item #{i+1}] {q_template['question_text']}"
            selected_questions.append(q_template)

        return {
            "suggested_title": f"{topic} Placement Assessment ({num_questions} Questions)",
            "suggested_description": f"Automated aptitude & technical evaluation containing {num_questions} questions covering {topic}.",
            "suggested_time_limit": max(15, num_questions * 2),
            "questions": selected_questions
        }


ai_assessment_generator = AIAssessmentGeneratorService()
