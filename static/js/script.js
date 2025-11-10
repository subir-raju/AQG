// Session state
let session = {
    sessionId: null,
    active: false,
    difficulty: 1,
    turn: 1,
    steps: [],
    difficultyHistory: [],
    currentQuestion: null,
    currentOptions: null,
    currentQuestionId: null,
    currentCorrectAnswer: null,
    currentCorrectAnswerLetter: null,
    currentExplanation: null,
    selectedOption: null
};

const MAX_TURNS = 15;

// Chart instance
let difficultyChart = null;

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    initializeButtons();
    initializeModal();
    initializeDifficultyGraph();
    initializeOptions();
});

// Initialize buttons
function initializeButtons() {
    document.getElementById('start-btn').addEventListener('click', startSession);
    document.getElementById('end-btn').addEventListener('click', endSession);
    document.getElementById('submit-btn').addEventListener('click', submitAnswer);
    document.getElementById('skip-btn').addEventListener('click', skipQuestion);
    
    // Allow Enter key to submit
    document.getElementById('text-input').addEventListener('keypress', function(e) {
        if (e.key === 'Enter' && !document.getElementById('submit-btn').disabled) {
            submitAnswer();
        }
    });
}

// Initialize option buttons
function initializeOptions() {
    const optionButtons = document.querySelectorAll('.option-btn');
    optionButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            selectOption(this.getAttribute('data-option'));
        });
    });
}

