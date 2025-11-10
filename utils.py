"""
Utility functions for the Adaptive Question Generation application.
"""

import json
import re
import csv
import os
import random
from typing import Optional, Dict, List, Tuple
from functools import lru_cache
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sklearn_cosine_similarity
import numpy as np


def clamp_difficulty(value):
    """
    Ensure difficulty stays within range 1-5.
    
    Args:
        value: Integer difficulty value
        
    Returns:
        int: Clamped value between 1 and 5
    """
    return max(1, min(5, int(value)))


def parse_llm_json(response_text):
    """
    Parse JSON from LLM response with auto-repair on malformed JSON.
    Attempts to extract and fix common JSON formatting issues.
    
    Args:
        response_text: Raw text response from LLM
        
    Returns:
        dict: Parsed JSON object, or None if parsing fails after retry
    """
    if not response_text:
        return None
    
    # Try direct parsing first
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        pass
    
    # Try to extract JSON from text (may be wrapped in markdown or text)
    json_patterns = [
        r'\{[^{}]*\}',  # Simple JSON object
        r'```json\s*(\{.*?\})\s*```',  # Markdown code block
        r'```\s*(\{.*?\})\s*```',  # Code block without json tag
    ]
    
    for pattern in json_patterns:
        matches = re.findall(pattern, response_text, re.DOTALL)
        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue
    
    # Try to fix common issues and parse
    try:
        # Remove leading/trailing whitespace and newlines
        cleaned = response_text.strip()
        # Find JSON object boundaries
        start = cleaned.find('{')
        end = cleaned.rfind('}')
        if start != -1 and end != -1 and end > start:
            json_str = cleaned[start:end+1]
            # Try to fix unquoted keys
            json_str = re.sub(r'(\w+):', r'"\1":', json_str)
            return json.loads(json_str)
    except (json.JSONDecodeError, ValueError):
        pass
    
    return None


def is_skip_response(answer):
    """
    Detect if the answer indicates the user wants to skip or doesn't know.
    
    Args:
        answer: User's answer string
        
    Returns:
        bool: True if answer indicates skip/don't know
    """
    if not answer:
        return True
    
    answer_lower = answer.lower().strip()
    skip_indicators = [
        'idk', "i don't know", "i dont know", "don't know", "dont know",
        'skip', 'pass', 'next', 'no idea', 'unsure', 'not sure',
        'cant', "can't", 'cannot', 'give up'
    ]
    
    return answer_lower in skip_indicators or any(
        indicator in answer_lower for indicator in skip_indicators
    )


def validate_python_syntax(code):
    """
    Basic Python syntax validation using compile().
    
    Args:
        code: Python code string to validate
        
    Returns:
        tuple: (is_valid: bool, error_message: str or None)
    """
    if not code or not code.strip():
        return False, "Empty code"
    
    try:
        compile(code, '<string>', 'exec')
        return True, None
    except SyntaxError as e:
        return False, f"Syntax error: {e.msg} at line {e.lineno}"
    except Exception as e:
        return False, f"Error: {str(e)}"


