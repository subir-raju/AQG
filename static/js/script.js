// Session state for each subject
const sessions = {
    algebra: {
        sessionId: null,
        active: false,
        difficulty: 1,
        turn: 1,
        steps: [],
        difficultyHistory: []  // Track difficulty over time: [{turn: 1, difficulty: 1}, ...]
    },
    python: {
        sessionId: null,
        active: false,
        difficulty: 1,
        turn: 1,
        steps: [],
        difficultyHistory: []  // Track difficulty over time
    }
};

let currentTab = 'algebra';
const MAX_TURNS = 15;

// Chart instances
const difficultyCharts = {
    algebra: null,
    python: null
};

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    initializeTabs();
    initializeButtons();
    initializeModal();
    initializeDifficultyGraphs();
});

// Tab switching
function initializeTabs() {
    const tabButtons = document.querySelectorAll('.tab-btn');
    
    tabButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const subject = btn.dataset.subject;
            switchTab(subject);
        });
    });
}

function switchTab(subject) {
    // Update active tab button
    document.querySelectorAll('.tab-btn').forEach(b => {
        b.classList.toggle('active', b.dataset.subject === subject);
    });
    
    // Update active dashboard
    document.querySelectorAll('.dashboard-card').forEach(card => {
        card.classList.toggle('active', card.id === `${subject}-dashboard`);
    });
    
    currentTab = subject;
    
    // Try to resume session for this subject
    resumeSession(subject);
}

// Button initialization
function initializeButtons() {
    // Algebra buttons
    document.getElementById('algebra-start').addEventListener('click', () => startSession('algebra'));
    document.getElementById('algebra-submit').addEventListener('click', () => submitAnswer('algebra'));
    document.getElementById('algebra-skip').addEventListener('click', () => skipQuestion('algebra'));
    document.getElementById('algebra-end').addEventListener('click', () => endSession('algebra'));
    
    // Python buttons
    document.getElementById('python-start').addEventListener('click', () => startSession('python'));
    document.getElementById('python-submit').addEventListener('click', () => submitAnswer('python'));
    document.getElementById('python-skip').addEventListener('click', () => skipQuestion('python'));
    document.getElementById('python-end').addEventListener('click', () => endSession('python'));
    
    // Enter key support
    document.getElementById('algebra-input').addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            if (!document.getElementById('algebra-submit').disabled) {
                submitAnswer('algebra');
            }
        }
    });
    
    document.getElementById('python-input').addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && e.ctrlKey) {
            e.preventDefault();
            if (!document.getElementById('python-submit').disabled) {
                submitAnswer('python');
            }
        }
    });
}

// Modal initialization
function initializeModal() {
    const modal = document.getElementById('summary-modal');
    const closeBtn = modal.querySelector('.close');
    
    closeBtn.addEventListener('click', () => {
        modal.style.display = 'none';
    });
    
    window.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.style.display = 'none';
        }
    });
}

// Initialize Difficulty Graphs
function initializeDifficultyGraphs() {
    ['algebra', 'python'].forEach(subject => {
        const ctx = document.getElementById(`${subject}-difficulty-chart`);
        if (ctx) {
            difficultyCharts[subject] = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Difficulty Level',
                        data: [],
                        borderColor: '#34c759',
                        backgroundColor: 'rgba(52, 199, 89, 0.1)',
                        borderWidth: 2,
                        tension: 0.4,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: false,
                            min: 0.5,
                            max: 5.5,
                            ticks: {
                                stepSize: 1,
                                callback: function(value) {
                                    return value;
                                }
                            },
                            title: {
                                display: true,
                                text: 'Difficulty Level'
                            }
                        },
                        x: {
                            title: {
                                display: true,
                                text: 'Turn Number'
                            }
                        }
                    },
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top'
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    return `Difficulty: ${context.parsed.y}`;
                                }
                            }
                        }
                    }
                }
            });
        }
    });
}

