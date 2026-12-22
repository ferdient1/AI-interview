const state = {
  sessionId: null,
  currentQuestion: null,
  mode: "text",
  targetRole: "",
  avatarSessionId: null,
};

const PRIYA_AVATAR = "https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=160&q=85";

const $ = (id) => document.getElementById(id);

function showScreen(id) {
  document.querySelectorAll(".screen").forEach((screen) => screen.classList.toggle("active", screen.id === id));
  $("clear-session").hidden = id === "welcome";
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function api(path, options = {}) {
  const response = await fetch(path, options);
  let data;
  try { data = await response.json(); } catch (_) { data = {}; }
  if (!response.ok) throw new Error(data.detail || "The request failed.");
  return data;
}

document.querySelectorAll("[data-next]").forEach((button) => {
  button.addEventListener("click", () => showScreen(button.dataset.next));
});

$("details-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = $("candidate-name").value.trim();
  const role = $("target-role").value.trim();
  $("details-error").textContent = "";
  if (!name || !role) {
    $("details-error").textContent = "Enter your name and target role.";
    return;
  }
  try {
    const data = await api("/api/interviews", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, target_role: role, interview_mode: "text" }),
    });
    state.sessionId = data.session_id;
    state.targetRole = role;
    $("review-role").value = role;
    showScreen("upload");
  } catch (error) {
    $("details-error").textContent = error.message;
  }
});

$("upload-button").addEventListener("click", async () => {
  const file = $("resume-file").files[0];
  $("upload-status").textContent = "";
  if (!file) {
    $("upload-status").textContent = "Choose a PDF resume.";
    return;
  }
  const form = new FormData();
  form.append("file", file);
  $("upload-button").disabled = true;
  $("upload-status").textContent = "Processing resume...";
  try {
    const data = await api(`/api/interviews/${state.sessionId}/resume`, { method: "POST", body: form });
    $("resume-summary").hidden = false;
    $("resume-summary").textContent = data.summary || "Resume processed. Review the summary before continuing.";
    $("role-review").hidden = false;
    $("resume-continue").hidden = false;
    $("upload-status").textContent = data.warnings.join(" ") || "Resume processed.";
  } catch (error) {
    $("upload-status").textContent = error.message;
  } finally {
    $("upload-button").disabled = false;
  }
});

$("resume-continue").addEventListener("click", async () => {
  const role = $("review-role").value.trim();
  if (!role) {
    $("upload-status").textContent = "Confirm the target role.";
    return;
  }
  try {
    await api(`/api/interviews/${state.sessionId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target_role: role }),
    });
    state.targetRole = role;
    showScreen("mode");
  } catch (error) {
    $("upload-status").textContent = error.message;
  }
});

document.querySelectorAll("[data-mode]").forEach((button) => {
  button.addEventListener("click", () => startInterview(button.dataset.mode));
});

const modeButtons = document.querySelectorAll("[data-mode]");
const textModeButton = document.querySelector('[data-mode="text"]');
const videoModeButton = document.querySelector('[data-mode="video"]');
const chatCard = document.querySelector(".chat-card");
const interviewLayout = document.querySelector(".interview-layout");

function setVideoLayout(isVideo) {
  chatCard.hidden = isVideo;
  interviewLayout.classList.toggle("video-only", isVideo);
}

async function startInterview(mode) {
  $("mode-error").textContent = "";
  const isVideo = mode === "video";
  modeButtons.forEach((btn) => {
    btn.disabled = true;
  });
  if (isVideo) {
    videoModeButton.textContent = "Starting video...";
    videoModeButton.setAttribute("aria-busy", "true");
    $("mode-error").textContent = "Starting video interview...";
  } else if (textModeButton) {
    textModeButton.textContent = "Starting text...";
    textModeButton.setAttribute("aria-busy", "true");
    $("mode-error").textContent = "Starting text interview...";
  }
  state.mode = mode;
  try {
    const data = await api(`/api/interviews/${state.sessionId}/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ interview_mode: mode }),
    });
    if (data.status === "avatar_unavailable") {
      $("mode-error").textContent = `${data.message} Choose text mode to continue.`;
      return;
    }
    $("mode-error").textContent = "";
    showScreen("interview");
    $("avatar-panel").hidden = mode !== "video";
    setVideoLayout(isVideo);
    state.avatarSessionId = data.avatar_session_id;
    await setQuestion(data.question, data.embed_url);
  } catch (error) {
    $("mode-error").textContent = error.message;
  } finally {
    modeButtons.forEach((btn) => {
      btn.disabled = false;
    });
    if (isVideo) {
      videoModeButton.textContent = "Use video mode";
      videoModeButton.removeAttribute("aria-busy");
    } else if (textModeButton) {
      textModeButton.textContent = "Use text mode";
      textModeButton.removeAttribute("aria-busy");
    }
  }
}

