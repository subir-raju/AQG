# descriptive_evaluator.py
"""
Descriptive Answer Evaluation Module
Evaluates open-ended/descriptive answers using semantic similarity and LLM-based assessment.
"""

import numpy as np
from typing import Dict, Optional, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re

# Try to import sentence-transformers (optional, will use TF-IDF fallback if not available)
try:
    from sentence_transformers import SentenceTransformer
    SBERT_AVAILABLE = True
except ImportError:
    SBERT_AVAILABLE = False
    print("⚠️ sentence-transformers not available. Using TF-IDF fallback.")


class DescriptiveAnswerEvaluator:
    """
    Evaluates descriptive answers using semantic similarity and multi-criteria scoring.
    """

    def __init__(self, use_sbert: bool = True, model_name: str = 'all-MiniLM-L6-v2'):
        """
        Initialize the evaluator.

        Args:
            use_sbert: Whether to use Sentence-BERT (requires sentence-transformers library)
            model_name: Name of the sentence-transformers model to use
        """
        self.use_sbert = use_sbert and SBERT_AVAILABLE
        self.model = None

        if self.use_sbert:
            try:
                self.model = SentenceTransformer(model_name)
                print(f"✓ Loaded Sentence-BERT model: {model_name}")
            except Exception as e:
                print(f"⚠️ Failed to load Sentence-BERT model: {e}")
                print("   Falling back to TF-IDF similarity")
                self.use_sbert = False

    def preprocess_answer(self, answer: str) -> str:
        """
        Preprocess answer text for evaluation.

        Args:
            answer: Raw answer text

        Returns:
            Preprocessed answer text
        """
        if not answer:
            return ""

        # Convert to lowercase
        answer = answer.lower()

        # Remove extra whitespace
        answer = ' '.join(answer.split())

        # Remove special characters but keep basic punctuation
        answer = re.sub(r'[^\w\s.,!?-]', '', answer)

        return answer.strip()

    def compute_sbert_similarity(self, user_answer: str, reference_answer: str) -> float:
        """
        Compute semantic similarity using Sentence-BERT embeddings.

        Args:
            user_answer: User's answer
            reference_answer: Expected/reference answer

        Returns:
            Similarity score between 0.0 and 1.0
        """
        if not self.model:
            return 0.0

        # Generate embeddings
        embeddings = self.model.encode([user_answer, reference_answer])
        user_embedding = embeddings[0].reshape(1, -1)
        ref_embedding = embeddings[1].reshape(1, -1)

        # Compute cosine similarity
        similarity = cosine_similarity(user_embedding, ref_embedding)[0][0]

        # Ensure score is between 0 and 1
        return max(0.0, min(1.0, similarity))

    def compute_tfidf_similarity(self, user_answer: str, reference_answer: str) -> float:
        """
        Compute similarity using TF-IDF vectors (fallback method).

        Args:
            user_answer: User's answer
            reference_answer: Expected/reference answer

        Returns:
            Similarity score between 0.0 and 1.0
        """
        # Create TF-IDF vectorizer
        vectorizer = TfidfVectorizer(
            max_features=100,
            stop_words='english',
            ngram_range=(1, 2)
        )

        try:
            # Create TF-IDF matrix
            tfidf_matrix = vectorizer.fit_transform(
                [user_answer, reference_answer])

            # Compute cosine similarity
            similarity = cosine_similarity(
                tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]

            return max(0.0, min(1.0, similarity))
        except:
            # If TF-IDF fails (e.g., empty input), return 0
            return 0.0

    def compute_keyword_overlap(self, user_answer: str, reference_answer: str,
                                keywords: list = None) -> float:
        """
        Compute keyword overlap score.

        Args:
            user_answer: User's answer
            reference_answer: Reference answer
            keywords: Optional list of important keywords

        Returns:
            Keyword overlap score between 0.0 and 1.0
        """
        # Extract words
        user_words = set(user_answer.lower().split())
        ref_words = set(reference_answer.lower().split())

        if keywords:
            # Focus on provided keywords
            keywords_set = set(k.lower() for k in keywords)
            user_keywords = user_words.intersection(keywords_set)
            total_keywords = len(keywords_set)

            if total_keywords == 0:
                return 0.0

            return len(user_keywords) / total_keywords
        else:
            # General word overlap
            if len(ref_words) == 0:
                return 0.0

            overlap = user_words.intersection(ref_words)
            return len(overlap) / len(ref_words)

    def evaluate_answer(self, user_answer: str, reference_answer: str,
                        keywords: list = None, use_llm: bool = False) -> Dict:
        """
        Evaluate a descriptive answer using multiple criteria.

        Args:
            user_answer: User's submitted answer
            reference_answer: Expected/reference answer
            keywords: Optional list of important keywords to check
            use_llm: Whether to use LLM for additional evaluation (future enhancement)

        Returns:
            Dictionary containing:
                - semantic_similarity: float (0.0-1.0)
                - keyword_score: float (0.0-1.0)
                - overall_score: int (1-5)
                - correctness: bool
                - feedback: str
                - next_difficulty: int
        """
        # Preprocess answers
        user_answer_clean = self.preprocess_answer(user_answer)
        reference_answer_clean = self.preprocess_answer(reference_answer)

        # Handle empty answers
        if not user_answer_clean:
            return {
                'semantic_similarity': 0.0,
                'keyword_score': 0.0,
                'overall_score': 1,
                'correctness': False,
                'feedback': "Please provide an answer.",
                'confidence': 0.0
            }

        # Compute semantic similarity
        if self.use_sbert:
            semantic_sim = self.compute_sbert_similarity(
                user_answer_clean, reference_answer_clean)
        else:
            semantic_sim = self.compute_tfidf_similarity(
                user_answer_clean, reference_answer_clean)

        # Compute keyword overlap
        keyword_score = self.compute_keyword_overlap(
            user_answer_clean, reference_answer_clean, keywords)

        # Combine scores (weighted average)
        # Semantic similarity is more important (70%), keywords are supplementary (30%)
        combined_score = (semantic_sim * 0.7) + (keyword_score * 0.3)

        # Convert to 1-5 scale with refined thresholds
        overall_score = self._similarity_to_score(combined_score)

        # Determine correctness
        correctness = overall_score >= 3  # Score of 3 or higher is considered correct

        # Generate feedback
        feedback = self._generate_feedback(overall_score, semantic_sim, keyword_score,
                                           reference_answer)

        return {
            'semantic_similarity': round(semantic_sim, 3),
            'keyword_score': round(keyword_score, 3),
            'combined_score': round(combined_score, 3),
            'overall_score': overall_score,
            'correctness': correctness,
            'feedback': feedback,
            # Use semantic similarity as confidence
            'confidence': round(semantic_sim, 3)
        }

    def _similarity_to_score(self, similarity: float) -> int:
        """
        Convert similarity score (0.0-1.0) to 1-5 scale.

        Thresholds based on research:
        - 0.85-1.0: Excellent (5)
        - 0.70-0.85: Good (4)
        - 0.55-0.70: Fair (3)
        - 0.40-0.55: Poor (2)
        - 0.0-0.40: Incorrect (1)
        """
        if similarity >= 0.85:
            return 5
        elif similarity >= 0.70:
            return 4
        elif similarity >= 0.55:
            return 3
        elif similarity >= 0.40:
            return 2
        else:
            return 1

    def _generate_feedback(self, score: int, semantic_sim: float,
                           keyword_score: float, reference_answer: str) -> str:
        """
        Generate human-readable feedback based on evaluation scores.

        Args:
            score: Overall score (1-5)
            semantic_sim: Semantic similarity score
            keyword_score: Keyword overlap score
            reference_answer: The reference answer

        Returns:
            Feedback message
        """
        if score == 5:
            return "Excellent! Your answer demonstrates deep understanding and covers all key points."
        elif score == 4:
            return "Good answer! You've covered most of the important concepts. Minor improvements could be made."
        elif score == 3:
            if keyword_score < 0.4:
                return f"Fair answer. Consider including key concepts from the reference: '{reference_answer[:100]}...'"
            else:
                return "Fair answer. Your response shows understanding but could be more complete or precise."
        elif score == 2:
            return f"Your answer is partially correct but missing important details. Reference answer: '{reference_answer[:100]}...'"
        else:
            return f"Incorrect or incomplete. Please review the topic. Expected answer: '{reference_answer[:150]}...'"

    def determine_next_difficulty(self, current_difficulty: int, score: int) -> int:
        """
        Determine the next difficulty level based on performance.

        Args:
            current_difficulty: Current difficulty level (1-5)
            score: Score received (1-5)

        Returns:
            Next difficulty level (1-5)
        """
        # Adaptive difficulty adjustment rules
        if score == 5:
            # Excellent - increase difficulty
            next_diff = current_difficulty + 1
        elif score == 4:
            # Good - maintain or slightly increase
            next_diff = current_difficulty + \
                (1 if current_difficulty < 3 else 0)
        elif score == 3:
            # Fair - maintain difficulty
            next_diff = current_difficulty
        elif score == 2:
            # Poor - decrease difficulty
            next_diff = current_difficulty - 1
        else:
            # Incorrect - decrease difficulty more
            next_diff = current_difficulty - 2

        # Clamp to valid range (1-5)
        return max(1, min(5, next_diff))