def execute_python_code(question: str) -> Optional[str]:
    """
    Extract and execute Python code from a question to get the actual output.
    Handles questions like "What is the output of: print(...)?" or "What is the value of x after: x = 5; x = x + 2?"
    
    Args:
        question: The question text containing Python code
        
    Returns:
        str: The actual output/result of executing the code, or None if execution fails
    """
    if not question:
        return None
    
    import io
    import sys
    import contextlib
    
    # Patterns to extract code from different question formats
    code_patterns = [
        # "What is the output of: print(...)?" or "What is the output of: if ... print(...)?"
        r'(?:output of|result of).*?:\s*(.+?)(?:\?|$)',
        # "What is the value of x after: x = 5; x = x + 2?"
        r'(?:value of|result of).*?after.*?:\s*(.+?)(?:\?|$)',
        # "What does the code 'x = 10' do?" - extract code in quotes
        r"code\s+['\"](.+?)['\"]",
        # Direct code after colon (more greedy to capture multi-line)
        r':\s*(.+?)(?:\?|$)',
    ]
    
    code_to_execute = None
    
    # Try to extract code using patterns
    for pattern in code_patterns:
        match = re.search(pattern, question, re.IGNORECASE | re.DOTALL)
        if match:
            code_to_execute = match.group(1).strip()
            # Remove trailing question mark if present
            code_to_execute = code_to_execute.rstrip('?').strip()
            break
    
    # If no pattern matched, try to find code after ":" or "of:"
    if not code_to_execute:
        # Look for common patterns
        if ':' in question:
            parts = question.split(':', 1)
            if len(parts) > 1:
                potential_code = parts[-1].strip().rstrip('?').strip()
                # Check if it looks like code (contains Python keywords/operators)
                if any(op in potential_code for op in ['=', 'print', 'if', 'for', 'def', '(', '[', '{']):
                    code_to_execute = potential_code
    
    if not code_to_execute:
        return None
    
    # Clean up the code
    # Remove quotes if the entire code is quoted
    if (code_to_execute.startswith("'") and code_to_execute.endswith("'")) or \
       (code_to_execute.startswith('"') and code_to_execute.endswith('"')):
        code_to_execute = code_to_execute[1:-1]
    
    # Handle special cases
    # If it's just a print statement, execute it and capture output
    # If it's an expression, evaluate it
    # If it's assignment(s), execute and return the final value
    
    try:
        # Capture stdout for print statements
        output_buffer = io.StringIO()
        
        # Create a local namespace for variable tracking
        local_namespace = {}
        
        with contextlib.redirect_stdout(output_buffer):
            # Check if question asks about a specific variable value
            var_match = re.search(r'value of (\w+)', question, re.IGNORECASE)
            target_variable = var_match.group(1) if var_match else None
            
            # Try to execute the code
            try:
                # First, try eval for expressions
                result = eval(code_to_execute, {}, local_namespace)
                printed_output = output_buffer.getvalue().strip()
                if printed_output:
                    return printed_output
                else:
                    return str(result)
            except:
                # If eval fails, try exec (for statements like if/else, loops, etc.)
                exec(code_to_execute, {}, local_namespace)
                
                # Check if anything was printed
                printed_output = output_buffer.getvalue().strip()
                if printed_output:
                    # Handle multi-line output (e.g., from loops)
                    # Replace newlines with spaces for single-line answers, or keep as-is
                    return printed_output
                
                # If question asks about a variable value, return that
                if target_variable and target_variable in local_namespace:
                    return str(local_namespace[target_variable])
                
                # Try to find the last assignment or expression result
                # Look for assignments in the code
                assignments = re.findall(r'(\w+)\s*=\s*([^;]+)', code_to_execute)
                if assignments:
                    # Get the last assigned variable
                    last_var, last_expr = assignments[-1]
                    try:
                        # Evaluate the last expression in the namespace
                        last_value = eval(last_expr, {}, local_namespace)
                        return str(last_value)
                    except:
                        # If we can't evaluate, return the variable value if it exists
                        if last_var in local_namespace:
                            return str(local_namespace[last_var])
                
                return None
                
    except SyntaxError as e:
        # Code has syntax errors
        return None
    except Exception as e:
        # Runtime error (TypeError, NameError, etc.)
        # For some questions, this might be expected (e.g., "What is the output of: 3 + [2, 4]?")
        # Return error type as string for comparison
        error_type = type(e).__name__
        return f"<{error_type}: {str(e)}>"
    
    return None


def compute_algebra_answer(question: str) -> Optional[str]:
    """
    Compute the correct answer for a simple algebra question programmatically.
    More reliable than dataset lookup for basic arithmetic.
    
    Args:
        question: The question text
        
    Returns:
        str: The correct answer, or None if cannot compute
    """
    if not question:
        return None
    
    import re
    question_nums = re.findall(r'-?\d+\.?\d*', question)
    if len(question_nums) < 2:
        return None
    
    try:
        num1, num2 = float(question_nums[0]), float(question_nums[1])
        question_lower = question.lower()
        
        # Subtraction - check FIRST (before addition) to avoid conflicts
        if '-' in question:
            minus_pos = question.find('-')
            before_minus = question[:minus_pos].strip()
            after_minus = question[minus_pos+1:].strip()
            if re.search(r'\d', before_minus) and re.search(r'\d', after_minus):
                result = num1 - num2
                return str(int(result) if result.is_integer() else result)
        elif 'minus' in question_lower or 'subtract' in question_lower:
            result = num1 - num2
            return str(int(result) if result.is_integer() else result)
        
        # Addition - check after subtraction
        elif '+' in question or 'plus' in question_lower:
            result = num1 + num2
            return str(int(result) if result.is_integer() else result)
        
        # Multiplication
        elif '×' in question or '*' in question or ('multiply' in question_lower and 'solve for' not in question_lower):
            result = num1 * num2
            return str(int(result) if result.is_integer() else result)
        
        # Division
        elif '÷' in question or ('/' in question and 'divide' in question_lower) or 'divide' in question_lower:
            if num2 != 0:
                result = num1 / num2
                return str(int(result) if result.is_integer() else result)
    
    except Exception:
        return None
    
    return None


