"""
Python programming question bank and LLM-based question generation.
"""

import random
from typing import Optional, List, Dict
from llm_client import generate_question_variation, generate_python_question


# Predefined Python question bank organized by difficulty (1-5)
PYTHON_QUESTIONS = {
    1: [
        "What is the output of: print(5 + 3)?",
        "What is the output of: print('Hello' + 'World')?",
        "What does the code 'x = 10' do?",
        "What is the value of x after: x = 5; x = x + 2?",
        "What is the output of: print(2 * 4)?",
        "What is the output of: print('Python')?",
        "What is the data type of: x = 5?",
        "What is the data type of: name = 'Alice'?",
        "What is the output of: print(10 / 2)?",
        "What is the output of: print(3 ** 2)?",
    ],
    2: [
        "What is the output of: if 5 > 3: print('Yes') else: print('No')?",
        "What is the output of: for i in range(3): print(i)?",
        "What is the output of: x = 'hello'; print(x.upper())?",
        "What is the output of: numbers = [1, 2, 3]; print(len(numbers))?",
        "What is the output of: x = 10; if x > 5: print('Big')?",
        "What is the output of: for i in range(1, 4): print(i)?",
        "What is the output of: text = 'Python'; print(text[0])?",
        "What is the output of: x = [1, 2, 3]; print(x[1])?",
        "What is the output of: i = 0; while i < 3: print(i); i += 1?",
        "What is the output of: name = 'Alice'; print(f'Hello {name}')?",
    ],
    3: [
        "Write a function called add that takes two numbers and returns their sum.",
        "What is the output of: def square(x): return x*x; print(square(5))?",
        "What is the output of: numbers = [1, 2, 3, 4]; print(sum(numbers))?",
        "What is the output of: data = {'name': 'Alice', 'age': 25}; print(data['name'])?",
        "Write a function that checks if a number is even.",
        "What is the output of: numbers = [1, 2, 3]; numbers.append(4); print(numbers)?",
        "What is the output of: def greet(name): return f'Hello {name}'; print(greet('Bob'))?",
        "What is the output of: x = [1, 2, 3]; y = x.copy(); y.append(4); print(x)?",
        "Write code to find the maximum value in a list [5, 2, 8, 1, 9].",
        "What is the output of: items = {'a': 1, 'b': 2}; print(list(items.keys()))?",
    ],
    4: [
        "Write a list comprehension that squares all numbers from 1 to 10.",
        "Write a function with try/except that divides two numbers safely.",
        "What is the output of: [x*2 for x in range(5) if x > 1]?",
        "Write code to read a file 'data.txt' and print its first line.",
        "Write a function that handles a KeyError exception when accessing a dictionary.",
        "What is the output of: result = [x for x in range(10) if x % 2 == 0]?",
        "Write code using 'with' statement to write 'Hello' to a file 'output.txt'.",
        "Write a function that raises a ValueError if the input is negative.",
        "What is the output of: data = {'a': [1, 2], 'b': [3, 4]}; print([x for sublist in data.values() for x in sublist])?",
        "Write code to count occurrences of each character in a string using a dictionary.",
    ],
    5: [
        "Write a class called 'Person' with attributes 'name' and 'age', and a method 'introduce()'.",
        "Write a decorator that prints 'Before' and 'After' around a function call.",
        "Write a generator function that yields squares of numbers from 1 to n.",
        "Write a class with __str__ method that returns a formatted string representation.",
        "Write code using a context manager (class with __enter__ and __exit__) to handle file operations.",
        "Write a function using *args and **kwargs that can accept any number of arguments.",
        "Write a class that inherits from a base class and overrides a method.",
        "Write a generator expression that yields all even numbers from 1 to 20.",
        "Write code using itertools to find all combinations of 2 items from a list [1, 2, 3, 4].",
        "Write a metaclass that adds a 'created_at' attribute to any class that uses it.",
    ]
}


def get_question(difficulty: int, history: List[Dict] = None, 
                use_variation: bool = True, use_llm_generation: bool = False) -> str:
    """
    Get a Python question for the specified difficulty level.
    
    Args:
        difficulty: Difficulty level (1-5)
        history: Previous Q&A history to avoid repetition
        use_variation: Whether to use LLM to generate variations of base questions
        use_llm_generation: Whether to generate completely new questions using LLM
        
    Returns:
        str: Question text
    """
    # Clamp difficulty to valid range
    difficulty = max(1, min(5, difficulty))
    
    # Option 1: Generate completely new question using LLM (if enabled)
    if use_llm_generation:
        llm_question = generate_python_question(difficulty, history or [])
        if llm_question:
            return llm_question
    
    # Option 2: Use predefined questions with optional variations
    questions = PYTHON_QUESTIONS.get(difficulty, PYTHON_QUESTIONS[1])
    
    # Filter out recently asked questions
    if history:
        recent_questions = [item.get('question', '') for item in history[-5:]]
        questions = [q for q in questions if q not in recent_questions]
        
        # If all questions were used, reset to all questions
        if not questions:
            questions = PYTHON_QUESTIONS.get(difficulty, PYTHON_QUESTIONS[1])
    
    # Select a random base question
    base_question = random.choice(questions)
    
    # Optionally generate a variation using LLM
    if use_variation and history:
        variation = generate_question_variation(
            base_question, 
            difficulty, 
            history, 
            'python'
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
    return generate_question_variation(base_question, difficulty, history, 'python')

