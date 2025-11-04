"""
Algebra question bank and LLM-based question generation.
"""

import random
from typing import Optional, List, Dict
from llm_client import generate_question_variation


# Predefined Algebra question bank organized by difficulty (1-5)
ALGEBRA_QUESTIONS = {
    1: [
        "What is 2 + 3?",
        "What is 5 - 2?",
        "What is 3 × 4?",
        "What is 8 ÷ 2?",
        "What is 7 + 4?",
        "What is 10 - 3?",
        "What is 2 × 6?",
        "What is 12 ÷ 3?",
        "What is 9 + 5?",
        "What is 15 - 7?",
    ],
    2: [
        "What is 15 + 27?",
        "What is 50 - 23?",
        "What is 6 × 7?",
        "What is 48 ÷ 6?",
        "What is 34 + 18?",
        "What is 72 - 45?",
        "What is 8 × 9?",
        "What is 56 ÷ 7?",
        "What is 25 + 38?",
        "What is 91 - 37?",
        "What is 1/2 + 1/4?",
        "What is 3/4 - 1/4?",
    ],
    3: [
        "What is 125 + 347?",
        "What is 234 - 89?",
        "What is 12 × 15?",
        "What is 144 ÷ 12?",
        "What is 456 + 278?",
        "What is 523 - 189?",
        "What is 18 × 13?",
        "What is 168 ÷ 14?",
        "What is 2.5 + 3.7?",
        "What is 8.9 - 4.3?",
        "What is 3/4 + 2/3?",
        "What is 5/6 - 1/2?",
        "Solve: 3 × 4 + 5",
        "Solve: 10 - 2 × 3",
    ],
    4: [
        "Solve for x: x + 5 = 12",
        "Solve for x: 2x = 14",
        "Solve for x: x - 3 = 7",
        "Solve for x: 3x + 2 = 11",
        "Solve for x: 4x - 5 = 15",
        "What is 1/2 + 1/3?",
        "What is 2/5 + 3/10?",
        "What is 3/4 - 1/6?",
        "What is 5/6 × 2/3?",
        "What is 3/5 ÷ 1/4?",
        "If x = 3, what is 2x + 5?",
        "If y = 4, what is 3y - 7?",
    ],
    5: [
        "Solve for x: 2x + 3 = 5x - 4",
        "Solve for x: 3(x + 2) = 15",
        "Solve for x: 2x - 5 = x + 3",
        "Solve for x: 4x + 7 = 3x - 2",
        "Solve for x: 2(x - 3) = x + 5",
        "A number plus 5 equals 12. What is the number?",
        "Twice a number minus 3 equals 11. What is the number?",
        "The sum of a number and 7 is 15. What is the number?",
        "Three times a number plus 2 equals 17. What is the number?",
        "Solve: 2x + 3y = 12, where y = 2. What is x?",
        "If 3x - 4 = 2x + 5, what is x?",
        "A rectangle has length 2x + 3 and width x - 1. If the perimeter is 20, what is x?",
    ]
}


def get_question(difficulty: int, history: List[Dict] = None, 
                use_variation: bool = True) -> str:
    """
    Get an algebra question for the specified difficulty level.
    
    Args:
        difficulty: Difficulty level (1-5)
        history: Previous Q&A history to avoid repetition
        use_variation: Whether to use LLM to generate variations
        
    Returns:
        str: Question text
    """
    # Clamp difficulty to valid range
    difficulty = max(1, min(5, difficulty))
    
    # Get base questions for this difficulty
    questions = ALGEBRA_QUESTIONS.get(difficulty, ALGEBRA_QUESTIONS[1])
    
    # Filter out recently asked questions
    if history:
        recent_questions = [item.get('question', '') for item in history[-5:]]
        questions = [q for q in questions if q not in recent_questions]
        
        # If all questions were used, reset to all questions
        if not questions:
            questions = ALGEBRA_QUESTIONS.get(difficulty, ALGEBRA_QUESTIONS[1])
    
    # Select a random base question
    base_question = random.choice(questions)
    
    # Optionally generate a variation using LLM
    if use_variation and history:
        variation = generate_question_variation(
            base_question, 
            difficulty, 
            history, 
            'algebra'
        )
        if variation and variation != base_question:
            return variation
    
    return base_question


def generate_question_variation_wrapper(base_question: str, difficulty: int, 
                                       history: List[Dict]) -> str:
    """
    Wrapper function for generating question variations.
    
    Args:
        base_question: Base question to vary
        difficulty: Difficulty level
        history: Previous Q&A history
        
    Returns:
        str: Variation of the question
    """
    return generate_question_variation(base_question, difficulty, history, 'algebra')