def evaluate_algebra_answer_simple(question: str, answer: str) -> Optional[bool]:
    """
    Simple evaluation for basic algebra questions.
    Attempts to extract and compare numeric answers.
    
    Args:
        question: The question text
        answer: Student's answer
        
    Returns:
        bool: True if answer appears correct, False if incorrect, None if cannot determine
    """
    if not question or not answer:
        return None
    
    # Try to extract numbers from question and answer
    # Look for patterns like "What is X + Y?" or "Solve for x: ..."
    
    # Extract all numbers from question
    question_nums = re.findall(r'-?\d+\.?\d*', question)
    answer_nums = re.findall(r'-?\d+\.?\d*', answer)
    
    # If no numbers found, can't evaluate
    if not question_nums or not answer_nums:
        return None
    
    # Try to calculate the expected answer from common patterns
    try:
        question_lower = question.lower()
        operands = [float(n) for n in question_nums[:2]] if len(question_nums) >= 2 else []
        if len(operands) < 2:
            return None
        
        student_answer = float(answer_nums[0])
        expected = None
        
        # Pattern: "What is X + Y?" or "X + Y = ?"
        # Check addition first, but exclude if it's actually subtraction
        if ('+' in question or 'plus' in question_lower) and 'minus' not in question_lower and 'subtract' not in question_lower:
            expected = sum(operands)
            return abs(expected - student_answer) < 0.01
        
        # Pattern: "What is X - Y?" - check subtraction carefully
        # Make sure '-' is an operator, not part of a negative number
        if '-' in question:
            # Find the minus position and verify it's between numbers
            minus_pos = question.find('-')
            before_minus = question[:minus_pos].strip()
            after_minus = question[minus_pos+1:].strip()
            # Check if there are digits before and after the minus
            if re.search(r'\d', before_minus) and re.search(r'\d', after_minus):
                expected = operands[0] - operands[1]
                return abs(expected - student_answer) < 0.01
        elif 'minus' in question_lower or 'subtract' in question_lower:
            # Word-based subtraction
            expected = operands[0] - operands[1]
            return abs(expected - student_answer) < 0.01
        
        # Pattern: "What is X × Y?" or "X * Y"
        # Don't match 'x' if it's in "solve for x"
        if '×' in question or '*' in question or ('multiply' in question_lower and 'solve for' not in question_lower):
            expected = operands[0] * operands[1]
            return abs(expected - student_answer) < 0.01
        
        # Pattern: "What is X ÷ Y?" or "X / Y"
        if '÷' in question or ('/' in question and 'divide' in question_lower) or 'divide' in question_lower:
            if operands[1] == 0:
                return None
            expected = operands[0] / operands[1]
            return abs(expected - student_answer) < 0.01
        
        # Pattern: "Solve for x: ..." - basic linear equations
        if 'solve for' in question.lower() and ('x' in question.lower() or '=' in question):
            # Try simple patterns like "x + 5 = 12"
            equation_match = re.search(r'([\d.]+)\s*([+\-×*/÷])\s*([\d.]+)\s*=\s*([\d.]+)', question)
            if equation_match:
                left = float(equation_match.group(1))
                op = equation_match.group(2)
                right = float(equation_match.group(3))
                result = float(equation_match.group(4))
                
                if op == '+':
                    expected = result - left - right if 'x' in question else result
                elif op == '-':
                    expected = left - right if left == result else result
                elif op in ['×', '*', 'x']:
                    expected = result / (left * right) if (left * right) != 0 else result
                elif op in ['÷', '/']:
                    expected = (left / right) if right != 0 else result
                else:
                    return None
                
                student_answer = float(answer_nums[0])
                return abs(expected - student_answer) < 0.01
        
    except (ValueError, ZeroDivisionError, IndexError):
        return None
    
    # If we can't determine, return None
    return None


def levenshtein_distance(s1: str, s2: str) -> int:
    """
    Calculate Levenshtein distance between two strings.
    
    Args:
        s1: First string
        s2: Second string
        
    Returns:
        int: Levenshtein distance (number of edits needed)
    """
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    
    if len(s2) == 0:
        return len(s1)
    
    previous_row = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    
    return previous_row[-1]


def normalized_levenshtein_similarity(s1: str, s2: str) -> float:
    """
    Calculate normalized similarity (0-1) using Levenshtein distance.
    
    Args:
        s1: First string
        s2: Second string
        
    Returns:
        float: Similarity score between 0.0 and 1.0
    """
    if not s1 and not s2:
        return 1.0
    if not s1 or not s2:
        return 0.0
    
    distance = levenshtein_distance(s1.lower().strip(), s2.lower().strip())
    max_len = max(len(s1), len(s2))
    return 1.0 - (distance / max_len) if max_len > 0 else 0.0


# Global dataset cache
_dataset_cache: Dict[str, List[Dict]] = {}


def load_question_dataset(csv_path: str, subject: str = None) -> List[Dict]:
    """
    Load question-answer dataset from CSV file.
    
    CSV Format:
    - question: Question text
    - expected_answer: Expected answer(s), comma-separated for multiple valid answers
    - subject: algebra or python
    - difficulty: 1-5
    - keywords: Optional comma-separated keywords
    
    Args:
        csv_path: Path to CSV file
        subject: Optional subject filter (algebra/python)
        
    Returns:
        List of dictionaries with dataset entries
    """
    if not os.path.exists(csv_path):
        return []
    
    cache_key = f"{csv_path}:{subject}"
    if cache_key in _dataset_cache:
        return _dataset_cache[cache_key]
    
    dataset = []
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Filter by subject if provided
                if subject and row.get('subject', '').lower() != subject.lower():
                    continue
                
                # Parse expected answers (can be comma-separated)
                expected_answers = [a.strip() for a in row.get('expected_answer', '').split(',') if a.strip()]
                
                # Parse keywords if available
                keywords = [k.strip() for k in row.get('keywords', '').split(',') if k.strip()] if row.get('keywords') else []
                
                entry = {
                    'question': row.get('question', '').strip(),
                    'expected_answers': expected_answers,
                    'subject': row.get('subject', '').strip().lower(),
                    'difficulty': int(row.get('difficulty', 1)) if row.get('difficulty') else 1,
                    'keywords': keywords
                }
                dataset.append(entry)
        
        _dataset_cache[cache_key] = dataset
        return dataset
    except Exception as e:
        print(f"Error loading dataset from {csv_path}: {str(e)}")
        return []


