"""
Main Flask application for Adaptive Question Generation.
"""

import os
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from session_manager import session_manager
from llm_client import evaluate_answer
from utils import (clamp_difficulty, is_skip_response, get_question_from_dataset,
                  evaluate_answer_cosine, score_to_correctness, 
                  score_to_difficulty_adjustment_conservative)

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')
MAX_TURNS = int(os.getenv('MAX_TURNS', 15))


@app.route('/')
def index():
    """Render the main chat interface with tabs."""
    return render_template('index.html')


@app.route('/api/start', methods=['POST'])
def start_session():
    """
    Initialize a new session (UC1).
    
    Request body:
        {
            "sections": ["Quantitative", "Verbal", "Logical Reasoning", "GK", "Data Interpretation"]
        }
    
    Returns:
        {
            "session_id": str,
            "question": str,
            "options": {A, B, C, D},
            "difficulty": int,
            "turn": int,
            "section": str
        }
    """
    data = request.get_json()
    sections = data.get('sections', ["Quantitative"])
    
    # Validate sections
    valid_sections = ["Quantitative", "Verbal", "Logical Reasoning", "GK", "Data Interpretation"]
    if not isinstance(sections, list) or not sections:
        return jsonify({'error': 'sections must be a non-empty list'}), 400
    
    for section in sections:
        if section not in valid_sections:
            return jsonify({'error': f'Invalid section: {section}. Must be one of {valid_sections}'}), 400
    
    # Create new session
    session_id = session_manager.create_session(sections=sections)
    
    # Get first question
    question_data = get_question_from_dataset(sections=sections, difficulty=1, history=[])
    
    if not question_data:
        return jsonify({'error': 'No questions available for selected sections'}), 500
    
    return jsonify({
        'session_id': session_id,
        'question': question_data['question'],
        'options': {
            'A': question_data['option_a'],
            'B': question_data['option_b'],
            'C': question_data['option_c'],
            'D': question_data['option_d']
        },
        'difficulty': 1,
        'turn': 1,
        'section': question_data['section'],
        'type': question_data['type']
    })


