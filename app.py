# app.py
"""
Adaptive Descriptive Question Generation System
Flask backend - Descriptive questions only (no MCQ)
FIXED: Handles numpy float32 serialization
"""

import os
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

# Import descriptive question modules
from descriptive_evaluator import DescriptiveAnswerEvaluator
from descriptive_questions import get_descriptive_question
from session_manager import session_manager

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv(
    'FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')

MAX_TURNS = int(os.getenv('MAX_TURNS', 15))

# Initialize descriptive answer evaluator (singleton)
descriptive_evaluator = DescriptiveAnswerEvaluator()


@app.route('/')
def index():
    """Render the main interface."""
    return render_template('index.html')


@app.route('/api/start', methods=['POST'])
def start_session():
    """
    Initialize a new descriptive question session.

    Request body:
    {
        "sections": ["Programming", "Algorithms", ...],
        "question_type": "descriptive"
    }

    Returns:
    {
        "session_id": str,
        "question": str,
        "reference_answer": str,
        "keywords": list,
        "difficulty": int,
        "turn": int,
        "question_type": "descriptive"
    }
    """
    data = request.get_json()
    sections = data.get('sections', ["Programming"])

    # Validate sections
    if not isinstance(sections, list) or not sections:
        return jsonify({'error': 'sections must be a non-empty list'}), 400

    # Create new session
    session_id = session_manager.create_session(sections=sections)

    # Mark as descriptive type
    session_manager.update_session(
        session_id, {'question_type': 'descriptive'})

    # Get first descriptive question (difficulty 1)
    question_data = get_descriptive_question(difficulty=1, history=[])

    return jsonify({
        'session_id': session_id,
        'question': question_data['question'],
        'reference_answer': question_data['reference_answer'],
        'keywords': question_data.get('keywords', []),
        'difficulty': 1,
        'turn': 1,
        'question_type': 'descriptive'
    })


@app.route('/api/answer', methods=['POST'])
def process_answer():
    """
    Process learner's descriptive answer.

    Request body:
    {
        "session_id": str,
        "answer": str,
        "question_data": {
            "question": str,
            "reference_answer": str,
            "keywords": list
        }
    }

    Returns:
    {
        "semantic_similarity": float,
        "overall_score": int (1-5),
        "correctness": bool,
        "feedback": str,
        "next_difficulty": int,
        "next_question": str,
        "next_reference_answer": str,
        "next_keywords": list,
        "turn": int,
        "session_ended": bool,
        "summary": dict (if ended)
    }
    """
    data = request.get_json()
    session_id = data.get('session_id')
    answer = data.get('answer', '').strip()
    question_data = data.get('question_data', {})

    # Validation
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

    # Get question details
    current_question = question_data.get('question', '')
    reference_answer = question_data.get('reference_answer', '')
    keywords = question_data.get('keywords', [])
    current_difficulty = session['difficulty']
    history = session['history']

    # Handle skip responses
    if answer.lower() in ['skip', 'skipped', '']:
        similarity_score = 0.0
        overall_score = 1
        correctness = False
        next_difficulty = max(1, current_difficulty - 1)
        feedback = "Question skipped. Let's try an easier one."

    else:
        # Evaluate using descriptive evaluator
        eval_result = descriptive_evaluator.evaluate_answer(
            user_answer=answer,
            reference_answer=reference_answer,
            keywords=keywords
        )

        similarity_score = eval_result['semantic_similarity']
        overall_score = eval_result['overall_score']
        correctness = eval_result['correctness']
        feedback = eval_result['feedback']

        # Determine next difficulty based on score
        next_difficulty = descriptive_evaluator.determine_next_difficulty(
            current_difficulty, overall_score
        )

    # Clamp next difficulty to valid range
    next_difficulty = max(1, min(5, next_difficulty))

    # Add to history
    session_manager.add_to_history(
        session_id=session_id,
        question=current_question,
        answer=answer,
        correctness=correctness,
        difficulty=current_difficulty,
        feedback=feedback,
        similarity_score=overall_score,
        correct_answer=reference_answer
    )

    # Update session
    session_manager.update_session(session_id, {'difficulty': next_difficulty})
    session_manager.increment_turn(session_id)

    # Check if session ended
    updated_session = session_manager.get_session(session_id)
    session_ended = updated_session['turn'] >= MAX_TURNS

    # CRITICAL FIX: Convert numpy types to Python types for JSON serialization
    response = {
        # Convert numpy.float32 to float
        'semantic_similarity': float(similarity_score),
        'overall_score': int(overall_score),  # Convert to int
        'correctness': bool(correctness),  # Ensure bool
        'next_difficulty': int(next_difficulty),  # Convert to int
        'feedback': str(feedback),  # Ensure string
        'reference_answer': str(reference_answer),  # Ensure string
        'turn': int(updated_session['turn']),  # Convert to int
        'session_ended': bool(session_ended),  # Ensure bool
        'question_type': 'descriptive'
    }

    # Add next question if session continues
    if not session_ended:
        updated_history = updated_session['history']
        next_question_data = get_descriptive_question(
            difficulty=next_difficulty,
            history=updated_history
        )

        response['next_question'] = str(next_question_data['question'])
        response['next_reference_answer'] = str(
            next_question_data['reference_answer'])
        response['next_keywords'] = list(
            next_question_data.get('keywords', []))
    else:
        # Session ended, provide summary
        summary = session_manager.end_session(session_id)
        response['summary'] = summary

    return jsonify(response)


@app.route('/api/end', methods=['POST'])
def end_session():
    """
    End the session manually and return summary.

    Request body:
    {
        "session_id": str
    }

    Returns:
    {
        "summary": {
            "total_questions": int,
            "correct_answers": int,
            "success_rate": float,
            "average_score": float,
            "final_difficulty": int,
            "duration": str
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


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'service': 'Adaptive Descriptive Question Generator',
        'version': '1.0.0'
    })


if __name__ == '__main__':
    print("=" * 80)
    print("🎓 ADAPTIVE DESCRIPTIVE QUESTION GENERATOR")
    print("=" * 80)
    print("Starting Flask server...")
    print("Open your browser to: http://localhost:5050")
    print("=" * 80)

    app.run(debug=True, host='0.0.0.0', port=5050)