def load_adaptive_dataset(csv_path: str = 'data/adaptive_questioning.csv', sections: List[str] = None) -> List[Dict]:
    """
    Load the new adaptive questioning dataset from CSV file.
    
    CSV Format (semicolon-delimited):
    - Section: Question section (Quantitative, Verbal, Logical Reasoning, GK, Data Interpretation)
    - Question_ID: Unique question identifier
    - Difficulty: Easy, Medium, or Hard
    - Type: Question type/category
    - Question: Question text
    - Option_A, Option_B, Option_C, Option_D: Multiple choice options
    - Correct_Answer: Correct answer (e.g., "B) 4")
    - Explanation: Explanation of the answer
    
    Args:
        csv_path: Path to CSV file
        sections: Optional list of sections to filter by
        
    Returns:
        List of dictionaries with dataset entries
    """
    if not os.path.exists(csv_path):
        print(f"Dataset file not found: {csv_path}")
        return []
    
    cache_key = f"{csv_path}:{','.join(sorted(sections)) if sections else 'all'}"
    if cache_key in _dataset_cache:
        return _dataset_cache[cache_key]
    
    dataset = []
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter=';')
            for row in reader:
                # Filter by sections if provided
                section = row.get('Section', '').strip()
                if sections and section not in sections:
                    continue
                
                # Map difficulty: Easy → 1-2, Medium → 3-4, Hard → 5
                difficulty_str = row.get('Difficulty', 'Easy').strip()
                if difficulty_str == 'Easy':
                    difficulty = random.choice([1, 2])
                elif difficulty_str == 'Medium':
                    difficulty = random.choice([3, 4])
                elif difficulty_str == 'Hard':
                    difficulty = 5
                else:
                    difficulty = 1
                
                # Extract correct answer - format is "B) 4" or similar
                correct_answer_raw = row.get('Correct_Answer', '').strip()
                correct_answer_letter = ''
                correct_answer_value = correct_answer_raw
                
                # Try to extract letter and value
                match = re.match(r'([A-D])\)\s*(.+)', correct_answer_raw)
                if match:
                    correct_answer_letter = match.group(1)
                    correct_answer_value = match.group(2).strip()
                
                entry = {
                    'question_id': row.get('Question_ID', '').strip(),
                    'section': section,
                    'difficulty': difficulty,
                    'difficulty_str': difficulty_str,
                    'type': row.get('Type', '').strip(),
                    'question': row.get('Question', '').strip(),
                    'option_a': row.get('Option_A', '').strip(),
                    'option_b': row.get('Option_B', '').strip(),
                    'option_c': row.get('Option_C', '').strip(),
                    'option_d': row.get('Option_D', '').strip(),
                    'correct_answer_raw': correct_answer_raw,
                    'correct_answer_letter': correct_answer_letter,
                    'correct_answer_value': correct_answer_value,
                    'explanation': row.get('Explanation', '').strip()
                }
                dataset.append(entry)
        
        _dataset_cache[cache_key] = dataset
        print(f"Loaded {len(dataset)} questions from {csv_path}")
        return dataset
    except Exception as e:
        print(f"Error loading adaptive dataset from {csv_path}: {str(e)}")
        import traceback
        traceback.print_exc()
        return []


def get_question_from_dataset(sections: List[str], difficulty: int, history: List[Dict] = None) -> Optional[Dict]:
    """
    Get a question from the adaptive dataset based on selected sections and difficulty.
    Prioritizes by difficulty progression: Easy (1-2) → Medium (3-4) → Hard (5).
    Avoids repeating questions from history.
    
    Args:
        sections: List of section names to select from
        difficulty: Current difficulty level (1-5)
        history: Previous Q&A history to avoid repetition
        
    Returns:
        Dictionary with question data, or None if no suitable question found
    """
    if not sections:
        return None
    
    # Load dataset filtered by sections
    dataset = load_adaptive_dataset(sections=sections)
    if not dataset:
        print("No questions found in dataset")
        return None
    
    # Get list of already asked question IDs from history
    asked_question_ids = set()
    if history:
        for entry in history:
            q_id = entry.get('question_id')
            if q_id:
                asked_question_ids.add(q_id)
    
    # Filter out already asked questions
    available_questions = [q for q in dataset if q['question_id'] not in asked_question_ids]
    
    if not available_questions:
        print("All questions have been asked, resetting pool")
        # If all questions asked, reset and use full dataset
        available_questions = dataset
    
    # Determine difficulty range based on current difficulty
    # Priority: Easy (1-2) first, then Medium (3-4), then Hard (5)
    # But also respect the current difficulty level
    if difficulty <= 2:
        # Start with Easy questions
        target_difficulties = [1, 2]
    elif difficulty <= 4:
        # Use Medium questions
        target_difficulties = [3, 4]
    else:
        # Use Hard questions
        target_difficulties = [5]
    
    # Filter by target difficulty
    difficulty_filtered = [q for q in available_questions if q['difficulty'] in target_difficulties]
    
    # If no questions at target difficulty, expand search
    if not difficulty_filtered:
        difficulty_filtered = available_questions
    
    if not difficulty_filtered:
        return None
    
    # Randomly select a question from filtered list
    selected = random.choice(difficulty_filtered)
    
    return selected


