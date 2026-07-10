const countEl = document.getElementById("count");
const alertStatusEl = document.getElementById("alert-status");
const lastUpdatedEl = document.getElementById("last-updated");

async function pollStatus() {
  try {
    const res = await fetch("/occupancy_status");
    const data = await res.json();

    countEl.textContent = data.person_count;
    lastUpdatedEl.textContent = data.last_updated || "--";

    if (data.person_count > data.threshold) {
      alertStatusEl.textContent = "ALERT: Threshold Exceeded";
      alertStatusEl.className = "status-badge status-alert";
    } else {
      alertStatusEl.textContent = "Normal";
      alertStatusEl.className = "status-badge status-ok";
    }
  } catch (err) {
    console.error("Failed to fetch occupancy status:", err);
  }
}

// Poll every second for a "real-time" feel without overloading the server.
setInterval(pollStatus, 1000);
pollStatus();
