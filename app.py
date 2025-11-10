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
        'correct_answer': question_data['correct_answer_value'],
        'correct_answer_letter': question_data['correct_answer_letter'],
        'question_id': question_data['question_id'],
        'explanation': question_data['explanation'],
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
            "answer": str,  # Can be A/B/C/D or free-form text
            "question_data": {  # Current question data
                "question": str,
                "correct_answer": str,
                "options": {A, B, C, D},
                "question_id": str,
                "explanation": str
            }
        }
    
    Returns:
        {
            "correctness": bool,
            "similarity_score": float,
            "next_difficulty": int,
            "feedback": str,
            "next_question": str,
            "next_options": {A, B, C, D},
            "turn": int,
            "session_ended": bool
        }
    """
    data = request.get_json()
    session_id = data.get('session_id')
    answer = data.get('answer', '').strip()
    question_data = data.get('question_data', {})
    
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
    
    sections = session.get('sections', ["Quantitative"])
    current_difficulty = session['difficulty']
    history = session['history']
    
    # Get question information from the provided question_data
    current_question = question_data.get('question', '')
    correct_answer = question_data.get('correct_answer', '')
    correct_answer_letter = question_data.get('correct_answer_letter', '')
    options = question_data.get('options', {})
    question_id = question_data.get('question_id', '')
    explanation = question_data.get('explanation', '')
    
    # Handle skip responses
    if is_skip_response(answer):
        similarity_score = 0.0
        correctness = False
        next_difficulty = 1
        feedback = f"No worries! The correct answer was: {correct_answer}. Let's try an easier question."
    else:
        # Evaluate answer using cosine similarity
        similarity_score = evaluate_answer_cosine(
            user_answer=answer,
            correct_answer=correct_answer,
            all_options=options,
            correct_answer_letter=correct_answer_letter
        )
        
        # Convert similarity score to correctness and difficulty adjustment
        correctness = score_to_correctness(similarity_score)
        next_difficulty = score_to_difficulty_adjustment_conservative(similarity_score, current_difficulty)
        
        # Generate feedback based on similarity score
        if similarity_score >= 0.95:
            feedback = f"Perfect! That's exactly right. {explanation if explanation else ''}"
        elif similarity_score >= 0.85:
            feedback = f"Excellent! Your answer is correct. {explanation if explanation else ''}"
        elif similarity_score >= 0.7:
            feedback = f"Good job! That's correct. {explanation if explanation else ''}"
        elif similarity_score >= 0.5:
            feedback = f"Close, but not quite. The correct answer is: {correct_answer}. {explanation if explanation else ''}"
        elif similarity_score >= 0.3:
            feedback = f"Not quite right. The correct answer is: {correct_answer}. {explanation if explanation else 'Review the concepts and try again.'}"
        else:
            review_text = "Let's review the basics." if not explanation else explanation
            feedback = f"Incorrect. The correct answer is: {correct_answer}. {review_text}"
    
    # Clamp next difficulty to valid range
    next_difficulty = clamp_difficulty(next_difficulty)
    
    # Add to history (including similarity score and question_id)
    session_manager.add_to_history(
        session_id=session_id,
        question=current_question,
        answer=answer,
        correctness=correctness,
        difficulty=current_difficulty,
        feedback=feedback,
        similarity_score=similarity_score,
        question_id=question_id,
        correct_answer=correct_answer
    )
    
    # Update session difficulty and increment turn
    session_manager.update_session(session_id, {
        'difficulty': next_difficulty,
    })
    session_manager.increment_turn(session_id)
    
    # Check if max turns reached after this turn
    updated_session = session_manager.get_session(session_id)
    session_ended = updated_session['turn'] >= MAX_TURNS
    
    # Get next question from dataset
    updated_history = updated_session['history']
    next_question_data = get_question_from_dataset(sections=sections, difficulty=next_difficulty, history=updated_history)
    
    response = {
        'similarity_score': similarity_score,
        'correctness': correctness,
        'next_difficulty': next_difficulty,
        'feedback': feedback,
        'correct_answer': correct_answer,
        'turn': updated_session['turn'],
        'session_ended': session_ended
    }
    
    # Add next question data if available and session hasn't ended
    if next_question_data and not session_ended:
        response['next_question'] = next_question_data['question']
        response['next_options'] = {
            'A': next_question_data['option_a'],
            'B': next_question_data['option_b'],
            'C': next_question_data['option_c'],
            'D': next_question_data['option_d']
        }
        response['next_correct_answer'] = next_question_data['correct_answer_value']
        response['next_correct_answer_letter'] = next_question_data['correct_answer_letter']
        response['next_question_id'] = next_question_data['question_id']
        response['next_explanation'] = next_question_data['explanation']
        response['next_section'] = next_question_data['section']
        response['next_type'] = next_question_data['type']
    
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
    
    sections = session.get('sections', ["Quantitative"])
    history = session['history']
    
    # Get the last question's correct answer from history if available
    expected_answer = None
    if history:
        last_entry = history[-1]
        # Try to get correct answer from the last question's metadata
        # (We'll need to store this in history when questions are asked)
        expected_answer = last_entry.get('correct_answer')
    
    # Reset difficulty to 1
    session_manager.update_session(session_id, {
        'difficulty': 1
    })
    
    # Get a level-1 question from dataset
    next_question_data = get_question_from_dataset(sections=sections, difficulty=1, history=history)
    
    # Add skip to history with gentle feedback
    last_question = history[-1].get('question', 'Previous question') if history else 'Question'
    feedback = f"No worries! Let's try an easier question. Take your time."
    if expected_answer:
        feedback = f"No worries! The correct answer was: {expected_answer}. Let's try an easier question."
    
    session_manager.add_to_history(
        session_id=session_id,
        question=last_question,
        answer='[SKIPPED]',
        correctness=False,
        difficulty=1,
        feedback=feedback,
        similarity_score=0.0,
        question_id=history[-1].get('question_id') if history else None
    )
    
    session_manager.increment_turn(session_id)
    updated_session = session_manager.get_session(session_id)
    
    response = {
        'feedback': feedback,
        'difficulty': 1,
        'turn': updated_session['turn']
    }
    
    # Include next question data if available
    if next_question_data:
        response['next_question'] = next_question_data['question']
        response['next_options'] = {
            'A': next_question_data['option_a'],
            'B': next_question_data['option_b'],
            'C': next_question_data['option_c'],
            'D': next_question_data['option_d']
        }
        response['next_correct_answer'] = next_question_data['correct_answer_value']
        response['next_correct_answer_letter'] = next_question_data['correct_answer_letter']
        response['next_question_id'] = next_question_data['question_id']
        response['next_explanation'] = next_question_data['explanation']
        response['next_section'] = next_question_data['section']
        response['next_type'] = next_question_data['type']
    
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