def normalize_question_for_matching(question: str) -> str:
    """
    Normalize a question for better matching by:
    - Removing variable names (replace with placeholders)
    - Normalizing operators and spacing
    - Standardizing common patterns
    
    Args:
        question: The question text
        
    Returns:
        Normalized question string
    """
    if not question:
        return ""
    
    normalized = question.lower().strip()
    
    # For Python code questions, normalize code patterns
    # Replace variable names with placeholders (but keep common ones like x, y, i)
    # This helps match "if x < 5" with "if 5 > 3" by focusing on structure
    
    # Normalize spacing around operators
    normalized = re.sub(r'\s*([+\-*/=<>!]+)\s*', r' \1 ', normalized)
    
    # Normalize quotes (single vs double)
    normalized = re.sub(r"['\"]", '"', normalized)
    
    # For code output questions, extract and normalize the code part
    if 'output' in normalized or 'print' in normalized:
        # Try to extract code portion
        code_match = re.search(r':\s*(.+?)(?:\?|$)', normalized)
        if code_match:
            code_part = code_match.group(1)
            # Normalize variable names in code (replace with VAR)
            # But keep numbers and strings as-is
            code_part = re.sub(r'\b([a-z_][a-z0-9_]*)\b', 'VAR', code_part)
            # Keep string literals
            code_part = re.sub(r'VAR\s*=\s*["\']([^"\']+)["\']', r'VAR="STRING"', code_part)
            normalized = normalized.replace(code_match.group(1), code_part)
    
    # Remove extra whitespace
    normalized = ' '.join(normalized.split())
    
    return normalized


def find_expected_answer(question: str, dataset: List[Dict], threshold: float = 0.6) -> Optional[Dict]:
    """
    Find the best matching question in dataset and return its expected answer(s).
    Uses fuzzy matching with improved normalization to handle variations in question wording.
    
    Args:
        question: The question text to match
        dataset: List of dataset entries
        threshold: Minimum similarity threshold for matching (0-1)
        
    Returns:
        Dictionary with expected_answers, or None if no good match found
    """
    if not dataset:
        return None
    
    question_lower = question.lower().strip()
    question_normalized = normalize_question_for_matching(question)
    
    best_match = None
    best_similarity = 0.0
    
    for entry in dataset:
        entry_question = entry['question'].lower().strip()
        entry_normalized = normalize_question_for_matching(entry['question'])
        
        # 1. Exact match (case-insensitive)
        if question_lower == entry_question:
            return entry
        
        # 2. Normalized exact match
        if question_normalized and entry_normalized and question_normalized == entry_normalized:
            return entry
        
        # 3. Calculate multiple similarity metrics
        similarities = []
        
        # Text similarity (original)
        text_sim = calculate_text_similarity(question, entry['question'])
        similarities.append(text_sim)
        
        # Normalized text similarity
        if question_normalized and entry_normalized:
            norm_sim = calculate_text_similarity(question_normalized, entry_normalized)
            similarities.append(norm_sim)
        
        # Levenshtein similarity (normalized)
        if question_normalized and entry_normalized:
            lev_sim = normalized_levenshtein_similarity(question_normalized, entry_normalized)
            similarities.append(lev_sim)
        
        # Keyword matching if available
        if entry.get('keywords'):
            question_words = set(re.findall(r'\w+', question_lower))
            keyword_words = set([k.lower() for k in entry['keywords']])
            if keyword_words:
                keyword_overlap = len(question_words.intersection(keyword_words)) / len(keyword_words.union(question_words))
                similarities.append(keyword_overlap * 0.9)  # Slightly higher weight
        
        # Use the maximum similarity from all methods
        similarity = max(similarities) if similarities else 0.0
        
        # Check if this is a better match
        if similarity > best_similarity:
            best_similarity = similarity
            best_match = entry
    
    # Return match if above threshold (lowered from 0.7 to 0.6 for better matching)
    if best_similarity >= threshold:
        return best_match
    
    return None


def calculate_text_similarity(text1: str, text2: str) -> float:
    """
    Calculate semantic similarity between two texts using word overlap and length similarity.
    Returns a score between 0.0 and 1.0.
    
    Args:
        text1: First text string
        text2: Second text string
        
    Returns:
        float: Similarity score between 0.0 and 1.0
    """
    if not text1 or not text2:
        return 0.0
    
    # Normalize texts
    text1_lower = text1.lower().strip()
    text2_lower = text2.lower().strip()
    
    # Exact match
    if text1_lower == text2_lower:
        return 1.0
    
    # Split into words
    words1 = set(re.findall(r'\w+', text1_lower))
    words2 = set(re.findall(r'\w+', text2_lower))
    
    if not words1 or not words2:
        # Check character-level similarity for very short strings
        if len(text1_lower) == 0 or len(text2_lower) == 0:
            return 0.0
        common_chars = sum(1 for c in text1_lower if c in text2_lower)
        max_len = max(len(text1_lower), len(text2_lower))
        return common_chars / max_len if max_len > 0 else 0.0
    
    # Jaccard similarity (word overlap)
    intersection = words1.intersection(words2)
    union = words1.union(words2)
    jaccard = len(intersection) / len(union) if union else 0.0
    
    # Word order similarity (simple)
    words1_list = [w for w in re.findall(r'\w+', text1_lower)]
    words2_list = [w for w in re.findall(r'\w+', text2_lower)]
    
    # Check if key words match
    key_words1 = {w for w in words1_list if len(w) > 2}
    key_words2 = {w for w in words2_list if len(w) > 2}
    key_overlap = len(key_words1.intersection(key_words2)) / len(key_words1.union(key_words2)) if key_words1.union(key_words2) else 0.0
    
    # Combine metrics
    similarity = (jaccard * 0.6 + key_overlap * 0.4)
    
    # Boost for partial matches of important terms
    if any(word in text2_lower for word in ['int', 'str', 'float', 'bool', 'list', 'dict', 'tuple']):
        if any(word in text1_lower for word in ['int', 'str', 'float', 'bool', 'list', 'dict', 'tuple']):
            similarity = max(similarity, 0.7)
    
    return min(1.0, similarity)


