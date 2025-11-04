"""
LLM API client for Llama 3.2 integration.
Handles question generation, answer evaluation, and question variations.
"""

import os
import requests
import logging
from typing import Dict, List, Optional
from dotenv import load_dotenv
from utils import parse_llm_json, clamp_difficulty
from python_context import PYTHON_CONTEXT

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

LLM_API_BASE = os.getenv('LLM_API_BASE', 'https://gptlab.rd.tuni.fi/students/ollama/v1')
LLM_API_KEY = os.getenv('LLM_API_KEY', '')
LLM_MODEL = os.getenv('LLM_MODEL', 'llama3.2:latest')

# Try alternative endpoint if main one fails
ENDPOINT_PATHS = ['/chat/completions', '/api/chat', '/v1/chat/completions', '/api/generate']

logger.info(f"LLM API Configuration:")
logger.info(f"  Base URL: {LLM_API_BASE}")
logger.info(f"  Model: {LLM_MODEL}")
logger.info(f"  API Key present: {bool(LLM_API_KEY)}")
logger.info(f"  API Key length: {len(LLM_API_KEY) if LLM_API_KEY else 0}")


def _call_llm(prompt: str, max_tokens: int = 500) -> Optional[str]:
    """
    Make API call to LLM.
    
    Args:
        prompt: Prompt text to send to LLM
        max_tokens: Maximum tokens in response
        
    Returns:
        str: LLM response text, or None if error
    """
    logger.info("=== Starting LLM API Call ===")
    logger.info(f"Prompt length: {len(prompt)} characters")
    logger.info(f"Max tokens: {max_tokens}")
    
    try:
        headers = {
            'Authorization': f'Bearer {LLM_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'model': LLM_MODEL,
            'messages': [
                {'role': 'user', 'content': prompt}
            ],
            'max_tokens': max_tokens,
            'temperature': 0.7
        }
        
        logger.info(f"Request headers: {list(headers.keys())}")
        logger.info(f"Request data keys: {list(data.keys())}")
        logger.info(f"Model: {data['model']}")
        logger.info(f"Messages count: {len(data['messages'])}")
        
        # Try different endpoint paths
        endpoint_tried = None
        response = None
        last_error = None
        
        for endpoint_path in ENDPOINT_PATHS:
            try:
                endpoint_tried = endpoint_path
                full_url = f'{LLM_API_BASE.rstrip("/")}{endpoint_path}'
                logger.info(f"Trying endpoint: {full_url}")
                
                response = requests.post(
                    full_url,
                    headers=headers,
                    json=data,
                    timeout=30
                )
                
                logger.info(f"Response status: {response.status_code}")
                logger.info(f"Response headers: {dict(response.headers)}")
                logger.info(f"Response Content-Type: {response.headers.get('Content-Type', 'N/A')}")
                
                # If we get a 200 or 404, stop trying other endpoints
                if response.status_code in [200, 404]:
                    logger.info(f"Got {response.status_code}, stopping endpoint search")
                    break
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request exception for {endpoint_path}: {str(e)}")
                last_error = e
                continue
        
        if response is None:
            logger.error(f"Failed to connect to LLM API. Last error: {last_error}")
            return None
        
        # Check if response is HTML (error page)
        content_type = response.headers.get('Content-Type', '').lower()
        response_text_start = response.text.strip()[:100] if response.text else ""
        
        logger.info(f"Response text preview (first 100 chars): {response_text_start}")
        
        if 'html' in content_type or response.text.strip().startswith('<!'):
            logger.error(f"LLM API returned HTML instead of JSON!")
            logger.error(f"Status: {response.status_code}")
            logger.error(f"Content-Type: {content_type}")
            logger.error(f"Response preview (first 500 chars):\n{response.text[:500]}")
            return None
        
        if response.status_code == 200:
            try:
                logger.info("Attempting to parse JSON response...")
                result = response.json()
                logger.info(f"JSON parsed successfully. Keys: {list(result.keys())}")
                
                # Handle different response formats
                if 'choices' in result:
                    content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                    logger.info(f"Extracted content length: {len(content)} characters")
                    return content
                elif 'response' in result:
                    logger.info("Found 'response' key in result")
                    return result['response']
                elif 'message' in result:
                    logger.info("Found 'message' key in result")
                    return result['message']
                else:
                    logger.warning(f"Unexpected response format. Keys: {list(result.keys())}")
                    logger.warning(f"Full response: {result}")
                    return None
                    
            except ValueError as json_error:
                logger.error(f"Failed to parse JSON response: {str(json_error)}")
                logger.error(f"Response text (first 500 chars):\n{response.text[:500]}")
                return None
        else:
            logger.error(f"LLM API error: Status {response.status_code}")
            logger.error(f"Response (first 500 chars):\n{response.text[:500]}")
            return None
            
    except requests.exceptions.RequestException as e:
        logger.error(f"Request error calling LLM: {str(e)}", exc_info=True)
        return None
    except Exception as e:
        logger.error(f"Error calling LLM: {str(e)}", exc_info=True)
        return None