// Update Difficulty Graph
function updateDifficultyGraph(subject, turn, difficulty) {
    const chart = difficultyCharts[subject];
    if (!chart) return;
    
    // Add data point
    sessions[subject].difficultyHistory.push({ turn: turn, difficulty: difficulty });
    
    // Update chart
    chart.data.labels.push(`Turn ${turn}`);
    chart.data.datasets[0].data.push(difficulty);
    
    // Initialize point colors arrays if they don't exist
    if (!chart.data.datasets[0].pointBackgroundColor) {
        chart.data.datasets[0].pointBackgroundColor = [];
        chart.data.datasets[0].pointBorderColor = [];
    }
    
    // Add color for new point based on difficulty
    let pointColor, borderColor;
    if (difficulty >= 4) {
        pointColor = '#34c759';  // Green
        borderColor = '#34c759';
    } else if (difficulty >= 3) {
        pointColor = '#ffcc00';  // Yellow
        borderColor = '#ffcc00';
    } else {
        pointColor = '#ff3b30';  // Red
        borderColor = '#ff3b30';
    }
    
    chart.data.datasets[0].pointBackgroundColor.push(pointColor);
    chart.data.datasets[0].pointBorderColor.push(borderColor);
    
    // Update fill color dynamically
    chart.data.datasets[0].backgroundColor = difficulty >= 4 
        ? 'rgba(52, 199, 89, 0.1)' 
        : difficulty >= 3 
            ? 'rgba(255, 204, 0, 0.1)' 
            : 'rgba(255, 59, 48, 0.1)';
    
    chart.data.datasets[0].borderColor = borderColor;
    
    chart.update('active');
}

// Load difficulty history from session (for resume)
function loadDifficultyHistoryFromSession(subject, history) {
    if (!history || history.length === 0) return;
    
    // Clear existing data
    const chart = difficultyCharts[subject];
    if (!chart) return;
    
    chart.data.labels = [];
    chart.data.datasets[0].data = [];
    sessions[subject].difficultyHistory = [];
    
    // Rebuild from history
    history.forEach((item, index) => {
        const turn = index + 1;
        const difficulty = item.difficulty || 1;
        updateDifficultyGraph(subject, turn, difficulty);
    });
    
    chart.update();
}

// API Calls
async function apiCall(endpoint, method = 'GET', data = null) {
    try {
        const options = {
            method: method,
            headers: {
                'Content-Type': 'application/json',
            }
        };
        
        if (data) {
            options.body = JSON.stringify(data);
        }
        
        const response = await fetch(endpoint, options);
        
        // Check Content-Type before parsing
        const contentType = response.headers.get('content-type') || '';
        const isJson = contentType.includes('application/json');
        const isHtml = contentType.includes('text/html');
        
        let result;
        let text = '';
        
        // Get response as text first to check for HTML
        try {
            text = await response.clone().text();
        } catch (e) {
            text = '';
        }
        
        // Check if response is HTML
        if (isHtml || text.trim().startsWith('<!') || text.trim().startsWith('<html')) {
            console.error('Received HTML response instead of JSON:', text.substring(0, 500));
            throw new Error('Server returned HTML error page. Please check server logs.');
        }
        
        // Try to parse as JSON
        if (isJson) {
            try {
                result = await response.json();
            } catch (e) {
                try {
                    result = JSON.parse(text);
                } catch (parseError) {
                    console.error('Failed to parse JSON response:', text.substring(0, 200));
                    throw new Error('Invalid JSON response from server.');
                }
            }
        } else if (text) {
            try {
                result = JSON.parse(text);
            } catch (e) {
                console.error('Failed to parse response as JSON:', text.substring(0, 200));
                throw new Error('Server returned non-JSON response.');
            }
        } else {
            try {
                result = await response.json();
            } catch (e) {
                throw new Error('Could not parse server response.');
            }
        }
        
        if (!response.ok) {
            throw new Error(result.error || `Request failed with status ${response.status}`);
        }
        
        return result;
    } catch (error) {
        console.error('API Error:', error);
        
        let errorMessage = 'An error occurred';
        if (error.message.includes('HTML')) {
            errorMessage = 'Server error. Please try again or check your connection.';
        } else if (error.message.includes('fetch')) {
            errorMessage = 'Connection error. Please check your internet connection.';
        } else {
            errorMessage = error.message || 'An unexpected error occurred.';
        }
        
        showError(currentTab, errorMessage);
        return null;
    }
}