def calculate_cosine_similarity(text1: str, text2: str) -> float:
    """
    Calculate cosine similarity between two texts using TF-IDF vectorization.
    Returns a score between 0.0 (completely different) and 1.0 (identical).
    
    Args:
        text1: First text string
        text2: Second text string
        
    Returns:
        float: Cosine similarity score between 0.0 and 1.0
    """
    if not text1 or not text2:
        return 0.0
    
    # Handle identical strings
    if text1.strip().lower() == text2.strip().lower():
        return 1.0
    
    try:
        # Create TF-IDF vectorizer
        vectorizer = TfidfVectorizer(lowercase=True, token_pattern=r'(?u)\b\w+\b')
        
        # Fit and transform both texts
        tfidf_matrix = vectorizer.fit_transform([text1, text2])
        
        # Calculate cosine similarity
        similarity = sklearn_cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        
        # Ensure the result is in [0, 1] range (should already be, but just in case)
        return float(max(0.0, min(1.0, similarity)))
    except Exception as e:
        # Fallback to simple word overlap if TF-IDF fails
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        if not words1 or not words2:
            return 0.0
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        return len(intersection) / len(union) if union else 0.0


def evaluate_answer_cosine(user_answer: str, correct_answer: str, all_options: Dict[str, str] = None, correct_answer_letter: str = None) -> float:
    """
    Evaluate user's answer using binary grading for multiple-choice or cosine similarity for free-form text.
    
    - Multiple-choice (A/B/C/D): Binary grading - 1.0 if correct, 0.0 if wrong
    - Free-form text: Relative grading using cosine similarity (0.0-1.0)
    
    Args:
        user_answer: User's answer (could be 'A', 'B', 'C', 'D', or free-form text)
        correct_answer: The correct answer value (text, not the letter)
        all_options: Optional dict of all options {'A': 'text', 'B': 'text', etc.}
        correct_answer_letter: Optional correct answer letter (A/B/C/D) for exact match checking
        
    Returns:
        float: Score between 0.0 and 1.0
    """
    if not user_answer or not correct_answer:
        return 0.0
    
    user_answer = user_answer.strip()
    correct_answer = correct_answer.strip()
    
    # Check if user provided a letter choice (A, B, C, D) - BINARY GRADING
    if user_answer.upper() in ['A', 'B', 'C', 'D'] and all_options and correct_answer_letter:
        # Multiple-choice: Binary grading - either 100% or 0%
        if user_answer.upper() == correct_answer_letter.upper():
            return 1.0  # Correct option selected
        else:
            return 0.0  # Wrong option selected
    
    # Free-form text answer - RELATIVE GRADING using cosine similarity
    user_answer_text = user_answer
    
    # Check for exact text match first (case-insensitive)
    if user_answer_text.strip().lower() == correct_answer.strip().lower():
        return 1.0
    
    # Calculate cosine similarity between user's answer and correct answer
    similarity = calculate_cosine_similarity(user_answer_text, correct_answer)
    
    return similarity


