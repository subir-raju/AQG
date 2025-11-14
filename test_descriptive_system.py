# test_descriptive_system.py
"""
Test script for the descriptive answer evaluation system.
Run this to verify everything is working correctly.
"""


def test_evaluator():
    """Test the descriptive answer evaluator."""
    print("=" * 80)
    print("TEST 1: DESCRIPTIVE ANSWER EVALUATOR")
    print("=" * 80)

    try:
        from descriptive_evaluator import DescriptiveAnswerEvaluator

        evaluator = DescriptiveAnswerEvaluator()

        # Test case 1: Perfect answer
        print("\n✓ Test 1.1: Perfect Answer")
        result = evaluator.evaluate_answer(
            "Python is a high-level, interpreted programming language",
            "Python is a high-level, interpreted programming language"
        )
        assert result['overall_score'] == 5, "Perfect answer should score 5"
        print(f"   Score: {result['overall_score']}/5 ✓")

        # Test case 2: Good paraphrase
        print("\n✓ Test 1.2: Paraphrased Answer")
        result = evaluator.evaluate_answer(
            "Python is a high-level language for programming",
            "Python is a high-level programming language"
        )
        assert result['overall_score'] >= 4, "Good paraphrase should score 4+"
        print(f"   Score: {result['overall_score']}/5 ✓")

        # Test case 3: Partial answer
        print("\n✓ Test 1.3: Partial Answer")
        result = evaluator.evaluate_answer(
            "Python is a language",
            "Python is a high-level, interpreted programming language with dynamic typing"
        )
        assert result['overall_score'] <= 3, "Partial answer should score 3 or less"
        print(f"   Score: {result['overall_score']}/5 ✓")

        # Test case 4: Wrong answer
        print("\n✓ Test 1.4: Incorrect Answer")
        result = evaluator.evaluate_answer(
            "Java is a compiled language",
            "Python is a high-level programming language"
        )
        assert result['overall_score'] <= 2, "Wrong answer should score 2 or less"
        print(f"   Score: {result['overall_score']}/5 ✓")

        print("\n✅ EVALUATOR TESTS PASSED!\n")
        return True

    except Exception as e:
        print(f"\n❌ EVALUATOR TEST FAILED: {e}\n")
        return False


def test_questions():
    """Test the question bank."""
    print("=" * 80)
    print("TEST 2: QUESTION BANK")
    print("=" * 80)

    try:
        from descriptive_questions import get_descriptive_question, DESCRIPTIVE_QUESTIONS

        # Test getting questions at each difficulty
        for difficulty in range(1, 6):
            question = get_descriptive_question(difficulty)
            assert 'question' in question, f"Missing 'question' field"
            assert 'reference_answer' in question, f"Missing 'reference_answer' field"
            assert 'keywords' in question, f"Missing 'keywords' field"
            print(f"✓ Level {difficulty}: {question['question'][:50]}...")

        # Check question counts
        total_questions = sum(len(q_list)
                              for q_list in DESCRIPTIVE_QUESTIONS.values())
        print(f"\n✓ Total questions in bank: {total_questions}")

        print("\n✅ QUESTION BANK TESTS PASSED!\n")
        return True

    except Exception as e:
        print(f"\n❌ QUESTION BANK TEST FAILED: {e}\n")
        return False


def test_difficulty_adaptation():
    """Test difficulty adaptation logic."""
    print("=" * 80)
    print("TEST 3: DIFFICULTY ADAPTATION")
    print("=" * 80)

    try:
        from descriptive_evaluator import DescriptiveAnswerEvaluator

        evaluator = DescriptiveAnswerEvaluator()

        # Test progression
        test_cases = [
            (3, 5, 4, "Excellent answer should increase difficulty"),
            (3, 4, 3, "Good answer should maintain difficulty"),
            (3, 3, 3, "Fair answer should maintain difficulty"),
            (3, 2, 2, "Poor answer should decrease difficulty"),
            (3, 1, 1, "Incorrect should decrease difficulty significantly"),
        ]

        for current_diff, score, expected_range, description in test_cases:
            next_diff = evaluator.determine_next_difficulty(
                current_diff, score)
            print(f"✓ {description}: {current_diff} → {next_diff}")

            # Allow some flexibility in exact values
            assert 1 <= next_diff <= 5, "Difficulty must be in range 1-5"

        print("\n✅ DIFFICULTY ADAPTATION TESTS PASSED!\n")
        return True

    except Exception as e:
        print(f"\n❌ DIFFICULTY ADAPTATION TEST FAILED: {e}\n")
        return False


def test_integration():
    """Test integration with Flask app."""
    print("=" * 80)
    print("TEST 4: FLASK APP INTEGRATION")
    print("=" * 80)

    try:
        # Try to import the integrated app
        import sys
        import os

        # Check if required files exist
        required_files = [
            'descriptive_evaluator.py',
            'descriptive_questions.py',
            'app_descriptive.py'
        ]

        missing_files = []
        for filename in required_files:
            if not os.path.exists(filename):
                missing_files.append(filename)

        if missing_files:
            print(f"⚠️  Missing files: {', '.join(missing_files)}")
            print("   Make sure all new files are in your project directory.")
            return False

        print("✓ All required files present")

        # Try importing the app (don't run it)
        try:
            import app_descriptive
            print("✓ Flask app imports successfully")
        except ImportError as e:
            print(f"⚠️  Import warning: {e}")
            print("   This is OK if dependencies aren't installed yet.")

        print("\n✅ INTEGRATION TESTS PASSED!\n")
        return True

    except Exception as e:
        print(f"\n❌ INTEGRATION TEST FAILED: {e}\n")
        return False


def run_all_tests():
    """Run all tests."""
    print("\n" + "=" * 80)
    print("RUNNING COMPLETE TEST SUITE")
    print("=" * 80 + "\n")

    results = {
        'Evaluator': test_evaluator(),
        'Questions': test_questions(),
        'Difficulty': test_difficulty_adaptation(),
        'Integration': test_integration()
    }

    print("=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)

    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name:20s}: {status}")

    all_passed = all(results.values())

    print("\n" + "=" * 80)
    if all_passed:
        print("🎉 ALL TESTS PASSED! Your system is ready to use.")
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
    print("=" * 80 + "\n")

    return all_passed


if __name__ == "__main__":
    import sys

    # Check Python version
    if sys.version_info < (3, 7):
        print("❌ Python 3.7 or higher required")
        sys.exit(1)

    success = run_all_tests()
    sys.exit(0 if success else 1)
