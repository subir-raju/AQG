// Session state
let session = {
  sessionId: null,
  active: false,
  difficulty: 1,
  turn: 1,
  steps: [],
  difficultyHistory: [],
  currentQuestion: null,
  currentReferenceAnswer: null,
  currentKeywords: null,
};

const MAX_TURNS = 15;
let difficultyChart = null;

// INITIALIZATION

document.addEventListener("DOMContentLoaded", function () {
  console.log("🎓 Adaptive Descriptive Question Generator Loaded");
  initializeButtons();
  initializeDescriptiveInput();
  initializeModal();
  initializeDifficultyGraph();
});

// Initialize all buttons
function initializeButtons() {
  document.getElementById("start-btn").addEventListener("click", startSession);
  document.getElementById("end-btn").addEventListener("click", endSession);
  document.getElementById("submit-btn").addEventListener("click", submitAnswer);
  document.getElementById("skip-btn").addEventListener("click", skipQuestion);
}

// Initialize descriptive answer textarea
function initializeDescriptiveInput() {
  const descriptiveInput = document.getElementById("descriptive-input");
  const charCount = document.getElementById("char-count");
  const submitBtn = document.getElementById("submit-btn");

  if (descriptiveInput) {
    descriptiveInput.addEventListener("input", function () {
      const length = this.value.trim().length;
      charCount.textContent = length;

      // Enable submit button if there's text and session is active
      if (session.active) {
        submitBtn.disabled = length === 0;
      }
    });

    // Allow Ctrl/Cmd+Enter to submit
    descriptiveInput.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        if (!submitBtn.disabled) {
          submitAnswer();
        }
      }
    });
  }
}

// Initialize modal for summary
function initializeModal() {
  const modal = document.getElementById("summary-modal");
  const closeBtn = document.querySelector(".close");

  closeBtn.onclick = function () {
    modal.style.display = "none";
  };

  window.onclick = function (event) {
    if (event.target == modal) {
      modal.style.display = "none";
    }
  };
}

// Initialize difficulty progression chart
function initializeDifficultyGraph() {
  const ctx = document.getElementById("difficulty-chart").getContext("2d");
  difficultyChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: [],
      datasets: [
        {
          label: "Difficulty Level",
          data: [],
          borderColor: "rgb(75, 192, 192)",
          backgroundColor: "rgba(75, 192, 192, 0.1)",
          tension: 0.3,
          fill: true,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          beginAtZero: true,
          max: 5,
          min: 1,
          ticks: {
            stepSize: 1,
          },
          title: {
            display: true,
            text: "Difficulty Level",
          },
        },
        x: {
          title: {
            display: true,
            text: "Question Number",
          },
        },
      },
      plugins: {
        legend: {
          display: true,
          position: "top",
        },
      },
    },
  });
}

// Update difficulty graph with new data
function updateDifficultyGraph(turn, difficulty) {
  session.difficultyHistory.push({ turn, difficulty });
  difficultyChart.data.labels.push(`Q${turn}`);
  difficultyChart.data.datasets[0].data.push(difficulty);
  difficultyChart.update();
}

// API COMMUNICATION

// Generic API call helper
async function apiCall(endpoint, method = "GET", data = null) {
  try {
    const options = {
      method,
      headers: {
        "Content-Type": "application/json",
      },
    };

    if (data) {
      options.body = JSON.stringify(data);
    }

    const response = await fetch(endpoint, options);

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || "Request failed");
    }

    return await response.json();
  } catch (error) {
    console.error("API call failed:", error);
    alert(`Error: ${error.message}`);
    return null;
  }
}

// Get selected sections/topics
function getSelectedSections() {
  const checkboxes = document.querySelectorAll(
    '.checkbox-group input[type="checkbox"]:checked'
  );
  return Array.from(checkboxes).map((cb) => cb.value);
}

// SESSION MANAGEMENT

// Start a new session
async function startSession() {
  const sections = getSelectedSections();

  if (sections.length === 0) {
    alert("Please select at least one topic!");
    return;
  }

  console.log("Starting descriptive question session");

  // Always use descriptive mode
  const result = await apiCall("/api/start", "POST", {
    sections,
    question_type: "descriptive",
  });

  if (result) {
    // Initialize session state
    session.sessionId = result.session_id;
    session.active = true;
    session.difficulty = result.difficulty;
    session.turn = result.turn;
    session.steps = [];
    session.difficultyHistory = [];

    // Display first question
    displayDescriptiveQuestion(
      result.question,
      result.reference_answer,
      result.keywords
    );

    // Update UI
    updateProgress(result.turn, MAX_TURNS);
    updateDifficulty(result.difficulty);
    updateButtonStates(true);
    clearInput();

    // Show containers
    document.getElementById("question-card").style.display = "block";
    document.getElementById("graph-container").style.display = "block";

    // Initialize graph with starting difficulty
    updateDifficultyGraph(1, result.difficulty);
  }
}