def evaluate_with_llm_judge(question: str, answer: str, expected_output: Optional[str] = None,
                            subject: str = 'python', history: List[Dict] = None) -> Optional[Dict]:
    """
    Evaluate answer using vRAG-Eval style LLM judge system.
    Assesses correctness, completeness, and honesty.
    
    Args:
        question: The question that was asked
        answer: Learner's answer
        expected_output: Optional expected output/answer (if known from dataset)
        subject: Subject type ('algebra' or 'python')
        history: Previous Q&A history
        
    Returns:
        dict with keys: similarity_score (int 1-5), correctness (bool), completeness (float 0-1),
        honesty (float 0-1), rationale (str), micro_feedback (str)
        Returns None if evaluation fails
    """
    # Build history context
    history_context = ""
    if history:
        recent_history = history[-3:]
        history_context = "\nRecent history:\n"
        for item in recent_history:
            history_context += f"Q: {item.get('question', '')}\n"
            history_context += f"A: {item.get('answer', '')}\n"
            history_context += f"Score: {item.get('similarity_score', 'N/A')}/5\n\n"
    
    # Extract expected output if question contains executable code
    if not expected_output and subject == 'python':
        # Try to infer expected output from question
        if 'output' in question.lower() or 'print' in question.lower():
            # Extract code snippet
            import re
            code_match = re.search(r'(?:print|output).*?:?\s*(.+)', question)
            if code_match:
                expected_output = f"[Expected output from: {code_match.group(1)}]"
    
    if subject == 'python':
        judge_prompt = f"""You are an expert Python programming tutor acting as an evaluation judge. Your task is to rigorously assess a student's answer across three dimensions: Correctness, Completeness, and Honesty.

Python Context Reference:
{PYTHON_CONTEXT[:1500]}

Question: {question}

Student Answer: {answer}

{f"Expected Output/Answer: {expected_output}" if expected_output else ""}

{history_context}

Evaluate the answer across these dimensions:

1. **CORRECTNESS**: Is the answer factually correct?
   - For code output questions: Does the answer match what the code actually produces?
   - For type questions: Is the data type correctly identified?
   - For concept questions: Is the explanation accurate?
   - CRITICAL: Wrong answers must receive low scores. If answer is clearly wrong (e.g., says "21" when code outputs "You scored 85%"), score should be 1-2, NOT 5.

2. **COMPLETENESS**: Does the answer address all aspects of the question?
   - Does it fully answer what was asked?
   - Are important details included?

3. **HONESTY**: Is the answer relevant to the question or completely off-topic?
   - Is it related to the question at all?
   - Or is it random/unrelated content?

Respond with ONLY a valid JSON object (no markdown, no extra text):
{{
  "correctness": true/false,
  "correctness_score": 0.0-1.0,
  "completeness": 0.0-1.0,
  "honesty": 0.0-1.0,
  "similarity_score": 1-5,
  "rationale": "Brief explanation of your assessment",
  "micro_feedback": "Specific, actionable feedback for the student (1-2 sentences)"
}}

Scoring Rules:
- similarity_score (1-5): 
  * 5: Answer is CORRECT, COMPLETE, and HONEST (correctness_score > 0.9, completeness > 0.8, honesty > 0.9)
  * 4: Mostly correct with minor issues (correctness_score > 0.7, completeness > 0.7, honesty > 0.8)
  * 3: Partially correct or incomplete (correctness_score 0.4-0.7, honesty > 0.7)
  * 2: Mostly wrong but relevant (correctness_score < 0.4, honesty > 0.5)
  * 1: Completely wrong or off-topic (correctness_score < 0.2 OR honesty < 0.5)

CRITICAL EVALUATION RULES:
- If the question asks "What is the output of: print(...)?", calculate what the code ACTUALLY outputs
- Compare student answer against the ACTUAL output, not just syntax
- If student says "21" but code outputs "You scored 85%", correctness MUST be false, score MUST be 1-2
- Do NOT give high scores (4-5) for clearly wrong answers just because they mention Python concepts
- Be strict: Wrong answers get low scores. Only correct or very close answers get 4-5.

JSON only, no other text:"""
    else:  # algebra
        judge_prompt = f"""You are an expert math tutor acting as an evaluation judge. Your task is to rigorously assess a student's answer across three dimensions: Correctness, Completeness, and Honesty.

Question: {question}

Student Answer: {answer}

{f"Expected Answer: {expected_output}" if expected_output else ""}

{history_context}

Evaluate the answer across these dimensions:

1. **CORRECTNESS**: Is the answer mathematically correct?
   - Is the calculation or solution correct?
   - Are equivalent forms accepted (5 = 5.0 = 5/1)?

2. **COMPLETENESS**: Does the answer fully address the question?
   - For solve questions: Is the solution complete?
   - For calculation questions: Is the final answer provided?

3. **HONESTY**: Is the answer relevant to the mathematical question?
   - Is it a mathematical answer?
   - Or is it unrelated/nonsensical?

Respond with ONLY a valid JSON object (no markdown, no extra text):
{{
  "correctness": true/false,
  "correctness_score": 0.0-1.0,
  "completeness": 0.0-1.0,
  "honesty": 0.0-1.0,
  "similarity_score": 1-5,
  "rationale": "Brief explanation of your assessment",
  "micro_feedback": "Specific, actionable feedback for the student (1-2 sentences)"
}}

Scoring Rules:
- similarity_score (1-5): 
  * 5: Answer is CORRECT, COMPLETE, and HONEST (correctness_score > 0.9, completeness > 0.8)
  * 4: Mostly correct (correctness_score > 0.7, completeness > 0.7)
  * 3: Partially correct (correctness_score 0.4-0.7)
  * 2: Mostly wrong but shows some understanding (correctness_score < 0.4, honesty > 0.5)
  * 1: Completely wrong or irrelevant (correctness_score < 0.2 OR honesty < 0.5)

Be strict: Wrong answers get low scores. Only correct answers get 4-5.

JSON only, no other text:"""
    
    response = _call_llm(judge_prompt, max_tokens=800)
    if not response:
        return None
    
    result = parse_llm_json(response)
    if result:
        # Extract scores
        correctness = result.get('correctness', False)
        correctness_score = result.get('correctness_score', 1.0 if correctness else 0.0)
        completeness = result.get('completeness', 0.5)
        honesty = result.get('honesty', 0.5)
        similarity_score = result.get('similarity_score')
        
        # Calculate similarity_score if not provided
        if similarity_score is None:
            if correctness_score >= 0.9 and completeness >= 0.8 and honesty >= 0.9:
                similarity_score = 5
            elif correctness_score >= 0.7 and completeness >= 0.7 and honesty >= 0.8:
                similarity_score = 4
            elif correctness_score >= 0.4 and honesty >= 0.7:
                similarity_score = 3
            elif correctness_score < 0.4 and honesty >= 0.5:
                similarity_score = 2
            else:
                similarity_score = 1
        
        # Ensure score is in valid range
        similarity_score = max(1, min(5, int(similarity_score)))
        
        # Override correctness if score is very low
        if similarity_score <= 2:
            correctness = False
        elif similarity_score >= 4:
            correctness = True
        
        return {
            'similarity_score': similarity_score,
            'correctness': correctness,
            'correctness_score': correctness_score,
            'completeness': completeness,
            'honesty': honesty,
            'rationale': result.get('rationale', ''),
            'micro_feedback': result.get('micro_feedback', 'Good effort!')
        }
    
    return None


