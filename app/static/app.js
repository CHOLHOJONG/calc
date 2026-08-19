// Application State
let currentInput = "0";
let firstOperand = null;
let activeOperator = null;
let waitingForSecondOperand = false;
let userRole = "CHILD";
let userId = "child_default";
let pendingDeleteTarget = null; // 'all' or history_id string

// Audio Sound Effects (Web Audio API)
const AudioContext = window.AudioContext || window.webkitAudioContext;
let audioCtx = null;

function playSound(type) {
  try {
    if (!audioCtx) audioCtx = new AudioContext();
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.connect(gain);
    gain.connect(audioCtx.destination);

    if (type === "click") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(440, audioCtx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(880, audioCtx.currentTime + 0.08);
      gain.gain.setValueAtTime(0.15, audioCtx.currentTime);
      gain.gain.linearRampToValueAtTime(0.01, audioCtx.currentTime + 0.08);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.08);
    } else if (type === "success") {
      osc.type = "triangle";
      osc.frequency.setValueAtTime(523.25, audioCtx.currentTime); // C5
      osc.frequency.setValueAtTime(659.25, audioCtx.currentTime + 0.08); // E5
      osc.frequency.setValueAtTime(783.99, audioCtx.currentTime + 0.16); // G5
      gain.gain.setValueAtTime(0.2, audioCtx.currentTime);
      gain.gain.linearRampToValueAtTime(0.01, audioCtx.currentTime + 0.3);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.3);
    } else if (type === "error") {
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(200, audioCtx.currentTime);
      osc.frequency.linearRampToValueAtTime(100, audioCtx.currentTime + 0.2);
      gain.gain.setValueAtTime(0.2, audioCtx.currentTime);
      gain.gain.linearRampToValueAtTime(0.01, audioCtx.currentTime + 0.2);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.2);
    }
  } catch (e) {
    // Audio not supported or blocked, graceful fallback
  }
}

// UI Updating Functions
function updateDisplay() {
  const displayMain = document.getElementById("displayMain");
  const displayHistory = document.getElementById("displayHistory");
  
  displayMain.textContent = currentInput;
  if (firstOperand !== null && activeOperator !== null) {
    const opDisplay = activeOperator === "*" ? "×" : activeOperator === "/" ? "÷" : activeOperator;
    displayHistory.textContent = `${firstOperand} ${opDisplay}`;
  } else {
    displayHistory.textContent = "";
  }
}

function handleInput(char) {
  playSound("click");
  if (waitingForSecondOperand) {
    currentInput = char === "." ? "0." : char;
    waitingForSecondOperand = false;
  } else {
    if (char === ".") {
      if (!currentInput.includes(".")) {
        currentInput += ".";
      }
    } else {
      currentInput = currentInput === "0" ? char : currentInput + char;
    }
  }
  updateDisplay();
}

function handleOperator(op) {
  playSound("click");
  const inputValue = parseFloat(currentInput);

  if (firstOperand === null) {
    firstOperand = inputValue;
  } else if (activeOperator && !waitingForSecondOperand) {
    // Perform intermediate calculation
    handleCalculate();
    return;
  }

  activeOperator = op;
  waitingForSecondOperand = true;
  updateDisplay();
}

function handleClear() {
  playSound("click");
  currentInput = "0";
  firstOperand = null;
  activeOperator = null;
  waitingForSecondOperand = false;
  updateDisplay();
}

function handleBackspace() {
  playSound("click");
  if (currentInput.length > 1) {
    currentInput = currentInput.slice(0, -1);
  } else {
    currentInput = "0";
  }
  updateDisplay();
}

async function handleCalculate() {
  if (firstOperand === null || activeOperator === null) {
    playSound("click");
    return;
  }

  const secondOperand = parseFloat(currentInput);
  const op = activeOperator;
  const op1 = firstOperand;

  // Zero division check
  if (op === "/" && secondOperand === 0) {
    playSound("error");
    showToast(t("errorDivideZero"));
    currentInput = "Error";
    updateDisplay();
    firstOperand = null;
    activeOperator = null;
    waitingForSecondOperand = true;
    return;
  }

  try {
    const response = await fetch("/api/v1/calculate", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        operand1: op1,
        operator: op,
        operand2: secondOperand,
        creator_id: userId,
      }),
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || "Calculation error");
    }

    const data = await response.json();
    playSound("success");
    currentInput = String(data.result);
    firstOperand = null;
    activeOperator = null;
    waitingForSecondOperand = true;
    updateDisplay();

    // Refresh history
    await loadHistory();
  } catch (error) {
    playSound("error");
    showToast(error.message);
  }
}

