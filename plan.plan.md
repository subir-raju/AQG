<!-- a0ad2990-e605-4562-88e8-ceed1b427d94 e67486b8-df86-4a7f-a2b8-55fc719e0838 -->
# Adaptive Question Generation Flask Application

## Overview

Build a text-only Flask tutor application that asks math questions (Algebra) and Python programming questions with adaptive difficulty (1-5), evaluates answers using Llama 3.2, adjusts difficulty based on performance, and logs session summaries. The application features a tabbed interface to switch between Algebra and Python question modes.

## File Structure

```
AQG/
├── environment.yml           # Conda environment specification
├── .env                      # Environment variables with credentials
├── app.py                    # Main Flask application
├── templates/
│   └── index.html           # Chat-style UI template with tabs (Algebra/Python)
├── static/
│   ├── css/
│   │   └── style.css       # Chat interface styling with tab support
│   └── js/
│       └── script.js       # Client-side JavaScript for chat interactions and tab switching
├── questions.py             # Question bank for Algebra and LLM-based question generation
├── python_questions.py      # Question bank for Python programming and LLM-based question generation
├── python_context.py        # Python programming language context and documentation
├── llm_client.py           # LLM API client for Llama 3.2 integration
├── session_manager.py      # Session state management (supports multiple subjects)
├── utils.py                 # Helper functions (JSON parsing, difficulty clamping)
└── README.md               # Setup and usage instructions
```

## Implementation Details

### 1. Environment Setup (`environment.yml`)

- Python 3.9+
- Flask, Flask-Session
- requests for LLM API calls
- python-dotenv for environment variables
- All necessary dependencies

### 2. Configuration (`.env`)

- `LLM_API_BASE`: https://gptlab.rd.tuni.fi/students/ollama/v1
- `LLM_API_KEY`: sk-ollama-gptlab-sami-student-c2dd9657919cf45b6ff3f4b328416d89
- `LLM_MODEL`: llama3.2:latest
- `MAX_TURNS`: 15 (configurable)
- `FLASK_SECRET_KEY`: generated secret for sessions

### 3. Core Application (`app.py`)

**Routes:**

- `GET /` - Render chat interface with tabs
- `POST /api/start` - Initialize new session (UC1) - supports subject parameter (algebra/python)
- `POST /api/answer` - Process answer, get LLM feedback, adapt difficulty (UC2)
- `POST /api/skip` - Handle "I don't know" responses, reset to difficulty 1 (UC3)
- `POST /api/end` - End session, return summary (UC4)
- `GET /api/resume` - Resume existing session (UC5, optional)

**Session State Structure:**

- `difficulty`: 1-5
- `turn`: current turn number
- `subject`: "algebra" or "python"
- `history`: list of {question, answer, correctness, difficulty, feedback}
- `session_id`: unique identifier

### 4. Question Management (`questions.py` - Algebra)

- Predefined Algebra question bank organized by difficulty (1-5)
- `generate_question_variation(difficulty, base_question, history)` - Uses LLM to generate variations
- Question selection logic: pick base question, generate variation if needed

**Sample Algebra Questions by Difficulty:**

- Level 1: Basic arithmetic (addition, subtraction, simple multiplication/division)
- Level 2: Multi-digit operations, basic fractions
- Level 3: Order of operations, decimals, mixed fractions
- Level 4: Simple linear equations (solve for x), fraction operations
- Level 5: Multi-step equations, word problems, advanced algebra

### 5. Python Question Management (`python_questions.py`)

- Predefined Python programming question bank organized by difficulty (1-5)
- `generate_question_variation(difficulty, base_question, history)` - Uses LLM to generate variations
- Question selection logic: pick base question, generate variation if needed
- Questions cover: variables, data types, control flow, functions, data structures, OOP, etc.

**Sample Python Questions by Difficulty:**

- Level 1: Basic syntax, variables, print statements, simple data types
- Level 2: If/else statements, loops, string operations
- Level 3: Functions, list operations, dictionaries
- Level 4: List comprehensions, error handling, file operations
- Level 5: Classes, decorators, generators, advanced topics

### 6. Python Context (`python_context.py`)

Contains comprehensive Python programming language documentation and context:

- Python syntax basics
- Data types and structures (list, dict, tuple, set)
- Control flow (if/else, loops)
- Functions and lambda expressions
- Object-oriented programming concepts
- Common libraries and modules
- Best practices and idioms
- Error handling and exceptions
- File operations
- List comprehensions and generator expressions
- Decorators and context managers

This context file will be used by the LLM to:
- Generate appropriate Python questions based on difficulty
- Evaluate Python code answers accurately
- Provide relevant feedback that references Python concepts

### 7. LLM Integration (`llm_client.py`)

**Functions:**

- `evaluate_answer(question, answer, history, current_difficulty, subject)` - Returns JSON:
  ```json
  {
    "correctness": true/false,
    "next_difficulty": 1-5,
    "micro_feedback": "string"
  }
  ```
  - For Algebra: evaluates mathematical correctness
  - For Python: evaluates code correctness, syntax, logic, and output

- `generate_question_variation(base_question, difficulty, history, subject)` - Returns question string
- `generate_python_question(difficulty, history)` - Generates Python questions using context from `python_context.py`
- Robust error handling and JSON parsing with auto-repair

### 8. Session Management (`session_manager.py`)

- In-memory session storage (dict) for MVP
- `create_session(subject="algebra")` - Initialize with difficulty=1, turn=1, subject
- `get_session(session_id)` - Retrieve session state
- `update_session(session_id, updates)` - Update difficulty, history, turn
- `end_session(session_id)` - Generate summary and cleanup
- Supports separate sessions per subject (can switch tabs without losing progress)

### 9. Utilities (`utils.py`)