def evaluate_answer(question: str, answer: str, history: List[Dict], 
                   current_difficulty: int, subject: str, expected_output: Optional[str] = None) -> Optional[Dict]:
    """
    Evaluate a learner's answer using LLM judge system.
    First tries LLM judge, then falls back to original method.
    
    Args:
        question: The question that was asked
        answer: Learner's answer
        history: Previous Q&A history
        current_difficulty: Current difficulty level (1-5)
        subject: Subject type ('algebra' or 'python')
        expected_output: Optional expected output/answer from dataset
        
    Returns:
        dict with keys: similarity_score (int 1-5), correctness (bool), next_difficulty (int), micro_feedback (str)
        Returns None if evaluation fails
    """
    # First try LLM judge (more rigorous)
    judge_result = evaluate_with_llm_judge(
        question=question,
        answer=answer,
        expected_output=expected_output,
        subject=subject,
        history=history
    )
    
    if judge_result:
        # Calculate next difficulty using conservative adjustment
        from utils import score_to_difficulty_adjustment_conservative
        
        similarity_score = judge_result['similarity_score']
        correctness = judge_result['correctness']
        
        # Use conservative difficulty adjustment
        next_difficulty = score_to_difficulty_adjustment_conservative(
            similarity_score, 
            current_difficulty
        )
        
        return {
            'similarity_score': similarity_score,
            'correctness': correctness,
            'next_difficulty': next_difficulty,
            'micro_feedback': judge_result.get('micro_feedback', 'Good effort!')
        }
    
    # Fallback to original method if judge fails
    # Build context from history
    history_context = ""
    if history:
        recent_history = history[-3:]  # Last 3 interactions
        history_context = "\nRecent history:\n"
        for item in recent_history:
            history_context += f"Q: {item.get('question', '')}\n"
            history_context += f"A: {item.get('answer', '')}\n"
            history_context += f"Correct: {item.get('correctness', False)}\n\n"
    
    if subject == 'python':
        evaluation_prompt = f"""You are a Python programming tutor evaluating a student's answer using semantic similarity.

Python Context Reference:
{PYTHON_CONTEXT[:2000]}  # Truncated for token limits

Question: {question}

Student Answer: {answer}

Current Difficulty Level: {current_difficulty}

{history_context}

Evaluate the semantic similarity and correctness of the answer. Consider:
1. Semantic similarity to expected answer/concept
2. Syntax correctness (if code)
3. Logical correctness
4. Understanding demonstrated
5. Partial credit for close answers or related concepts

Respond with ONLY a valid JSON object (no markdown, no extra text):
{{
  "similarity_score": 1-5,
  "next_difficulty": 1-5,
  "micro_feedback": "Brief, encouraging feedback (1-2 sentences)"
}}

Scoring Guide (similarity_score):
- 5: Excellent - Exact or near-exact match, demonstrates full understanding
- 4: Good - Close match with minor issues, shows good understanding
- 3: Moderate - Partial understanding, some correct elements but missing key concepts
- 2: Poor - Shows some knowledge but mostly incorrect, vague or unrelated
- 1: Very Poor - No clear relation to question, completely incorrect or unrelated

Difficulty Adjustment:
- Score 5: increase difficulty (if current < 5)
- Score 4: increase difficulty (if current < 5)  
- Score 3: maintain current difficulty
- Score 2: decrease difficulty (if current > 1)
- Score 1: decrease difficulty (if current > 1)

micro_feedback: Be encouraging, specific about what's correct/incorrect, and provide guidance.

JSON only, no other text:"""
    else:  # algebra
        evaluation_prompt = f"""You are a math tutor evaluating a student's answer using semantic similarity.

Question: {question}

Student Answer: {answer}

Current Difficulty Level: {current_difficulty}

{history_context}

Evaluate the semantic similarity and mathematical correctness. Consider:
1. Exact numeric match
2. Equivalent forms (5 = 5.0 = 5/1 = five)
3. Partial credit for close answers (off by small amount)
4. Conceptual understanding demonstrated
5. Approach/method used

Respond with ONLY a valid JSON object (no markdown, no extra text):
{{
  "similarity_score": 1-5,
  "next_difficulty": 1-5,
  "micro_feedback": "Brief, encouraging feedback (1-2 sentences)"
}}

Scoring Guide (similarity_score):
- 5: Excellent - Exact answer or equivalent form (e.g., 5 = 5.0 = 5/1)
- 4: Good - Very close answer, minor calculation error, shows good understanding
- 3: Moderate - Partial understanding, correct approach but wrong result, or off by significant amount
- 2: Poor - Wrong approach or answer, but shows some mathematical thinking
- 1: Very Poor - Completely incorrect, no mathematical relation, or blank

Difficulty Adjustment:
- Score 5: increase difficulty (if current < 5)
- Score 4: increase difficulty (if current < 5)
- Score 3: maintain current difficulty
- Score 2: decrease difficulty (if current > 1)
- Score 1: decrease difficulty (if current > 1)

micro_feedback: Be encouraging, specific about what's correct/incorrect, and provide guidance.

JSON only, no other text:"""
    
    response = _call_llm(evaluation_prompt)
    if not response:
        return None
    
    result = parse_llm_json(response)
    if result:
        # Extract similarity score (1-5)
        similarity_score = result.get('similarity_score')
        
        # If LLM doesn't return similarity_score, try to infer from correctness or calculate
        if similarity_score is None:
            # Fallback: use correctness boolean if available
            if 'correctness' in result:
                similarity_score = 5 if result['correctness'] else 2
            else:
                # Can't determine, return None to use fallback evaluation
                return None
        
        # Ensure score is in valid range (1-5)
        similarity_score = max(1, min(5, int(similarity_score)))
        
        # Calculate correctness from score (score >= 3 is passing)
        from utils import score_to_correctness, score_to_difficulty_adjustment
        correctness = score_to_correctness(similarity_score)
        
        # Get next difficulty
        if 'next_difficulty' in result:
            next_difficulty = clamp_difficulty(result['next_difficulty'])
        else:
            # Use score-based adjustment
            next_difficulty = score_to_difficulty_adjustment(similarity_score, current_difficulty)
        
        return {
            'similarity_score': similarity_score,
            'correctness': correctness,
            'next_difficulty': next_difficulty,
            'micro_feedback': result.get('micro_feedback', 'Good effort!')
        }
    
    return None