async function setQuestion(question, embedUrl = null) {
  state.currentQuestion = question;
  $("question-progress").textContent = `Question ${question.question_number}`;
  $("answer-input").value = "";
  $("answer-input").disabled = true;
  $("submit-answer").disabled = true;
  if (state.mode === "video" && embedUrl) {
    $("avatar-area").innerHTML = `<iframe title="AI avatar" src="${embedUrl}" allow="camera; microphone; fullscreen" allowfullscreen></iframe>`;
  }
  $("conversation").insertAdjacentHTML("beforeend", `
    <div class="message ai typing-message" id="priya-typing">
      <div class="message-avatar">
        <img src="${PRIYA_AVATAR}" alt="Priya" referrerpolicy="no-referrer">
      </div>
      <div class="typing-bubble">
        <div class="message-meta"><strong>Priya</strong><span>AI Interviewer</span></div>
        <div class="typing-label">Priya is typing<span class="typing-dots" aria-hidden="true"><i></i><i></i><i></i></span></div>
      </div>
    </div>`);
  $("conversation").scrollTop = $("conversation").scrollHeight;
  await new Promise((resolve) => setTimeout(resolve, 1500));
  $("priya-typing")?.remove();
  $("conversation").insertAdjacentHTML("beforeend", `
    <div class="message ai">
      <div class="message-avatar">
        <img src="${PRIYA_AVATAR}" alt="Priya" referrerpolicy="no-referrer">
      </div>
      <div class="message-bubble">
        <div class="message-meta"><strong>Priya</strong><span>AI Interviewer</span></div>
        <p>${escapeHtml(question.question)}</p>
      </div>
    </div>`);
  $("conversation").scrollTop = $("conversation").scrollHeight;
  $("answer-input").disabled = false;
  $("submit-answer").disabled = false;
  $("answer-input").focus();
}

$("answer-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const answer = $("answer-input").value.trim();
  if (!answer || !state.currentQuestion) return;
  $("submit-answer").disabled = true;
  $("interview-error").textContent = "";
  try {
    await api(`/api/interviews/${state.sessionId}/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question_id: state.currentQuestion.question_id, answer }),
    });
    $("conversation").insertAdjacentHTML("beforeend", `
      <div class="message user">
        <div class="message-bubble">
          <div class="message-meta"><strong>You</strong><span>Candidate</span></div>
          <p>${escapeHtml(answer)}</p>
        </div>
      </div>`);
    const next = await api(`/api/interviews/${state.sessionId}/next-question`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ avatar_session_id: state.avatarSessionId }),
    });
    if (next.status === "completed") {
      await finishInterview();
    } else {
      state.avatarSessionId = next.avatar_session_id || state.avatarSessionId;
      if (next.message && state.mode === "video") {
        $("interview-error").textContent = `${next.message} Continuing in text mode.`;
        state.mode = "text";
        state.avatarSessionId = null;
        $("avatar-panel").hidden = true;
        setVideoLayout(false);
      }
      await setQuestion(next.question, next.embed_url);
    }
  } catch (error) {
    $("interview-error").textContent = error.message;
  } finally {
    $("submit-answer").disabled = false;
  }
});

async function finishInterview() {
  $("interview-error").textContent = "Evaluating your answers...";
  try {
    await api(`/api/interviews/${state.sessionId}/end`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ avatar_session_id: state.avatarSessionId }),
    });
    const report = await api(`/api/interviews/${state.sessionId}/evaluate`, { method: "POST" });
    renderReport(report);
    showScreen("results");
  } catch (error) {
    $("interview-error").textContent = `${error.message} Your answers are saved; retry evaluation.`;
  }
}

$("end-interview").addEventListener("click", () => {
  if (window.confirm("End this interview and generate your report?")) finishInterview();
});

function renderReport(report) {
  const labels = {
    role_knowledge: "Role knowledge",
    answer_relevance: "Answer relevance",
    clarity: "Clarity",
    problem_solving: "Problem-solving",
    resume_alignment: "Resume alignment",
  };
  const scoreCards = Object.entries(report.category_scores)
    .map(([key, value]) => `<article class="score-card"><h3>${labels[key]}</h3><strong>${value.score ?? "N/A"}</strong><p>${escapeHtml(value.explanation)}</p></article>`).join("");
  const list = (items) => `<ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`;
  $("report").innerHTML = `
    <div class="score-card"><h2>${escapeHtml(report.candidate_name)} · ${escapeHtml(report.target_role)}</h2><strong>${report.overall_score}/100</strong><p>${escapeHtml(report.interview_mode)} mode · ${new Date(report.completed_at).toLocaleString()}</p></div>
    <div class="report-grid">${scoreCards}</div>
    <section class="report-section"><h2>Strengths</h2>${list(report.strengths)}</section>
    <section class="report-section"><h2>Areas to improve</h2>${list(report.improvements)}</section>
    <section class="report-section"><h2>Suggested practice topics</h2>${list(report.recommendations)}</section>
    <p class="disclaimer">${escapeHtml(report.disclaimer)}</p>`;
}

$("restart").addEventListener("click", () => {
  state.sessionId = null;
  state.currentQuestion = null;
  $("details-form").reset();
  $("conversation").innerHTML = "";
  showScreen("welcome");
});

$("clear-session").addEventListener("click", async () => {
  if (state.sessionId) {
    try { await api(`/api/interviews/${state.sessionId}`, { method: "DELETE" }); } catch (_) {}
  }
  state.sessionId = null;
  showScreen("welcome");
});

$("video-fallback").addEventListener("click", async () => {
  if (state.avatarSessionId) {
    try {
      await api(`/api/interviews/${state.sessionId}/avatar/close`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ avatar_session_id: state.avatarSessionId }),
      });
    } catch (_) {}
  }
  state.mode = "text";
  state.avatarSessionId = null;
  $("avatar-panel").hidden = true;
  setVideoLayout(false);
});

$("speech-button").addEventListener("click", () => {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    $("permission-note").textContent = "Speech recognition is not supported here. Type your answer instead.";
    return;
  }
  const recognition = new SpeechRecognition();
  recognition.lang = "en-US";
  recognition.interimResults = false;
  recognition.onresult = (event) => {
    $("answer-input").value = event.results[0][0].transcript;
  };
  recognition.onerror = () => {
    $("permission-note").textContent = "Microphone access failed. Enable permission or type your answer.";
  };
  recognition.start();
});

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = String(value);
  return div.innerHTML;
}