// End the current session
async function endSession() {
  if (!confirm("Are you sure you want to end the session?")) {
    return;
  }

  const result = await apiCall("/api/end", "POST", {
    session_id: session.sessionId,
  });

  if (result) {
    showSummary(result.summary);
    resetSession();
  }
}

// Reset session to initial state
function resetSession() {
  session = {
    sessionId: null,
    active: false,
    difficulty: 1,
    turn: 1,
    steps: [],
    difficultyHistory: [],
    currentQuestion: null,
    currentReferenceAnswer: null,
    currentKeywords: null,
  };

  // Hide question and graph containers
  document.getElementById("question-card").style.display = "none";
  document.getElementById("graph-container").style.display = "none";

  // Clear history
  const stepsList = document.getElementById("steps-list");
  stepsList.innerHTML =
    '<p class="no-history">No answers yet. Start answering questions!</p>';

  // Reset graph
  difficultyChart.data.labels = [];
  difficultyChart.data.datasets[0].data = [];
  difficultyChart.update();

  updateButtonStates(false);
  clearInput();
}

// QUESTION DISPLAY

// Display a descriptive question
function displayDescriptiveQuestion(question, referenceAnswer, keywords) {
  console.log("Displaying descriptive question");

  // Update question text
  document.getElementById("question-text").textContent = question;
  document.getElementById("question-section").textContent =
    "Descriptive Question";

  // Store current question data
  session.currentQuestion = question;
  session.currentReferenceAnswer = referenceAnswer || "";
  session.currentKeywords = keywords || [];

  // Clear previous answer
  clearInput();
}

// ANSWER SUBMISSION

// Submit user's answer
async function submitAnswer() {
  const answer = document.getElementById("descriptive-input").value.trim();

  if (!answer) {
    alert("Please enter your answer!");
    return;
  }

  // Disable submit button to prevent double submission
  document.getElementById("submit-btn").disabled = true;

  // Prepare question data
  const questionData = {
    question: session.currentQuestion,
    reference_answer: session.currentReferenceAnswer,
    keywords: session.currentKeywords,
  };

  // Submit answer to backend
  const result = await apiCall("/api/answer", "POST", {
    session_id: session.sessionId,
    answer: answer,
    question_data: questionData,
  });

  if (result) {
    // Add to history display
    addToHistory(
      session.currentQuestion,
      answer,
      result.correctness,
      result.overall_score || result.similarity_score || 0,
      result.feedback,
      result.reference_answer
    );

    // Update session state
    session.difficulty = result.next_difficulty;
    session.turn = result.turn;

    // Update graph
    updateDifficultyGraph(result.turn, result.next_difficulty);

    // Update UI
    updateProgress(result.turn, MAX_TURNS);
    updateDifficulty(result.next_difficulty);

    // Check if session ended
    if (result.session_ended) {
      showSummary(result.summary);
      resetSession();
    } else if (result.next_question) {
      // Display next question
      displayDescriptiveQuestion(
        result.next_question,
        result.next_reference_answer,
        result.next_keywords
      );
      clearInput();
    }
  } else {
    // Re-enable submit button if error occurred
    document.getElementById("submit-btn").disabled = false;
  }
}

// Skip current question
async function skipQuestion() {
  if (!confirm("Are you sure you want to skip this question?")) {
    return;
  }

  // Set answer as "skip" and submit
  document.getElementById("descriptive-input").value = "skip";
  await submitAnswer();
}

// HISTORY & FEEDBACK

// Add answer to history display
function addToHistory(
  question,
  answer,
  correctness,
  score,
  feedback,
  correctAnswer
) {
  const stepsList = document.getElementById("steps-list");

  // Remove "no history" message if present
  const noHistory = stepsList.querySelector(".no-history");
  if (noHistory) {
    noHistory.remove();
  }

  // Create history item
  const stepDiv = document.createElement("div");
  stepDiv.className = `step-item ${correctness ? "completed" : "incorrect"}`;

  // Truncate long answers for display
  const displayAnswer =
    answer.length > 150 ? answer.substring(0, 150) + "..." : answer;
  const displayCorrectAnswer =
    correctAnswer && correctAnswer.length > 200
      ? correctAnswer.substring(0, 200) + "..."
      : correctAnswer;

  const scoreDisplay = typeof score === "number" ? score.toFixed(2) : score;
  const scoreLabel = typeof score === "number" && score <= 5 ? `/5` : "";

  stepDiv.innerHTML = `
        <div class="step-icon">${correctness ? "✓" : "✗"}</div>
        <div class="step-content">
            <div class="step-question"><strong>Q:</strong> ${question}</div>
            <div class="step-answer"><strong>Your Answer:</strong> ${displayAnswer}</div>
            ${
              correctAnswer
                ? `<div class="step-reference"><strong>Reference:</strong> ${displayCorrectAnswer}</div>`
                : ""
            }
            <div class="step-feedback"><strong>Feedback:</strong> ${feedback}</div>
            <div class="step-meta">
                <span class="score-badge ${
                  correctness ? "correct" : "incorrect"
                }">
                    Score: ${scoreDisplay}${scoreLabel}
                </span>
            </div>
        </div>
    `;

  stepsList.appendChild(stepDiv);

  // Scroll to bottom to show latest answer
  stepsList.scrollTop = stepsList.scrollHeight;
}