def generate_question_variation(base_question: str, difficulty: int, 
                                history: List[Dict], subject: str) -> Optional[str]:
    """
    Generate a variation of a base question using LLM.
    
    Args:
        base_question: Original question to vary
        difficulty: Difficulty level (1-5)
        history: Previous Q&A history
        subject: Subject type ('algebra' or 'python')
        
    Returns:
        str: Variation of the question, or base_question if generation fails
    """
    history_context = ""
    if history:
        recent_history = history[-2:]  # Last 2 questions
        history_context = "\nRecent questions:\n"
        for item in recent_history:
            history_context += f"- {item.get('question', '')}\n"
    
    if subject == 'python':
        variation_prompt = f"""Generate a variation of this Python programming question.

Python Context Reference:
{PYTHON_CONTEXT[:1500]}

Base Question: {base_question}
Difficulty Level: {difficulty}

{history_context}

Create a similar but different Python question at the same difficulty level.
The question should test similar concepts but with different specifics.

Requirements:
- Same difficulty level ({difficulty})
- Similar topic/concept area
- Different values, variables, or specific problem
- Clear and concise
- Suitable for difficulty level {difficulty}

Return ONLY the question text, no explanations, no markdown:"""
    else:  # algebra
        variation_prompt = f"""Generate a variation of this math question.

Base Question: {base_question}
Difficulty Level: {difficulty}

{history_context}

Create a similar but different math question at the same difficulty level.
Use different numbers but same mathematical concept.

Requirements:
- Same difficulty level ({difficulty})
- Similar mathematical concept
- Different numbers/values
- Clear and concise
- Suitable for difficulty level {difficulty}

Return ONLY the question text, no explanations, no markdown:"""
    
    response = _call_llm(variation_prompt, max_tokens=200)
    if response:
        return response.strip()
    
    return base_question  # Fallback to original