// History Operations
async function loadHistory() {
  const historyList = document.getElementById("historyList");
  const historyEmpty = document.getElementById("historyEmpty");

  try {
    const url = userRole === "IT_ADMIN" ? "/api/v1/history" : `/api/v1/history?creator_id=${userId}`;
    const response = await fetch(url, {
      headers: {
        "X-User-Id": userId,
        "X-User-Role": userRole,
      },
    });

    if (!response.ok) {
      throw new Error("Failed to fetch history");
    }

    const data = await response.json();
    historyList.innerHTML = "";

    if (!data.items || data.items.length === 0) {
      historyEmpty.style.display = "flex";
      return;
    }

    historyEmpty.style.display = "none";
    data.items.forEach((item) => {
      const el = document.createElement("div");
      el.className = "history-item";
      el.innerHTML = `
        <div>
          <div class="history-expr">${item.expression}</div>
          <div class="history-meta">${t("creatorBadge")}${item.creator_id} | ${new Date(item.created_at).toLocaleTimeString()}</div>
        </div>
        <button class="btn-delete-item" onclick="openParentGateModal('${item.history_id}')">${t("deleteItemBtn")}</button>
      `;
      historyList.appendChild(el);
    });
  } catch (err) {
    console.error("History fetch error:", err);
  }
}

// Parental Gate Logic
function openParentGateModal(target) {
  pendingDeleteTarget = target;
  document.getElementById("parentPinInput").value = "";
  document.getElementById("mathChallengeInput").value = "";
  document.getElementById("parentGateModal").classList.add("active");
}

function closeParentGateModal() {
  document.getElementById("parentGateModal").classList.remove("active");
  pendingDeleteTarget = null;
}

async function submitParentGate() {
  const pin = document.getElementById("parentPinInput").value.trim();
  const challengeVal = document.getElementById("mathChallengeInput").value.trim();
  const answer = challengeVal ? parseInt(challengeVal, 10) : null;

  try {
    // 1. Verify parent credentials
    const verifyRes = await fetch("/api/v1/parent/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ parent_pin: pin, answer: answer }),
    });
    const verifyData = await verifyRes.json();

    if (!verifyData.verified) {
      playSound("error");
      showToast(t("errorPinInvalid"));
      return;
    }

    // 2. Perform deletion
    let deleteUrl = "";
    if (pendingDeleteTarget === "all") {
      deleteUrl = `/api/v1/history?creator_id=${userId}&parent_pin=${pin || "1234"}`;
    } else {
      deleteUrl = `/api/v1/history/${pendingDeleteTarget}?parent_pin=${pin || "1234"}`;
    }

    const delRes = await fetch(deleteUrl, {
      method: "DELETE",
      headers: {
        "X-User-Role": "PARENT",
        "X-Parent-Pin": pin || "1234",
      },
    });

    if (!delRes.ok) {
      const err = await delRes.json();
      throw new Error(err.detail || "Delete operation failed.");
    }

    playSound("success");
    showToast(t("successDeleted"));
    closeParentGateModal();
    await loadHistory();
  } catch (error) {
    playSound("error");
    showToast(error.message);
  }
}

// Toast Helper
function showToast(message) {
  const container = document.getElementById("toastContainer");
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.textContent = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.remove();
  }, 3500);
}

// Event Listeners Initialization
document.addEventListener("DOMContentLoaded", () => {
  // Language Selector
  const langSelector = document.getElementById("langSelector");
  langSelector.addEventListener("change", (e) => {
    setLanguage(e.target.value);
    loadHistory();
  });

  // Role Selector
  const roleSelector = document.getElementById("roleSelector");
  roleSelector.addEventListener("change", (e) => {
    userRole = e.target.value;
    if (userRole === "CHILD") {
      userId = "child_default";
    } else if (userRole === "PARENT") {
      userId = "parent_01";
    } else if (userRole === "IT_ADMIN") {
      userId = "it_admin_01";
    }
    loadHistory();
  });

  // Initial Load
  setLanguage("en");
  loadHistory();
});