- `clamp_difficulty(value)` - Ensure difficulty stays 1-5
- `parse_llm_json(response_text)` - Parse JSON with one retry on malformed JSON
- `is_skip_response(answer)` - Detect "idk", "skip", "pass", blank
- `validate_python_syntax(code)` - Basic Python syntax validation (optional)

### 10. Frontend (`templates/index.html`, `static/css/style.css`, `static/js/script.js`)

**Tab Interface:**
- Two tabs: "Algebra" and "Python"
- Active tab highlighting
- Separate chat interfaces per tab
- Tab switching preserves session state

**Chat-style UI:**
- Message bubbles for questions and answers
- Real-time message updates via AJAX
- "Start", "I don't know", "End Session" buttons
- Display questions, answers, feedback, difficulty changes
- Session summary display modal
- Subject-specific styling indicators

**JavaScript Functionality:**
- Tab switching logic
- Separate API calls per subject
- Session management per tab
- Code formatting for Python answers (syntax highlighting optional)

## Implementation Steps

1. Create `environment.yml` with conda dependencies
2. Create `.env` file with API credentials and config
3. Create `python_context.py` - Comprehensive Python language documentation and reference
4. Implement `llm_client.py` - LLM API wrapper with JSON parsing, supports both subjects
5. Implement `questions.py` - Algebra question bank and variation generator
6. Implement `python_questions.py` - Python question bank and variation generator
7. Implement `session_manager.py` - State management with subject support
8. Implement `utils.py` - Helper functions
9. Create Flask routes in `app.py` for all use cases with subject parameter
10. Build HTML template with tabbed chat UI
11. Add CSS styling for chat interface and tabs
12. Add JavaScript for API calls, UI updates, and tab switching
13. Create README with setup instructions

## Python Programming Language Context Details

The `python_context.py` file should include comprehensive documentation covering:

### Core Concepts
- Python version and characteristics
- Indentation and syntax rules
- Comments and docstrings
- Variables and naming conventions

### Data Types
- Numeric types (int, float, complex)
- Strings and string methods
- Boolean and None
- Type conversion

### Data Structures
- Lists: creation, indexing, slicing, methods
- Tuples: immutable sequences
- Dictionaries: key-value pairs, methods
- Sets: unique collections
- List comprehensions

### Control Flow
- Conditional statements (if, elif, else)
- Loops (for, while)
- Loop control (break, continue, pass)
- Ternary operators

### Functions
- Function definition and calls
- Parameters and arguments
- Return statements
- Lambda functions
- Scope and namespaces
- Decorators

### Object-Oriented Programming
- Classes and objects
- Methods and attributes
- Inheritance
- Special methods (__init__, __str__, etc.)
- Encapsulation concepts

### Modules and Packages
- Import statements
- Standard library overview
- Creating modules
- Package structure

### Error Handling
- Try/except blocks
- Common exception types
- Raising exceptions
- Finally and else clauses

### File Operations
- Reading and writing files
- File modes
- Context managers (with statements)

### Advanced Topics
- Generators and yield
- Iterators
- Context managers
- Comprehensions (list, dict, set)
- Unpacking and packing

This context will be referenced when generating Python questions and evaluating Python code answers.

## Use Cases (Updated for Dual Subjects)

**UC1 — Start Session**
- Trigger: Learner opens page, selects tab (Algebra/Python), clicks "Start"
- System initializes state: difficulty=1, turn=1, subject={selected}, empty history
- System shows first question for selected subject at level 1

**UC2 — Answer Question**
- Trigger: Learner submits an answer
- System packages: last item, user answer, small history, subject → sends to Llama 3.2
- LLM returns JSON: {correctness, next_difficulty, micro_feedback}
- System updates difficulty = clamp(1..5) and shows feedback + next question

**UC3 — "I don't know / skip"**
- Trigger: Learner submits "idk / skip / pass" or leaves blank
- System immediately resets difficulty = 1, shows gentle feedback, then asks a level-1 question next

**UC4 — End Session**
- Trigger: Learner clicks "End" or after max turns
- System shows session summary: QIDs, answers, correctness (from LLM), difficulty path, subject

**UC5 — Resume / Switch Tabs**
- Trigger: User switches between Algebra/Python tabs
- System maintains separate sessions per subject
- Each tab can be resumed independently

### To-dos

- [ ] Create environment.yml for conda environment aqg_env with Python 3.9+ and dependencies (Flask, requests, python-dotenv, etc.)
- [ ] Create .env file with LLM_API_BASE, LLM_API_KEY, LLM_MODEL, MAX_TURNS, and FLASK_SECRET_KEY
- [ ] Create python_context.py with comprehensive Python programming language documentation and context
- [ ] Implement llm_client.py with evaluate_answer() and generate_question_variation() functions, including robust JSON parsing with auto-repair, support for both algebra and python subjects
- [ ] Implement questions.py with predefined Algebra question bank (5 difficulty levels) and LLM-based variation generation
- [ ] Implement python_questions.py with predefined Python question bank (5 difficulty levels) and LLM-based variation generation
- [ ] Implement utils.py with clamp_difficulty(), parse_llm_json(), and is_skip_response() helper functions
- [ ] Implement session_manager.py for in-memory session storage with create, get, update, and end functions, supporting multiple subjects
- [ ] Implement app.py with Flask routes: /, /api/start, /api/answer, /api/skip, /api/end, /api/resume (all supporting subject parameter)
- [ ] Create templates/index.html with tabbed chat-style UI structure (Algebra and Python tabs) and message containers
- [ ] Create static/css/style.css with modern chat interface styling (message bubbles, buttons, layout) and tab styling
- [ ] Create static/js/script.js for API calls, message rendering, UI updates, and tab switching logic
- [ ] Create README.md with setup instructions (conda env, installation, running app)