def evaluate_semantic_similarity(question: str, answer: str, expected_keywords: list = None, 
                                 dataset_path: str = None, subject: str = None) -> int:
    """
    Evaluate semantic similarity of answer using CSV dataset and multiple similarity metrics.
    Returns a score from 1-5 based on semantic similarity.
    
    Args:
        question: The question text
        answer: Student's answer
        expected_keywords: Optional list of expected keywords/concepts (legacy support)
        dataset_path: Optional path to CSV dataset file
        subject: Optional subject type (python/algebra) for dataset filtering
        
    Returns:
        int: Score from 1 (very poor) to 5 (excellent/exact match)
    """
    if not answer or not answer.strip():
        return 1
    
    answer_lower = answer.lower().strip()
    answer_clean = answer.strip()
    
    # Try to load dataset if path provided
    dataset = None
    expected_answers_list = []
    
    if dataset_path:
        dataset = load_question_dataset(dataset_path, subject)
        if dataset:
            match = find_expected_answer(question, dataset, threshold=0.6)
            if match and match.get('expected_answers'):
                expected_answers_list = match['expected_answers']
    
    # If no dataset match, try default dataset paths
    if not expected_answers_list:
        # Get base directory (where app.py is)
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        default_paths = [
            'data/python_questions_dataset.csv',
            'data/algebra_questions_dataset.csv',
            os.path.join(base_dir, 'data', 'python_questions_dataset.csv'),
            os.path.join(base_dir, 'data', 'algebra_questions_dataset.csv'),
            os.path.join(os.path.dirname(__file__), '..', 'data', 'python_questions_dataset.csv'),
            os.path.join(os.path.dirname(__file__), '..', 'data', 'algebra_questions_dataset.csv'),
        ]
        
        for path in default_paths:
            if os.path.exists(path):
                dataset = load_question_dataset(path, subject)
                if dataset:
                    match = find_expected_answer(question, dataset, threshold=0.6)
                    if match and match.get('expected_answers'):
                        expected_answers_list = match['expected_answers']
                        break
    
    # If we have expected answers from dataset, compare against them
    if expected_answers_list:
        max_similarity = 0.0
        
        for expected in expected_answers_list:
            expected_lower = expected.lower().strip()
            expected_clean = expected.strip()
            
            # Normalize whitespace and newlines for comparison
            answer_normalized = ' '.join(answer_clean.split())
            expected_normalized = ' '.join(expected_clean.split())
            
            # For algebraic expressions, also normalize spacing around operators
            # Remove spaces around +, -, =, etc. for better comparison
            import re as re_module
            answer_algebraic = re_module.sub(r'\s*([+\-=])\s*', r'\1', answer_normalized)
            expected_algebraic = re_module.sub(r'\s*([+\-=])\s*', r'\1', expected_normalized)
            
            # 1. Exact match (case-insensitive)
            if answer_lower == expected_lower:
                return 5
            
            # 2. Exact match after normalization (handles spacing differences)
            if answer_normalized.lower() == expected_normalized.lower():
                return 5
            
            # 2b. Exact match after algebraic normalization (handles operator spacing)
            if answer_algebraic.lower() == expected_algebraic.lower():
                return 5
            
            # 3. Levenshtein similarity
            lev_sim = normalized_levenshtein_similarity(answer_clean, expected_clean)
            max_similarity = max(max_similarity, lev_sim)
            
            # 4. Text similarity (word-based)
            text_sim = calculate_text_similarity(answer_clean, expected_clean)
            max_similarity = max(max_similarity, text_sim)
            
            # 5. Check for numeric equivalence (5 = 5.0 = 5/1)
            try:
                # Try to convert both to numbers
                answer_num = None
                expected_num = None
                
                # Remove quotes if present
                answer_no_quotes = answer_clean.strip("'\"")
                expected_no_quotes = expected_clean.strip("'\"")
                
                try:
                    answer_num = float(answer_no_quotes)
                except:
                    pass
                
                try:
                    expected_num = float(expected_no_quotes)
                except:
                    pass
                
                if answer_num is not None and expected_num is not None:
                    if abs(answer_num - expected_num) < 0.01:
                        max_similarity = max(max_similarity, 1.0)
                    elif abs(answer_num - expected_num) / max(abs(expected_num), 1) < 0.1:
                        max_similarity = max(max_similarity, 0.9)  # Very close
            except:
                pass
            
            # 6. Partial word matching for longer answers
            answer_words = set(re.findall(r'\w+', answer_lower))
            expected_words = set(re.findall(r'\w+', expected_lower))
            
            if expected_words:
                word_overlap = len(answer_words.intersection(expected_words)) / len(expected_words)
                # Boost if key words match
                if len(answer_words.intersection(expected_words)) >= len(expected_words) * 0.8:
                    max_similarity = max(max_similarity, 0.85)
                else:
                    max_similarity = max(max_similarity, word_overlap * 0.7)
    else:
        # Fallback to keyword-based evaluation if no dataset
        expected_concepts = expected_keywords or []
        
        # Extract concepts from question (legacy logic)
        question_lower = question.lower()
        
        if 'data type' in question_lower or 'type' in question_lower:
            var_match = re.search(r'x\s*=\s*([^?]+)', question)
            if var_match:
                value = var_match.group(1).strip()
                if value.isdigit() or (value.startswith('-') and value[1:].isdigit()):
                    expected_concepts.extend(['int', 'integer'])
                elif '.' in value and value.replace('.', '').replace('-', '').isdigit():
                    expected_concepts.extend(['float'])
                elif value.startswith("'") or value.startswith('"'):
                    expected_concepts.extend(['str', 'string'])
        
        if 'output' in question_lower or 'print' in question_lower:
            if 'max(' in question_lower:
                nums_match = re.search(r'\[([^\]]+)\]', question)
                if nums_match:
                    nums_str = nums_match.group(1)
                    nums = [int(n.strip()) for n in nums_str.split(',') if n.strip().isdigit()]
                    if nums:
                        expected_concepts.append(str(max(nums)))
            elif 'round(' in question_lower:
                round_match = re.search(r'round\(([^,]+)', question)
                if round_match:
                    num_str = round_match.group(1).strip()
                    try:
                        num = float(num_str)
                        expected_concepts.append(str(round(num)))
                    except:
                        pass
        
        # Calculate similarity with expected concepts
        max_similarity = 0.0
        for keyword in expected_concepts:
            if keyword:
                similarity = calculate_text_similarity(keyword.lower(), answer_lower)
                max_similarity = max(max_similarity, similarity)
                
                lev_sim = normalized_levenshtein_similarity(keyword, answer_clean)
                max_similarity = max(max_similarity, lev_sim)
        
        # Word overlap
        answer_words = set(re.findall(r'\w+', answer_lower))
        keyword_words = set()
        for kw in expected_concepts:
            keyword_words.update(re.findall(r'\w+', kw.lower()))
        
        if keyword_words:
            word_overlap = len(answer_words.intersection(keyword_words)) / len(keyword_words.union(answer_words)) if keyword_words.union(answer_words) else 0
            max_similarity = max(max_similarity, word_overlap)
    
    # Map similarity to 1-5 score with stricter thresholds
    # For code output questions, require even higher similarity
    is_code_output = 'output' in question.lower() or 'print' in question.lower()
    if is_code_output:
        # Stricter for code output - need very high match
        if max_similarity >= 0.98:
            return 5  # Excellent - exact or near-exact match
        elif max_similarity >= 0.85:
            return 4  # Good - close match
        elif max_similarity >= 0.65:
            return 3  # Moderate - partial understanding
        elif max_similarity >= 0.45:
            return 2  # Poor - some relevance but wrong
        else:
            return 1  # Very poor - no clear relation
    else:
        # Regular questions - slightly stricter than before
        if max_similarity >= 0.98:
            return 5  # Excellent - exact or near-exact match
        elif max_similarity >= 0.82:
            return 4  # Good - close match with minor differences
        elif max_similarity >= 0.62:
            return 3  # Moderate - partial understanding, some correct elements
        elif max_similarity >= 0.42:
            return 2  # Poor - some relevant concepts but mostly incorrect
        elif max_similarity >= 0.22:
            return 2  # Very poor - minimal relation
        else:
            return 1  # Extremely poor - no clear relation