# Utility function for quick evaluation
def evaluate_descriptive_answer(user_answer: str, reference_answer: str,
                                keywords: list = None) -> Dict:
    """
    Quick evaluation function for descriptive answers.

    Args:
        user_answer: User's answer
        reference_answer: Expected answer
        keywords: Optional important keywords

    Returns:
        Evaluation results dictionary
    """
    evaluator = DescriptiveAnswerEvaluator()
    return evaluator.evaluate_answer(user_answer, reference_answer, keywords)


if __name__ == "__main__":
    # Test the evaluator
    print("=" * 80)
    print("TESTING DESCRIPTIVE ANSWER EVALUATOR")
    print("=" * 80)

    evaluator = DescriptiveAnswerEvaluator()

    # Test case 1: Exact match
    print("\n1. Testing Exact Match:")
    result = evaluator.evaluate_answer(
        "Python is a high-level programming language",
        "Python is a high-level programming language"
    )
    print(f"   Score: {result['overall_score']}/5")
    print(f"   Similarity: {result['semantic_similarity']}")
    print(f"   Feedback: {result['feedback']}")

    # Test case 2: Paraphrased answer
    print("\n2. Testing Paraphrased Answer:")
    result = evaluator.evaluate_answer(
        "Python is a high-level language used for programming",
        "Python is a high-level programming language"
    )
    print(f"   Score: {result['overall_score']}/5")
    print(f"   Similarity: {result['semantic_similarity']}")
    print(f"   Feedback: {result['feedback']}")

    # Test case 3: Partially correct
    print("\n3. Testing Partially Correct Answer:")
    result = evaluator.evaluate_answer(
        "Python is a programming language",
        "Python is a high-level, interpreted programming language with dynamic typing"
    )
    print(f"   Score: {result['overall_score']}/5")
    print(f"   Similarity: {result['semantic_similarity']}")
    print(f"   Feedback: {result['feedback']}")

    # Test case 4: Incorrect answer
    print("\n4. Testing Incorrect Answer:")
    result = evaluator.evaluate_answer(
        "Java is the best language",
        "Python is a high-level programming language"
    )
    print(f"   Score: {result['overall_score']}/5")
    print(f"   Similarity: {result['semantic_similarity']}")
    print(f"   Feedback: {result['feedback']}")

    print("\n" + "=" * 80)