// Select an option
function selectOption(option) {
    session.selectedOption = option;
    
    // Visual feedback
    document.querySelectorAll('.option-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    document.querySelector(`[data-option="${option}"]`).classList.add('selected');
    
    // Enable submit button
    document.getElementById('submit-btn').disabled = false;
}

// Initialize modal
function initializeModal() {
    const modal = document.getElementById('summary-modal');
    const closeBtn = document.querySelector('.close');
    
    closeBtn.onclick = function() {
        modal.style.display = 'none';
    };
    
    window.onclick = function(event) {
        if (event.target == modal) {
            modal.style.display = 'none';
        }
    };
}

// Initialize difficulty graph
function initializeDifficultyGraph() {
    const ctx = document.getElementById('difficulty-chart').getContext('2d');
    difficultyChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Difficulty Level',
                data: [],
                borderColor: 'rgb(75, 192, 192)',
                backgroundColor: 'rgba(75, 192, 192, 0.1)',
                tension: 0.1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    max: 5,
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

// Update difficulty graph
function updateDifficultyGraph(turn, difficulty) {
    session.difficultyHistory.push({turn, difficulty});
    difficultyChart.data.labels.push(`Q${turn}`);
    difficultyChart.data.datasets[0].data.push(difficulty);
    difficultyChart.update();
}

// API call helper
async function apiCall(endpoint, method = 'GET', data = null) {
    try {
        const options = {
            method,
            headers: {
                'Content-Type': 'application/json'
            }
        };
        
        if (data) {
            options.body = JSON.stringify(data);
        }
        
        const response = await fetch(endpoint, options);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Request failed');
        }
        
        return await response.json();
    } catch (error) {
        console.error('API call failed:', error);
        alert(`Error: ${error.message}`);
        return null;
    }
}

// Get selected sections
function getSelectedSections() {
    const checkboxes = document.querySelectorAll('.checkbox-group input[type="checkbox"]:checked');
    return Array.from(checkboxes).map(cb => cb.value);
}

// Start Session
async function startSession() {
    const sections = getSelectedSections();
    
    if (sections.length === 0) {
        alert('Please select at least one topic!');
        return;
    }
    
    const result = await apiCall('/api/start', 'POST', { sections });
    
    if (result) {
        session.sessionId = result.session_id;
        session.active = true;
        session.difficulty = result.difficulty;
        session.turn = result.turn;
        session.steps = [];
        session.difficultyHistory = [];
        session.selectedOption = null;
        
        // Initialize graph with starting difficulty
        updateDifficultyGraph(1, result.difficulty);
        
        // Display first question
        displayQuestion(result.question, result.options, result.section, result.type, result.correct_answer, result.question_id, result.explanation, result.correct_answer_letter);
        
        // Update UI
        updateProgress(result.turn, MAX_TURNS);
        updateDifficulty(result.difficulty);
        updateButtonStates(true);
        clearInputs();
    }
}

// Display question with options
function displayQuestion(question, options, section, type, correctAnswer, questionId, explanation, correctAnswerLetter) {
    document.getElementById('question-text').textContent = question;
    document.getElementById('question-section').textContent = `${section} - ${type || ''}`;
    
    // Store current question data
    session.currentQuestion = question;
    session.currentOptions = options;
    session.currentCorrectAnswer = correctAnswer || '';
    session.currentCorrectAnswerLetter = correctAnswerLetter || '';
    session.currentQuestionId = questionId || '';
    session.currentExplanation = explanation || '';
    
    // Display options
    if (options) {
        document.getElementById('options-container').style.display = 'grid';
        document.getElementById('option-a').textContent = `A) ${options.A}`;
        document.getElementById('option-b').textContent = `B) ${options.B}`;
        document.getElementById('option-c').textContent = `C) ${options.C}`;
        document.getElementById('option-d').textContent = `D) ${options.D}`;
        
        // Clear previous selection
        document.querySelectorAll('.option-btn').forEach(btn => {
            btn.classList.remove('selected', 'correct', 'incorrect');
        });
        session.selectedOption = null;
    } else {
        document.getElementById('options-container').style.display = 'none';
    }
}

// Submit Answer
async function submitAnswer() {
    const textAnswer = document.getElementById('text-input').value.trim();
    const answer = session.selectedOption || textAnswer;
    
    if (!answer) {
        alert('Please select an option or enter an answer!');
        return;
    }
    
    // Prepare question_data for the backend
    const questionData = {
        question: session.currentQuestion,
        options: session.currentOptions,
        question_id: session.currentQuestionId,
        correct_answer: session.currentCorrectAnswer,
        correct_answer_letter: session.currentCorrectAnswerLetter,
        explanation: session.currentExplanation
    };
    
    const result = await apiCall('/api/answer', 'POST', { 
        session_id: session.sessionId,
        answer: answer,
        question_data: questionData
    });
    
    if (result) {
        // Store correct answer for history
        session.currentCorrectAnswer = result.correct_answer;
        
        // Add to history
        addToHistory(session.currentQuestion, answer, result.correctness, result.similarity_score, result.feedback, result.correct_answer);
        
        // Update session state
        session.difficulty = result.next_difficulty;
        session.turn = result.turn;
        
        // Update graph
        updateDifficultyGraph(result.turn, result.next_difficulty);
        
        // Update UI
        updateProgress(result.turn, MAX_TURNS);
        updateDifficulty(result.next_difficulty);
        
        if (result.session_ended) {
            showSummary(result.summary);
            resetSession();
        } else if (result.next_question) {
            // Display next question
            displayQuestion(
                result.next_question, 
                result.next_options, 
                result.next_section, 
                result.next_type,
                result.next_correct_answer,
                result.next_question_id,
                result.next_explanation,
                result.next_correct_answer_letter
            );
            clearInputs();
        }
    }
}

// Skip Question
async function skipQuestion() {
    if (!confirm('Are you sure you want to skip this question?')) {
        return;
    }
    
    const result = await apiCall('/api/skip', 'POST', { 
        session_id: session.sessionId 
    });
    
    if (result) {
        addToHistory(session.currentQuestion, '[SKIPPED]', false, 0, result.feedback, result.expected_answer);
        
        session.difficulty = result.difficulty;
        session.turn = result.turn;
        
        if (result.next_question) {
            displayQuestion(
                result.next_question, 
                result.next_options,
                result.next_section || '',
                result.next_type || '',
                result.next_correct_answer || '',
                result.next_question_id || '',
                result.next_explanation || '',
                result.next_correct_answer_letter || ''
            );
            clearInputs();
        }
        
        updateProgress(result.turn, MAX_TURNS);
        updateDifficulty(result.difficulty);
    }
}

// End Session
async function endSession() {
    if (!confirm('Are you sure you want to end the session?')) {
        return;
    }
    
    const result = await apiCall('/api/end', 'POST', { 
        session_id: session.sessionId 
    });
    
    if (result) {
        showSummary(result.summary);
        resetSession();
    }
}

// Add to history
function addToHistory(question, answer, correctness, score, feedback, correctAnswer) {
    const stepsList = document.getElementById('steps-list');
    const stepDiv = document.createElement('div');
    stepDiv.className = `step ${correctness ? 'correct' : 'incorrect'}`;
    
    stepDiv.innerHTML = `
        <div class="step-header">
            <span class="step-icon">${correctness ? '✓' : '✗'}</span>
            <span class="step-number">Question ${session.turn}</span>
            <span class="step-score">Score: ${(score * 100).toFixed(0)}%</span>
        </div>
        <div class="step-content">
            <p><strong>Q:</strong> ${question}</p>
            <p><strong>Your Answer:</strong> ${answer}</p>
            ${correctAnswer ? `<p><strong>Correct Answer:</strong> ${correctAnswer}</p>` : ''}
            <p class="feedback">${feedback}</p>
        </div>
    `;
    
    stepsList.insertBefore(stepDiv, stepsList.firstChild);
}

// Show summary modal
function showSummary(summary) {
    const modal = document.getElementById('summary-modal');
    const content = document.getElementById('summary-content');
    
    const correctCount = summary.correct_count;
    const totalCount = summary.total_count;
    const percentage = totalCount > 0 ? ((correctCount / totalCount) * 100).toFixed(1) : 0;
    
    content.innerHTML = `
        <div class="summary-stats">
            <div class="stat">
                <h3>${correctCount}/${totalCount}</h3>
                <p>Correct Answers</p>
            </div>
            <div class="stat">
                <h3>${percentage}%</h3>
                <p>Success Rate</p>
            </div>
            <div class="stat">
                <h3>${summary.average_score.toFixed(1)}</h3>
                <p>Average Score</p>
            </div>
        </div>
        <button class="btn btn-primary" onclick="location.reload()">Start New Session</button>
    `;
    
    modal.style.display = 'block';
}

// Reset session
function resetSession() {
    session = {
        sessionId: null,
        active: false,
        difficulty: 1,
        turn: 1,
        steps: [],
        difficultyHistory: [],
        currentQuestion: null,
        currentOptions: null,
        selectedOption: null
    };
    
    updateButtonStates(false);
    document.getElementById('question-text').textContent = 'Click "Start Session" to begin';
    document.getElementById('options-container').style.display = 'none';
    clearInputs();
    
    // Reset graph
    difficultyChart.data.labels = [];
    difficultyChart.data.datasets[0].data = [];
    difficultyChart.update();
}

// Update progress
function updateProgress(turn, max) {
    const percentage = (turn / max) * 100;
    document.getElementById('progress-text').textContent = `${turn} / ${max}`;
    document.getElementById('progress-fill').style.width = `${percentage}%`;
}

// Update difficulty display
function updateDifficulty(difficulty) {
    document.getElementById('difficulty').textContent = `Difficulty: ${difficulty}`;
}

// Update button states
function updateButtonStates(active) {
    document.getElementById('start-btn').disabled = active;
    document.getElementById('end-btn').disabled = !active;
    document.getElementById('submit-btn').disabled = !active;
    document.getElementById('skip-btn').disabled = !active;
    document.getElementById('text-input').disabled = !active;
    
    // Disable section selection during session
    document.querySelectorAll('.checkbox-group input[type="checkbox"]').forEach(cb => {
        cb.disabled = active;
    });
}

// Clear inputs
function clearInputs() {
    document.getElementById('text-input').value = '';
    document.querySelectorAll('.option-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    session.selectedOption = null;
    document.getElementById('submit-btn').disabled = true;
}