@app.route('/api/answer', methods=['POST'])
def process_answer():
    """
    Process learner's answer, evaluate, and adapt difficulty (UC2).
    
    Request body:
        {
            "session_id": str,
            "answer": str
        }
    
    Returns:
        {
            "correctness": bool,
            "next_difficulty": int,
            "feedback": str,
            "next_question": str,
            "turn": int,
            "session_ended": bool
        }
    """
    data = request.get_json()
    session_id = data.get('session_id')
    answer = data.get('answer', '').strip()
    
    if not session_id:
        return jsonify({'error': 'session_id is required'}), 400
    
    session = session_manager.get_session(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    if not session.get('active'):
        return jsonify({'error': 'Session has ended'}), 400
    
    # Check if max turns reached
    if session['turn'] >= MAX_TURNS:
        summary = session_manager.end_session(session_id)
        return jsonify({
            'session_ended': True,
            'summary': summary
        })
    
    subject = session['subject']
    current_difficulty = session['difficulty']
    history = session['history']
    
    # Get the last question (should be in history or we'll use current state)
    last_question = None
    if history:
        last_question = history[-1].get('question')
    
    # If no last question, this shouldn't happen, but handle it
    if not last_question:
        if subject == 'algebra':
            last_question = get_algebra_question(current_difficulty, history)
        else:
            last_question = get_python_question(current_difficulty, history)
    
    # Try to get expected output from dataset first
    expected_output = None
    if subject == 'python':
        from utils import load_question_dataset, find_expected_answer
        dataset = load_question_dataset('data/python_questions_dataset.csv', 'python')
        if dataset:
            match = find_expected_answer(last_question, dataset, threshold=0.6)
            if match and match.get('expected_answers'):
                # Use first expected answer
                expected_output = match['expected_answers'][0]
    elif subject == 'algebra':
        from utils import load_question_dataset, find_expected_answer
        dataset = load_question_dataset('data/algebra_questions_dataset.csv', 'algebra')
        if dataset:
            match = find_expected_answer(last_question, dataset, threshold=0.6)
            if match and match.get('expected_answers'):
                expected_output = match['expected_answers'][0]
    
    # For algebra questions, try evaluation using dataset first, then simple evaluation
    evaluation = None
    if subject == 'algebra':
        from utils import (evaluate_algebra_answer_simple, evaluate_semantic_similarity, 
                          score_to_correctness, score_to_difficulty_adjustment_conservative,
                          find_expected_answer)
        
        # First, try to evaluate using dataset expected answers (for algebraic expressions)
        dataset_match = None
        if expected_output:
            # We have a dataset match, use semantic similarity evaluation
            similarity_score = evaluate_semantic_similarity(
                last_question,
                answer,
                dataset_path='data/algebra_questions_dataset.csv',
                subject='algebra'
            )
            correctness = score_to_correctness(similarity_score)
            next_difficulty = score_to_difficulty_adjustment_conservative(similarity_score, current_difficulty)
            
            if correctness:
                feedback = "Great job! That's correct. Let's try something a bit more challenging."
            else:
                if expected_output:
                    feedback = f"Not quite right. The correct answer is {expected_output}. Let's try an easier question to build your confidence."
                else:
                    feedback = "Not quite right. Let's try an easier question to build your confidence."
            
            evaluation = {
                'similarity_score': similarity_score,
                'correctness': correctness,
                'next_difficulty': next_difficulty,
                'micro_feedback': feedback
            }
        else:
            # No dataset match, try simple evaluation for basic arithmetic
            simple_result = evaluate_algebra_answer_simple(last_question, answer)
            
            if simple_result is not None:
                # Simple evaluation can determine correctness
                correctness = simple_result
                similarity_score = 5 if correctness else 2
                next_difficulty = score_to_difficulty_adjustment_conservative(similarity_score, current_difficulty)
                
                if correctness:
                    feedback = "Great job! That's correct. Let's try something a bit more challenging."
                else:
                    feedback = "Not quite right. Let's try an easier question to build your confidence."
                
                evaluation = {
                    'similarity_score': similarity_score,
                    'correctness': correctness,
                    'next_difficulty': next_difficulty,
                    'micro_feedback': feedback
                }
    
    # If simple evaluation didn't work (or not algebra), try LLM judge
    if not evaluation:
        evaluation = evaluate_answer(
            question=last_question,
            answer=answer,
            history=history,
            current_difficulty=current_difficulty,
            subject=subject,
            expected_output=expected_output
        )
    
    # Fallback evaluation if LLM fails
    if not evaluation:
        from utils import (is_skip_response, evaluate_algebra_answer_simple, 
                          evaluate_semantic_similarity, score_to_correctness, 
                          score_to_difficulty_adjustment_conservative)
        
        if is_skip_response(answer):
            similarity_score = 1
            correctness = False
            next_difficulty = 1
            feedback = "I see you're not sure. Let's try an easier question."
        elif subject == 'algebra':
            # Try basic validation for algebra questions first
            simple_result = evaluate_algebra_answer_simple(last_question, answer)
            
            if simple_result is not None:
                # We could determine correctness from basic validation
                correctness = simple_result
                similarity_score = 5 if correctness else 2
                next_difficulty = score_to_difficulty_adjustment_conservative(similarity_score, current_difficulty)
                if correctness:
                    feedback = "Great job! That's correct. Let's try something a bit more challenging."
                else:
                    if expected_output:
                        feedback = f"Not quite right. The correct answer is {expected_output}. Let's try an easier question to build your confidence."
                    else:
                        feedback = "Not quite right. Let's try an easier question to build your confidence."
            else:
                # Use semantic similarity as fallback with dataset
                similarity_score = evaluate_semantic_similarity(
                    last_question, 
                    answer,
                    dataset_path='data/algebra_questions_dataset.csv',
                    subject='algebra'
                )
                correctness = score_to_correctness(similarity_score)
                next_difficulty = score_to_difficulty_adjustment_conservative(similarity_score, current_difficulty)
                
                if similarity_score >= 4:
                    feedback = "That looks correct! Good work."
                elif similarity_score == 3:
                    feedback = "You're on the right track. Let's try a similar question to strengthen your understanding."
                elif similarity_score == 2:
                    feedback = "Your answer is close but not quite right. Review the question and try again."
                else:
                    feedback = "That doesn't match the expected answer. Let's review the concepts and try an easier question."
        else:
            # Python questions - use semantic similarity with dataset
            similarity_score = evaluate_semantic_similarity(
                last_question, 
                answer, 
                dataset_path='data/python_questions_dataset.csv',
                subject='python'
            )
            correctness = score_to_correctness(similarity_score)
            next_difficulty = score_to_difficulty_adjustment_conservative(similarity_score, current_difficulty)
            
            if expected_output:
                # We know expected output, provide specific feedback
                if similarity_score >= 4:
                    feedback = f"Excellent! Your answer matches the expected output."
                elif similarity_score == 3:
                    feedback = f"Close! The expected answer is '{expected_output}'. Review the concept and try again."
                elif similarity_score == 2:
                    feedback = f"Not quite right. The expected answer is '{expected_output}'. Let's try an easier question."
                else:
                    feedback = f"That's incorrect. The expected answer is '{expected_output}'. Let's review the basics."
            else:
                # No expected output available
                if similarity_score >= 4:
                    feedback = "Great answer! Shows good understanding."
                elif similarity_score == 3:
                    feedback = "Partial understanding. Review the concepts and try again."
                else:
                    feedback = "That doesn't appear to be correct. Review the question and Python concepts, then try again."
        
        evaluation = {
            'similarity_score': similarity_score,
            'correctness': correctness,
            'next_difficulty': next_difficulty,
            'micro_feedback': feedback
        }
    
    similarity_score = evaluation.get('similarity_score', 3)  # Default to 3 if not provided
    correctness = evaluation['correctness']
    next_difficulty = clamp_difficulty(evaluation['next_difficulty'])
    feedback = evaluation['micro_feedback']
    
    # Ensure difficulty doesn't jump after failures (conservative adjustment)
    if similarity_score <= 2 and current_difficulty <= 2:
        # After wrong answer at low difficulty, ensure we stay low
        next_difficulty = min(next_difficulty, max(1, current_difficulty))
    
    # Add to history (including similarity score)
    session_manager.add_to_history(
        session_id=session_id,
        question=last_question,
        answer=answer,
        correctness=correctness,
        difficulty=current_difficulty,
        feedback=feedback,
        similarity_score=similarity_score
    )
    
    # Update session difficulty and increment turn
    session_manager.update_session(session_id, {
        'difficulty': next_difficulty,
    })
    session_manager.increment_turn(session_id)
    
    # Check if max turns reached after this turn
    updated_session = session_manager.get_session(session_id)
    session_ended = updated_session['turn'] >= MAX_TURNS
    
    # Get next question - ensure it matches the adjusted difficulty
    updated_history = updated_session['history']
    if subject == 'algebra':
        next_question = get_algebra_question(next_difficulty, updated_history)
    else:
        next_question = get_python_question(next_difficulty, updated_history)
    
    response = {
        'similarity_score': similarity_score,
        'correctness': correctness,
        'next_difficulty': next_difficulty,
        'feedback': feedback,
        'next_question': next_question,
        'turn': updated_session['turn'],
        'session_ended': session_ended
    }
    
    # Include expected answer if we found it from dataset (for display in history)
    if expected_output:
        response['expected_answer'] = expected_output
    
    if session_ended:
        summary = session_manager.end_session(session_id)
        response['summary'] = summary
    
    return jsonify(response)


@app.route('/api/skip', methods=['POST'])
def skip_question():
    """
    Handle "I don't know" / skip responses (UC3).
    Resets difficulty to 1 and shows gentle feedback.
    
    Request body:
        {
            "session_id": str
        }
    
    Returns:
        {
            "feedback": str,
            "next_question": str,
            "difficulty": int,
            "turn": int
        }
    """
    data = request.get_json()
    session_id = data.get('session_id')
    
    if not session_id:
        return jsonify({'error': 'session_id is required'}), 400
    
    session = session_manager.get_session(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    if not session.get('active'):
        return jsonify({'error': 'Session has ended'}), 400
    
    subject = session['subject']
    history = session['history']
    
    # Get the last question to find expected answer
    last_question = None
    if history:
        last_question = history[-1].get('question', 'Previous question')
    else:
        # If no history, get a question to determine expected answer
        if subject == 'algebra':
            last_question = get_algebra_question(1, [])
        else:
            last_question = get_python_question(1, [])
    
    # Try to get expected answer from dataset
    expected_answer = None
    if subject == 'python':
        from utils import load_question_dataset, find_expected_answer
        dataset = load_question_dataset('data/python_questions_dataset.csv', 'python')
        if dataset:
            match = find_expected_answer(last_question, dataset, threshold=0.6)
            if match and match.get('expected_answers'):
                expected_answer = match['expected_answers'][0]
    elif subject == 'algebra':
        from utils import load_question_dataset, find_expected_answer
        dataset = load_question_dataset('data/algebra_questions_dataset.csv', 'algebra')
        if dataset:
            match = find_expected_answer(last_question, dataset, threshold=0.6)
            if match and match.get('expected_answers'):
                expected_answer = match['expected_answers'][0]
    
    # Reset difficulty to 1
    session_manager.update_session(session_id, {
        'difficulty': 1
    })
    
    # Get a level-1 question
    if subject == 'algebra':
        next_question = get_algebra_question(1, history)
    else:
        next_question = get_python_question(1, history)
    
    # Add skip to history with gentle feedback
    feedback = "No worries! Let's try an easier question. Take your time."
    
    session_manager.add_to_history(
        session_id=session_id,
        question=last_question,
        answer='[SKIPPED]',
        correctness=False,
        difficulty=1,
        feedback=feedback,
        similarity_score=1
    )
    
    session_manager.increment_turn(session_id)
    updated_session = session_manager.get_session(session_id)
    
    response = {
        'feedback': feedback,
        'next_question': next_question,
        'difficulty': 1,
        'turn': updated_session['turn']
    }
    
    # Include expected answer if available
    if expected_answer:
        response['expected_answer'] = expected_answer
    
    return jsonify(response)


@app.route('/api/end', methods=['POST'])
def end_session():
    """
    End the session and return summary (UC4).
    
    Request body:
        {
            "session_id": str
        }
    
    Returns:
        {
            "summary": {
                "session_id": str,
                "subject": str,
                "total_turns": int,
                "difficulty_path": List[int],
                "questions": List[str],
                "answers": List[str],
                "correctness": List[bool],
                "feedback": List[str],
                "correct_count": int,
                "total_count": int
            }
        }
    """
    data = request.get_json()
    session_id = data.get('session_id')
    
    if not session_id:
        return jsonify({'error': 'session_id is required'}), 400
    
    summary = session_manager.end_session(session_id)
    if not summary:
        return jsonify({'error': 'Session not found'}), 404
    
    return jsonify({'summary': summary})


@app.route('/api/resume', methods=['GET'])
def resume_session():
    """
    Resume existing session for a subject (UC5).
    
    Query parameters:
        subject: "algebra" | "python"
    
    Returns:
        {
            "session_id": str,
            "question": str,
            "difficulty": int,
            "turn": int,
            "subject": str,
            "resumed": bool
        }
        or creates new session if none exists
    """
    subject = request.args.get('subject', 'algebra').lower()
    
    if subject not in ['algebra', 'python']:
        return jsonify({'error': 'Invalid subject. Must be "algebra" or "python"'}), 400
    
    # Try to find existing active session for this subject
    session_id = session_manager.get_session_by_subject(subject)
    
    if session_id:
        session = session_manager.get_session(session_id)
        history = session['history']
        difficulty = session['difficulty']
        
        # Get next question
        if subject == 'algebra':
            question = get_algebra_question(difficulty, history)
        else:
            question = get_python_question(difficulty, history)
        
        return jsonify({
            'session_id': session_id,
            'question': question,
            'difficulty': difficulty,
            'turn': session['turn'],
            'subject': subject,
            'resumed': True
        })
    else:
        # No active session, create new one inline (don't call start_session as it expects POST)
        session_id = session_manager.create_session(subject)
        
        # Get first question
        if subject == 'algebra':
            question = get_algebra_question(difficulty=1, history=[], use_variation=False)
        else:
            question = get_python_question(difficulty=1, history=[], use_variation=False, use_llm_generation=False)
        
        return jsonify({
            'session_id': session_id,
            'question': question,
            'difficulty': 1,
            'turn': 1,
            'subject': subject,
            'resumed': False
        })


if __name__ == '__main__':
    app.run(debug=True, port=5000)

