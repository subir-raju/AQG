"""
Utility functions for the Adaptive Question Generation application.
"""

import json
import re
import csv
import os
from typing import Optional, Dict, List, Tuple
from functools import lru_cache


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
        # Pattern: "What is X + Y?" or "X + Y = ?"
        if '+' in question or 'plus' in question.lower():
            operands = [float(n) for n in question_nums[:2]]
            expected = sum(operands)
            student_answer = float(answer_nums[0])
            return abs(expected - student_answer) < 0.01
        
        # Pattern: "What is X - Y?"
        if '-' in question or 'minus' in question.lower() or 'subtract' in question.lower():
            operands = [float(n) for n in question_nums[:2]]
            expected = operands[0] - operands[1] if len(operands) >= 2 else None
            if expected is None:
                return None
            student_answer = float(answer_nums[0])
            return abs(expected - student_answer) < 0.01
        
        # Pattern: "What is X × Y?" or "X * Y"
        if '×' in question or '*' in question or 'x' in question.lower() or 'multiply' in question.lower():
            operands = [float(n) for n in question_nums[:2]]
            expected = operands[0] * operands[1] if len(operands) >= 2 else None
            if expected is None:
                return None
            student_answer = float(answer_nums[0])
            return abs(expected - student_answer) < 0.01
        
        # Pattern: "What is X ÷ Y?" or "X / Y"
        if '÷' in question or '/' in question or 'divide' in question.lower():
            operands = [float(n) for n in question_nums[:2]]
            if len(operands) < 2 or operands[1] == 0:
                return None
            expected = operands[0] / operands[1]
            student_answer = float(answer_nums[0])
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


def find_expected_answer(question: str, dataset: List[Dict], threshold: float = 0.7) -> Optional[Dict]:
    """
    Find the best matching question in dataset and return its expected answer(s).
    Uses fuzzy matching to handle variations in question wording.
    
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
    best_match = None
    best_similarity = 0.0
    
    for entry in dataset:
        entry_question = entry['question'].lower().strip()
        
        # Exact match
        if question_lower == entry_question:
            return entry
        
        # Calculate similarity
        similarity = calculate_text_similarity(question, entry['question'])
        
        # Also check keyword matching if available
        if entry.get('keywords'):
            question_words = set(re.findall(r'\w+', question_lower))
            keyword_words = set([k.lower() for k in entry['keywords']])
            keyword_overlap = len(question_words.intersection(keyword_words)) / len(keyword_words.union(question_words)) if keyword_words else 0
            similarity = max(similarity, keyword_overlap * 0.8)
        
        # Check if this is a better match
        if similarity > best_similarity:
            best_similarity = similarity
            best_match = entry
    
    # Return match if above threshold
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
            
            # 1. Exact match (case-insensitive)
            if answer_lower == expected_lower:
                return 5
            
            # 2. Exact match after normalization (handles spacing differences)
            if answer_normalized.lower() == expected_normalized.lower():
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


def score_to_correctness(score: int) -> bool:
    """
    Convert semantic similarity score (1-5) to binary correctness for compatibility.
    
    Args:
        score: Semantic similarity score (1-5)
        
    Returns:
        bool: True if score >= 3 (moderate or better), False otherwise
    """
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


def score_to_difficulty_adjustment_conservative(score: int, current_difficulty: int) -> int:
    """
    Conservative difficulty adjustment that prevents jumps after failures.
    After wrong answer at difficulty 1, ensures next question is 1-2, never 3+.
    
    Args:
        score: Semantic similarity score (1-5)
        current_difficulty: Current difficulty level (1-5)
        
    Returns:
        int: Suggested next difficulty level (1-5)
    """
    if score >= 5:
        # Excellent - can increase by 1
        return clamp_difficulty(current_difficulty + 1)
    elif score >= 4:
        # Good - increase only if current difficulty is low
        if current_difficulty <= 2:
            return clamp_difficulty(current_difficulty + 1)
        else:
            return current_difficulty
    elif score == 3:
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
            drop = 2 if score == 1 else 1
            return clamp_difficulty(max(1, current_difficulty - drop))

