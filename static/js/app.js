(() => {
  const toastEl = document.getElementById("toast");
  const healthDot = document.getElementById("health-dot");
  const healthStatus = document.getElementById("health-status");
  const voteButtons = document.querySelectorAll(".vote-btn");
  const refreshBtn = document.getElementById("refresh-btn");

  function showToast(message, isError = false) {
    toastEl.textContent = message;
    toastEl.classList.toggle("error", isError);
    setTimeout(() => {
      if (toastEl.textContent === message) {
        toastEl.textContent = "";
      }
    }, 3000);
  }

  function renderResults(data) {
    document.getElementById("cats-count").textContent = data.cats;
    document.getElementById("dogs-count").textContent = data.dogs;
    document.getElementById("total-votes").textContent = data.total;
    document.getElementById("cats-pct").textContent = `${data.cats_percentage}%`;
    document.getElementById("dogs-pct").textContent = `${data.dogs_percentage}%`;
    document.getElementById("cats-pct-label").textContent = `${data.cats_percentage}%`;
    document.getElementById("dogs-pct-label").textContent = `${data.dogs_percentage}%`;

    const catsWidth = data.total > 0 ? data.cats_percentage : 50;
    const dogsWidth = data.total > 0 ? data.dogs_percentage : 50;
    document.getElementById("cats-bar").style.width = `${catsWidth}%`;
    document.getElementById("dogs-bar").style.width = `${dogsWidth}%`;

    document.getElementById("pod-hostname").textContent = data.hostname;
    document.getElementById("app-version").textContent = data.version;
    document.getElementById("image-version").textContent = `(img: ${data.image_version})`;
    document.getElementById("app-env").textContent = data.environment;
    document.getElementById("app-theme").textContent = data.theme;
    document.documentElement.setAttribute("data-theme", data.theme);
  }

  async function refreshResults() {
    try {
      const response = await fetch("/results", { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      renderResults(data);
    } catch (err) {
      showToast(`Unable to refresh results: ${err.message}`, true);
    }
  }

  async function checkHealth() {
    try {
      const response = await fetch("/health", { cache: "no-store" });
      const data = await response.json();
      const healthy = response.ok && data.status === "healthy";
      healthStatus.textContent = healthy ? "healthy" : "unhealthy";
      healthDot.classList.toggle("healthy", healthy);
      healthDot.classList.toggle("unhealthy", !healthy);
    } catch (_err) {
      healthStatus.textContent = "unreachable";
      healthDot.classList.remove("healthy");
      healthDot.classList.add("unhealthy");
    }
  }

  async function submitVote(choice) {
    voteButtons.forEach((btn) => {
      btn.disabled = true;
    });
    try {
      const response = await fetch("/vote", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ choice }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || `HTTP ${response.status}`);
      }
      renderResults(data);
      showToast(`Recorded vote for ${choice.toUpperCase()} on pod ${data.hostname}`);
    } catch (err) {
      showToast(`Vote failed: ${err.message}`, true);
    } finally {
      voteButtons.forEach((btn) => {
        btn.disabled = false;
      });
    }
  }

  voteButtons.forEach((btn) => {
    btn.addEventListener("click", () => submitVote(btn.dataset.choice));
  });

  if (refreshBtn) {
    refreshBtn.addEventListener("click", () => {
      refreshResults();
      checkHealth();
    });
  }

  checkHealth();
  setInterval(() => {
    refreshResults();
    checkHealth();
  }, 5000);
})();