def score_to_correctness(score: float) -> bool:
    """
    Convert semantic similarity score (0.0-1.0 continuous or 1-5 discrete) to binary correctness.
    
    Args:
        score: Semantic similarity score (0.0-1.0 continuous or 1-5 discrete for backward compatibility)
        
    Returns:
        bool: True if score >= threshold (0.7 for continuous, 3 for discrete), False otherwise
    """
    # Handle both continuous (0.0-1.0) and discrete (1-5) scores
    if score <= 1.0:
        # Continuous score: threshold is 0.7
        return score >= 0.7
    else:
        # Discrete score: threshold is 3
        return score >= 3


def score_to_difficulty_adjustment(score: int, current_difficulty: int) -> int:
    """
    Determine difficulty adjustment based on semantic similarity score.
    
    Args:
        score: Semantic similarity score (1-5)
        current_difficulty: Current difficulty level (1-5)
        
    Returns:
        int: Suggested next difficulty level (1-5)
    """
    if score >= 4:
        # Good performance - increase difficulty
        return clamp_difficulty(current_difficulty + 1)
    elif score == 3:
        # Moderate - maintain current difficulty
        return current_difficulty
    else:
        # Poor performance - decrease difficulty
        return clamp_difficulty(max(1, current_difficulty - 1))


def score_to_difficulty_adjustment_conservative(score: float, current_difficulty: int) -> int:
    """
    Conservative difficulty adjustment that prevents jumps after failures.
    Works with both continuous (0.0-1.0) and discrete (1-5) scores.
    After wrong answer at difficulty 1, ensures next question is 1-2, never 3+.
    
    Args:
        score: Semantic similarity score (0.0-1.0 continuous or 1-5 discrete)
        current_difficulty: Current difficulty level (1-5)
        
    Returns:
        int: Suggested next difficulty level (1-5)
    """
    # Convert continuous score to discrete equivalents for decision making
    if score <= 1.0:
        # Continuous score (0.0-1.0)
        if score >= 0.95:  # Perfect or near-perfect match (95%+)
            discrete_score = 5  # Excellent
        elif score >= 0.85:
            discrete_score = 4  # Good
        elif score >= 0.7:
            discrete_score = 3  # Moderate
        elif score >= 0.5:
            discrete_score = 2  # Poor
        else:
            discrete_score = 1  # Very poor
    else:
        # Already discrete (1-5)
        discrete_score = int(score)
    
    # Use discrete score for difficulty adjustment
    if discrete_score >= 5:
        # Excellent (95%+) - always increase difficulty
        return clamp_difficulty(current_difficulty + 1)
    elif discrete_score >= 4:
        # Good (85-94%) - increase difficulty if current is low or medium
        if current_difficulty <= 3:
            return clamp_difficulty(current_difficulty + 1)
        else:
            return current_difficulty
    elif discrete_score == 3:
        # Moderate - maintain, but if at difficulty 1, stay at 1
        if current_difficulty == 1:
            return 1
        return current_difficulty
    else:
        # Poor performance (score 1-2) - decrease difficulty more aggressively
        if current_difficulty == 1:
            # Stay at 1 if already at lowest
            return 1
        elif current_difficulty == 2:
            # Drop to 1 after failure at level 2
            return 1
        else:
            # Drop by at least 1, more if score is 1
            drop = 2 if discrete_score == 1 else 1
            return clamp_difficulty(max(1, current_difficulty - drop))

