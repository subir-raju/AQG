"""
Session state management for the Adaptive Question Generation application.
Supports separate sessions per subject (algebra/python).
"""

import uuid
from typing import Dict, Optional, List
from datetime import datetime


class SessionManager:
    """
    Manages in-memory session storage for learner sessions.
    Each subject (algebra/python) maintains its own session.
    """
    
    def __init__(self):
        """Initialize the session manager with empty storage."""
        self.sessions: Dict[str, Dict] = {}
    
    def create_session(self, sections: List[str] = None, subject: str = None) -> str:
        """
        Create a new session for the specified sections or subject.
        
        Args:
            sections: List of section names (new format)
            subject: Subject type (legacy: 'algebra' or 'python')
            
        Returns:
            str: Unique session ID
        """
        session_id = str(uuid.uuid4())
        
        # Support both new sections format and legacy subject format
        if sections is None and subject is None:
            sections = ["Quantitative"]  # Default
        
        self.sessions[session_id] = {
            'session_id': session_id,
            'sections': sections if sections else [],
            'subject': subject,  # Keep for backward compatibility
            'difficulty': 1,
            'turn': 1,
            'history': [],
            'created_at': datetime.now().isoformat(),
            'last_updated': datetime.now().isoformat(),
            'active': True
        }
        
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """
        Retrieve a session by ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            dict: Session data, or None if not found
        """
        return self.sessions.get(session_id)
    
    def update_session(self, session_id: str, updates: Dict) -> bool:
        """
        Update session data.
        
        Args:
            session_id: Session identifier
            updates: Dictionary of fields to update
            
        Returns:
            bool: True if update successful, False if session not found
        """
        if session_id not in self.sessions:
            return False
        
        self.sessions[session_id].update(updates)
        self.sessions[session_id]['last_updated'] = datetime.now().isoformat()
        return True
    
    def add_to_history(self, session_id: str, question: str, answer: str, 
                      correctness: bool, difficulty: int, feedback: str, 
                      similarity_score: float = None, question_id: str = None,
                      correct_answer: str = None) -> bool:
        """
        Add an interaction to session history.
        
        Args:
            session_id: Session identifier
            question: Question asked
            answer: Learner's answer
            correctness: Whether answer was correct
            difficulty: Difficulty level of the question
            feedback: Feedback provided
            similarity_score: Semantic similarity score (0.0-1.0 or 1-5), optional
            question_id: Unique question identifier, optional
            correct_answer: The correct answer for this question, optional
            
        Returns:
            bool: True if successful, False if session not found
        """
        if session_id not in self.sessions:
            return False
        
        history_item = {
            'question': question,
            'answer': answer,
            'correctness': correctness,
            'difficulty': difficulty,
            'feedback': feedback,
            'timestamp': datetime.now().isoformat()
        }
        
        if similarity_score is not None:
            history_item['similarity_score'] = similarity_score
        
        if question_id is not None:
            history_item['question_id'] = question_id
        
        if correct_answer is not None:
            history_item['correct_answer'] = correct_answer
        
        self.sessions[session_id]['history'].append(history_item)
        self.sessions[session_id]['last_updated'] = datetime.now().isoformat()
        return True
    
    def increment_turn(self, session_id: str) -> bool:
        """
        Increment the turn counter for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            bool: True if successful, False if session not found
        """
        if session_id not in self.sessions:
            return False
        
        self.sessions[session_id]['turn'] += 1
        self.sessions[session_id]['last_updated'] = datetime.now().isoformat()
        return True
    
    def end_session(self, session_id: str) -> Optional[Dict]:
        """
        End a session and generate summary.
        
        Args:
            session_id: Session identifier
            
        Returns:
            dict: Session summary, or None if session not found
        """
        if session_id not in self.sessions:
            return None
        
        session = self.sessions[session_id]
        session['active'] = False
        session['ended_at'] = datetime.now().isoformat()
        
        # Generate summary
        similarity_scores = [item.get('similarity_score', 3) for item in session['history']]
        avg_score = sum(similarity_scores) / len(similarity_scores) if similarity_scores else 0
        
        summary = {
            'session_id': session_id,
            'sections': session.get('sections', []),
            'subject': session.get('subject'),  # Legacy field
            'total_turns': session['turn'],
            'difficulty_path': [item['difficulty'] for item in session['history']],
            'questions': [item['question'] for item in session['history']],
            'answers': [item['answer'] for item in session['history']],
            'correctness': [item['correctness'] for item in session['history']],
            'similarity_scores': similarity_scores,
            'average_score': round(avg_score, 2),
            'feedback': [item['feedback'] for item in session['history']],
            'created_at': session['created_at'],
            'ended_at': session['ended_at'],
            'correct_count': sum(1 for item in session['history'] if item['correctness']),
            'total_count': len(session['history'])
        }
        
        return summary
    
    def get_session_by_subject(self, subject: str) -> Optional[str]:
        """
        Get the most recent active session for a subject.
        
        Args:
            subject: Subject type ('algebra' or 'python')
            
        Returns:
            str: Session ID, or None if no active session found
        """
        active_sessions = [
            (sid, session) 
            for sid, session in self.sessions.items()
            if session.get('subject') == subject and session.get('active', False)
        ]
        
        if not active_sessions:
            return None
        
        # Return most recently updated session
        active_sessions.sort(key=lambda x: x[1]['last_updated'], reverse=True)
        return active_sessions[0][0]


# Global session manager instance
session_manager = SessionManager()

