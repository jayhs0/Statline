const form = document.getElementById("search-form");
const input = document.getElementById("search-input");
const statusEl = document.getElementById("status");
const resultsEl = document.getElementById("results");
const statsEl = document.getElementById("player-stats");

// Escape text before putting it into HTML
function esc(value) {
  const div = document.createElement("div");
  div.textContent = value ?? "";
  return div.innerHTML;
}

// Show "-" for missing numbers
function show(value) {
  return value === null || value === undefined ? "-" : value;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = input.value.trim();
  if (!name) return;

  statusEl.textContent = "Searching... new players can take a few seconds to load.";
  resultsEl.innerHTML = "";
  statsEl.hidden = true;

  try {
    const response = await fetch(`/players/search?name=${encodeURIComponent(name)}`);
    if (!response.ok) {
      const err = await response.json();
      statusEl.textContent = err.detail || "Something went wrong.";
      return;
    }

    const players = await response.json();
    if (players.length === 0) {
      statusEl.textContent = "No players found.";
      return;
    }

    statusEl.textContent = players.length === 1 ? "" : "Pick a player:";
    for (const player of players) {
      const btn = document.createElement("button");
      btn.className = "player-btn";
      btn.textContent = player.full_name;
      btn.addEventListener("click", () => loadStats(player));
      resultsEl.appendChild(btn);
    }

    // If there is only one match, open it right away
    if (players.length === 1) {
      loadStats(players[0]);
    }
  } catch (error) {
    statusEl.textContent = "Could not reach the server.";
  }
});

async function loadStats(player) {
  statusEl.textContent = `Loading ${player.full_name}...`;

  try {
    const [careerRes, seasonsRes] = await Promise.all([
      fetch(`/players/${player.id}/stats/career`),
      fetch(`/players/${player.id}/stats/seasons`),
    ]);

    if (!careerRes.ok || !seasonsRes.ok) {
      statusEl.textContent = "Could not load stats for that player.";
      return;
    }

    const career = await careerRes.json();
    const seasons = await seasonsRes.json();
    renderStats(player, career, seasons);
    statusEl.textContent = "";
  } catch (error) {
    statusEl.textContent = "Could not reach the server.";
  }
}

function renderStats(player, career, seasons) {
  const rows = seasons
    .map(
      (s) => `
      <tr>
        <td>${esc(s.season)}</td>
        <td>${esc(s.team)}</td>
        <td>${show(s.games_played)}</td>
        <td>${show(s.ppg)}</td>
        <td>${show(s.rpg)}</td>
        <td>${show(s.apg)}</td>
      </tr>`
    )
    .join("");

  statsEl.innerHTML = `
    <div class="card">
      <h2>${esc(player.full_name)}: Career</h2>
      <div class="stat-grid">
        <div class="stat"><span class="value">${show(career.seasons)}</span><span class="label">Seasons</span></div>
        <div class="stat"><span class="value">${show(career.games_played)}</span><span class="label">Games</span></div>
        <div class="stat"><span class="value">${show(career.points)}</span><span class="label">Points</span></div>
        <div class="stat"><span class="value">${show(career.rebounds)}</span><span class="label">Rebounds</span></div>
        <div class="stat"><span class="value">${show(career.assists)}</span><span class="label">Assists</span></div>
        <div class="stat"><span class="value">${show(career.ppg)}</span><span class="label">PPG</span></div>
        <div class="stat"><span class="value">${show(career.rpg)}</span><span class="label">RPG</span></div>
        <div class="stat"><span class="value">${show(career.apg)}</span><span class="label">APG</span></div>
      </div>
    </div>

    <div class="card">
      <h2>Season by season</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Season</th><th>Team</th><th>GP</th><th>PPG</th><th>RPG</th><th>APG</th></tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    </div>`;

  statsEl.hidden = false;
}