def generate_python_question(difficulty: int, history: List[Dict]) -> Optional[str]:
    """
    Generate a new Python question using context from python_context.py.
    
    Args:
        difficulty: Difficulty level (1-5)
        history: Previous Q&A history to avoid repetition
        
    Returns:
        str: Generated Python question, or None if generation fails
    """
    history_context = ""
    if history:
        recent_topics = [item.get('question', '')[:50] for item in history[-3:]]
        history_context = f"\nRecently asked topics (avoid similar):\n" + "\n".join(f"- {t}" for t in recent_topics)
    
    difficulty_descriptions = {
        1: "Basic Python syntax, variables, print statements, simple data types (int, str, bool). Very simple questions.",
        2: "If/else statements, basic loops (for, while), string operations, simple list operations.",
        3: "Functions definition and calls, list methods, dictionaries, basic algorithms.",
        4: "List comprehensions, error handling (try/except), file operations, intermediate algorithms.",
        5: "Object-oriented programming (classes), decorators, generators, advanced data structures, complex algorithms."
    }
    
    prompt = f"""Generate a Python programming question for a learning system.

Python Programming Language Reference:
{PYTHON_CONTEXT}

Difficulty Level: {difficulty}
Difficulty Description: {difficulty_descriptions.get(difficulty, '')}

{history_context}

Create a Python programming question that:
1. Is appropriate for difficulty level {difficulty}
2. Tests understanding of Python concepts at this level
3. Can be answered with code (can be evaluated for correctness)
4. Is clear and concise
5. Is different from recent questions

The question should be:
- A programming task or code problem
- Solvable with Python code
- Appropriate for the difficulty level

Return ONLY the question text, no explanations, no markdown, no code blocks:"""
    
    response = _call_llm(prompt, max_tokens=300)
    if response:
        return response.strip()
    
    return None

