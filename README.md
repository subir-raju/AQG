# Adaptive Question Generation Flask Application

A Flask-based adaptive question generation system that provides personalized tutoring for Algebra and Python programming. The application uses Llama 3.2 LLM to generate questions, evaluate answers, and adapt difficulty levels (1-5) based on learner performance.

## Features

- **Dual Subject Support**: Algebra and Python programming questions
- **Adaptive Difficulty**: Automatically adjusts from level 1 to 5 based on performance
- **LLM-Powered**: Uses Llama 3.2 for question generation and answer evaluation
- **Tabbed Interface**: Separate tabs for Algebra and Python with independent sessions
- **Session Management**: Track progress, view summaries, and resume sessions
- **Chat-style UI**: Modern, intuitive interface for question-answer interactions

## Prerequisites

- Conda (Anaconda or Miniconda)
- Python 3.9 or higher

## Setup Instructions

### 1. Create Conda Environment

```bash
conda env create -f environment.yml
```

This will create a conda environment named `aqg_env` with all required dependencies.

### 2. Activate the Environment

```bash
conda activate aqg_env
```

### 3. Configure Environment Variables

Create a `.env` file in the project root directory with the following content:

```
LLM_API_BASE=https://gptlab.rd.tuni.fi/students/ollama/v1
LLM_API_KEY=sk-ollama-gptlab-sami-student-c2dd9657919cf45b6ff3f4b328416d89
LLM_MODEL=llama3.2:latest
MAX_TURNS=15
FLASK_SECRET_KEY=your-secret-key-change-this-in-production
```

**Note**: Update `FLASK_SECRET_KEY` with a secure random string for production use.

### 4. Run the Application

```bash
python app.py
```

The application will start on `http://localhost:5000`

## Usage

1. **Open the Application**: Navigate to `http://localhost:5000` in your web browser

2. **Select Subject**: Click on either the "Algebra" or "Python" tab

3. **Start Session**: Click the "Start Session" button to begin

4. **Answer Questions**: 
   - Type your answer in the input field
   - Click "Submit Answer" or press Enter (Ctrl+Enter for Python code)
   - The system will evaluate your answer and provide feedback

5. **Skip Questions**: Click "I Don't Know" if you're unsure (resets difficulty to 1)

6. **End Session**: Click "End Session" to view your summary or let it auto-end after max turns

7. **Switch Tabs**: Switch between Algebra and Python tabs - each maintains its own session

## Project Structure

```
AQG/
├── environment.yml           # Conda environment specification
├── .env                      # Environment variables (create this)
├── app.py                    # Main Flask application
├── templates/
│   └── index.html           # Chat-style UI template
├── static/
│   ├── css/
│   │   └── style.css       # Styling
│   └── js/
│       └── script.js       # Client-side JavaScript
├── questions.py             # Algebra question bank
├── python_questions.py      # Python question bank
├── python_context.py        # Python language documentation
├── llm_client.py           # LLM API client
├── session_manager.py      # Session state management
├── utils.py                 # Helper functions
└── README.md               # This file
```

## API Endpoints

- `GET /` - Main application page
- `POST /api/start` - Start a new session
- `POST /api/answer` - Submit an answer
- `POST /api/skip` - Skip current question
- `POST /api/end` - End session and get summary
- `GET /api/resume` - Resume existing session for a subject

## Configuration

### Max Turns

The default maximum number of turns per session is 15. This can be configured in the `.env` file:

```
MAX_TURNS=20
```

### LLM Settings

LLM configuration is set in the `.env` file:

- `LLM_API_BASE`: Base URL for the LLM API
- `LLM_API_KEY`: API key for authentication
- `LLM_MODEL`: Model name to use (e.g., llama3.2:latest)

## Question Difficulty Levels

### Algebra
- **Level 1**: Basic arithmetic (addition, subtraction, multiplication, division)
- **Level 2**: Multi-digit operations, basic fractions
- **Level 3**: Order of operations, decimals, mixed fractions
- **Level 4**: Simple linear equations, fraction operations
- **Level 5**: Multi-step equations, word problems, advanced algebra

### Python
- **Level 1**: Basic syntax, variables, print statements, simple data types
- **Level 2**: If/else statements, loops, string operations
- **Level 3**: Functions, list operations, dictionaries
- **Level 4**: List comprehensions, error handling, file operations
- **Level 5**: Classes, decorators, generators, advanced topics

## Troubleshooting

### Environment Issues

If you encounter package conflicts:

```bash
conda env remove -n aqg_env
conda env create -f environment.yml
```

### LLM API Errors

- Verify your API credentials in `.env`
- Check network connectivity
- Ensure the LLM API endpoint is accessible

### Port Already in Use

If port 5000 is in use, modify `app.py`:

```python
app.run(debug=True, port=5001)  # Change port number
```

## Development

To run in development mode with auto-reload:

```python
# In app.py, already configured:
app.run(debug=True, port=5000)
```

## License

This project is for educational purposes.

## Support

For issues or questions, please check the project documentation or contact the development team.