// Start Session
async function startSession(subject) {
    const result = await apiCall('/api/start', 'POST', { subject });
    
    if (result) {
        sessions[subject].sessionId = result.session_id;
        sessions[subject].active = true;
        sessions[subject].difficulty = result.difficulty;
        sessions[subject].turn = result.turn;
        sessions[subject].steps = [];
        sessions[subject].difficultyHistory = [];
        
        // Initialize graph with starting difficulty
        updateDifficultyGraph(subject, 1, result.difficulty);
        
        // Update UI
        updateQuestion(subject, result.question, result.difficulty);
        updateProgress(subject, result.turn, MAX_TURNS);
        updateDifficulty(subject, result.difficulty);
        updateButtonStates(subject, true);
        clearInput(subject);
    }
}

// Resume Session
async function resumeSession(subject) {
    if (sessions[subject].active && sessions[subject].sessionId) {
        return;
    }
    
    const result = await apiCall(`/api/resume?subject=${subject}`, 'GET');
    
    if (result) {
        sessions[subject].sessionId = result.session_id;
        sessions[subject].active = true;
        sessions[subject].difficulty = result.difficulty;
        sessions[subject].turn = result.turn;
        
        // Load difficulty history if resuming
        if (result.resumed) {
            // Get history from API to rebuild graph
            // For now, we'll start fresh but could fetch history if needed
            sessions[subject].difficultyHistory = [];
            updateDifficultyGraph(subject, result.turn, result.difficulty);
        } else {
            // New session
            sessions[subject].difficultyHistory = [];
            updateDifficultyGraph(subject, 1, result.difficulty);
        }
        
        updateQuestion(subject, result.question, result.difficulty);
        updateProgress(subject, result.turn, MAX_TURNS);
        updateDifficulty(subject, result.difficulty);
        updateButtonStates(subject, true);
    }
}

// Submit Answer
async function submitAnswer(subject) {
    const inputElement = document.getElementById(`${subject}-input`);
    const answer = inputElement.value.trim();
    
    if (!answer) {
        showError(subject, 'Please provide an answer.');
        return;
    }
    
    if (!sessions[subject].sessionId) {
        showError(subject, 'Please start a session first.');
        return;
    }
    
    const submitBtn = document.getElementById(`${subject}-submit`);
    submitBtn.disabled = true;
    submitBtn.textContent = 'Processing...';
    
    const result = await apiCall('/api/answer', 'POST', {
        session_id: sessions[subject].sessionId,
        answer: answer
    });
    
    submitBtn.disabled = false;
    submitBtn.textContent = 'Submit';
    
    if (result) {
        if (result.session_ended) {
            displaySummary(result.summary);
            updateButtonStates(subject, false);
            sessions[subject].active = false;
            showError(subject, 'Session completed!');
        } else {
            // Add step to history
            addStep(subject, {
                question: getCurrentQuestion(subject),
                answer: answer,
                correctness: result.correctness,
                feedback: result.feedback,
                difficulty: sessions[subject].difficulty,
                similarity_score: result.similarity_score || 3,
                expected_answer: result.expected_answer || null
            });
            
            // Update session state
            sessions[subject].difficulty = result.next_difficulty;
            sessions[subject].turn = result.turn;
            
            // Update difficulty graph
            updateDifficultyGraph(subject, result.turn, result.next_difficulty);
            
            // Update UI
            updateQuestion(subject, result.next_question, result.next_difficulty);
            updateProgress(subject, result.turn, MAX_TURNS);
            updateDifficulty(subject, result.next_difficulty);
            
            clearInput(subject);
        }
    }
}