// SUMMARY DISPLAY

// Show session summary in modal
function showSummary(summary) {
  const modal = document.getElementById("summary-modal");
  const content = document.getElementById("summary-content");

  // Calculate performance grade
  const successRate = summary.success_rate;
  let grade = "Needs Improvement";
  let gradeColor = "#f44336";

  if (successRate >= 80) {
    grade = "Excellent";
    gradeColor = "#4CAF50";
  } else if (successRate >= 60) {
    grade = "Good";
    gradeColor = "#2196F3";
  } else if (successRate >= 40) {
    grade = "Fair";
    gradeColor = "#FF9800";
  }

  content.innerHTML = `
        <div class="summary-grade" style="text-align: center; margin-bottom: 20px;">
            <h1 style="color: ${gradeColor}; margin: 0;">${grade}</h1>
            <p style="font-size: 18px; color: #666;">Overall Performance</p>
        </div>
        
        <div class="summary-stats">
            <div class="stat-box">
                <div class="stat-value">${summary.total_questions}</div>
                <div class="stat-label">Total Questions</div>
            </div>
            <div class="stat-box">
                <div class="stat-value">${summary.correct_answers}</div>
                <div class="stat-label">Correct Answers</div>
            </div>
            <div class="stat-box">
                <div class="stat-value">${summary.success_rate.toFixed(
                  1
                )}%</div>
                <div class="stat-label">Success Rate</div>
            </div>
            <div class="stat-box">
                <div class="stat-value">${summary.average_score.toFixed(
                  2
                )}</div>
                <div class="stat-label">Average Score</div>
            </div>
        </div>
        
        <div class="summary-details">
            <p><strong>Starting Difficulty:</strong> Level 1</p>
            <p><strong>Final Difficulty:</strong> Level ${
              summary.final_difficulty
            }</p>
            <p><strong>Session Duration:</strong> ${summary.duration}</p>
        </div>
        
        <div class="summary-message">
            <p>${getSummaryMessage(successRate, summary.final_difficulty)}</p>
        </div>
    `;

  modal.style.display = "block";
}

// Get personalized summary message
function getSummaryMessage(successRate, finalDifficulty) {
  if (successRate >= 80 && finalDifficulty >= 4) {
    return "🎉 Outstanding performance! You demonstrated strong understanding across all difficulty levels.";
  } else if (successRate >= 60) {
    return "👍 Good work! Keep practicing to improve further.";
  } else if (successRate >= 40) {
    return "📚 Fair effort. Review the reference answers and try again to strengthen your understanding.";
  } else {
    return "💪 Don't worry! Learning takes time. Review the concepts and practice more.";
  }
}

// UI UPDATE FUNCTIONS

// Update progress bar
function updateProgress(current, max) {
  const percentage = (current / max) * 100;
  document.getElementById("progress-text").textContent = `${current} / ${max}`;
  document.getElementById("progress-fill").style.width = `${percentage}%`;
}

// Update difficulty badge
function updateDifficulty(difficulty) {
  const badge = document.getElementById("difficulty-badge");
  badge.textContent = `Difficulty: ${difficulty}`;

  // Update badge color based on difficulty
  badge.className = "difficulty-badge";
  if (difficulty >= 4) {
    badge.classList.add("difficulty-high");
  } else if (difficulty >= 3) {
    badge.classList.add("difficulty-medium");
  } else {
    badge.classList.add("difficulty-low");
  }
}

// Update button states
function updateButtonStates(active) {
  document.getElementById("submit-btn").disabled = !active;
  document.getElementById("skip-btn").disabled = !active;
  document.getElementById("end-btn").disabled = !active;
  document.getElementById("start-btn").disabled = active;
}

// Clear input field
function clearInput() {
  const descriptiveInput = document.getElementById("descriptive-input");
  if (descriptiveInput) {
    descriptiveInput.value = "";
    document.getElementById("char-count").textContent = "0";
  }
  document.getElementById("submit-btn").disabled = true;
}

console.log("✅ Adaptive Descriptive Question Generator initialized");