// Skip Question
async function skipQuestion(subject) {
    if (!sessions[subject].sessionId) {
        showError(subject, 'Please start a session first.');
        return;
    }
    
    const result = await apiCall('/api/skip', 'POST', {
        session_id: sessions[subject].sessionId
    });
    
    if (result) {
        addStep(subject, {
            question: getCurrentQuestion(subject),
            answer: '[SKIPPED]',
            correctness: false,
            feedback: result.feedback,
            difficulty: sessions[subject].difficulty,
            similarity_score: 1,
            expected_answer: result.expected_answer || null
        });
        
        sessions[subject].difficulty = result.difficulty;
        sessions[subject].turn = result.turn;
        
        // Update difficulty graph
        updateDifficultyGraph(subject, result.turn, result.difficulty);
        
        updateQuestion(subject, result.next_question, result.difficulty);
        updateProgress(subject, result.turn, MAX_TURNS);
        updateDifficulty(subject, result.difficulty);
        
        clearInput(subject);
    }
}

// End Session
async function endSession(subject) {
    if (!sessions[subject].sessionId) {
        showError(subject, 'No active session.');
        return;
    }
    
    const result = await apiCall('/api/end', 'POST', {
        session_id: sessions[subject].sessionId
    });
    
    if (result && result.summary) {
        displaySummary(result.summary);
        sessions[subject].active = false;
        updateButtonStates(subject, false);
    }
}

// UI Update Functions
function updateQuestion(subject, question, difficulty) {
    const questionText = document.getElementById(`${subject}-question-text`);
    questionText.textContent = question;
}

function getCurrentQuestion(subject) {
    return document.getElementById(`${subject}-question-text`).textContent;
}

function updateProgress(subject, current, total) {
    const progressText = document.getElementById(`${subject}-progress-text`);
    const progressFill = document.getElementById(`${subject}-progress-fill`);
    
    progressText.textContent = `${current} / ${total}`;
    const percentage = (current / total) * 100;
    progressFill.style.width = `${percentage}%`;
}

function updateDifficulty(subject, difficulty) {
    const difficultyBadge = document.getElementById(`${subject}-difficulty`);
    difficultyBadge.textContent = `Difficulty: ${difficulty}`;
}

function addStep(subject, stepData) {
    const stepsList = document.getElementById(`${subject}-steps-list`);
    const stepItem = document.createElement('div');
    
    // Determine step status based on similarity score
    const score = stepData.similarity_score || (stepData.correctness ? 5 : 1);
    let statusClass = 'pending';
    let statusIcon = '○';
    
    if (score >= 4) {
        statusClass = 'completed';
        statusIcon = '✓';
    } else if (score == 3) {
        statusClass = 'partial';
        statusIcon = '◐';
    } else {
        statusClass = 'incorrect';
        statusIcon = '✗';
    }
    
    stepItem.className = `step-item ${statusClass}`;
    
    const timestamp = new Date().toLocaleTimeString();
    
    // Score badge colors
    const scoreColors = {
        5: '#34c759',
        4: '#30d158',
        3: '#ffcc00',
        2: '#ff9500',
        1: '#ff3b30'
    };
    const scoreColor = scoreColors[score] || '#6e6e73';
    
    // Build expected answer display if available
    let expectedAnswerHTML = '';
    if (stepData.expected_answer) {
        expectedAnswerHTML = `<div class="step-expected-answer">Correct answer: <span class="expected-answer-text">${stepData.expected_answer}</span></div>`;
    }
    
    stepItem.innerHTML = `
        <div class="step-icon" style="background: ${scoreColor}">${statusIcon}</div>
        <div class="step-content">
            <div class="step-question">${stepData.question}</div>
            <div class="step-answer">Your answer: ${stepData.answer}</div>
            ${expectedAnswerHTML}
            <div class="step-feedback">${stepData.feedback}</div>
            <div class="step-meta">
                <span class="similarity-score" style="background: ${scoreColor}20; color: ${scoreColor}; padding: 4px 8px; border-radius: 4px; font-weight: 600;">Score: ${score}/5</span>
                <span>Difficulty: ${stepData.difficulty}</span>
                <span class="step-timestamp">${timestamp}</span>
            </div>
        </div>
    `;
    
    stepsList.insertBefore(stepItem, stepsList.firstChild);
}

function clearInput(subject) {
    const inputElement = document.getElementById(`${subject}-input`);
    inputElement.value = '';
    inputElement.focus();
}

function updateButtonStates(subject, active) {
    const startBtn = document.getElementById(`${subject}-start`);
    const submitBtn = document.getElementById(`${subject}-submit`);
    const skipBtn = document.getElementById(`${subject}-skip`);
    const endBtn = document.getElementById(`${subject}-end`);
    const inputElement = document.getElementById(`${subject}-input`);
    
    if (active) {
        startBtn.disabled = true;
        submitBtn.disabled = false;
        skipBtn.disabled = false;
        endBtn.disabled = false;
        inputElement.disabled = false;
    } else {
        startBtn.disabled = false;
        submitBtn.disabled = true;
        skipBtn.disabled = true;
        endBtn.disabled = true;
        inputElement.disabled = true;
    }
}

function showError(subject, message) {
    // Simple error display - could be enhanced with toast notifications
    const questionText = document.getElementById(`${subject}-question-text`);
    const originalText = questionText.textContent;
    questionText.textContent = message;
    questionText.style.color = '#ff3b30';
    
    setTimeout(() => {
        questionText.textContent = originalText;
        questionText.style.color = '';
    }, 3000);
}

function displaySummary(summary) {
    const modal = document.getElementById('summary-modal');
    const content = document.getElementById('summary-content');
    
    const avgScore = summary.average_score || 0;
    const scoreColors = {
        5: '#34c759',
        4: '#30d158',
        3: '#ffcc00',
        2: '#ff9500',
        1: '#ff3b30'
    };
    
    content.innerHTML = `
        <div class="summary-stats">
            <div class="stat-box">
                <div class="stat-value">${summary.total_turns}</div>
                <div class="stat-label">Total Turns</div>
            </div>
            <div class="stat-box">
                <div class="stat-value">${summary.correct_count}/${summary.total_count}</div>
                <div class="stat-label">Correct</div>
            </div>
            <div class="stat-box">
                <div class="stat-value">${avgScore.toFixed(1)}</div>
                <div class="stat-label">Avg Score</div>
            </div>
            <div class="stat-box">
                <div class="stat-value">${summary.subject}</div>
                <div class="stat-label">Subject</div>
            </div>
        </div>
        <h3>Session Details</h3>
        <div class="summary-items">
            ${summary.questions.map((q, i) => {
                const score = summary.similarity_scores ? summary.similarity_scores[i] : (summary.correctness[i] ? 5 : 1);
                const scoreColor = scoreColors[score] || '#6e6e73';
                return `
                <div class="summary-item">
                    <strong>Q${i + 1}:</strong> ${q}<br>
                    <strong>Answer:</strong> ${summary.answers[i]}<br>
                    <strong>Similarity Score:</strong> <span style="color: ${scoreColor}; font-weight: 600;">${score}/5</span><br>
                    <strong>Correct:</strong> ${summary.correctness[i] ? '✓' : '✗'}<br>
                    <strong>Difficulty:</strong> ${summary.difficulty_path[i]}<br>
                    <strong>Feedback:</strong> ${summary.feedback[i]}
                </div>
            `;
            }).join('')}
        </div>
    `;
    
    modal.style.display = 'block';
}
