const $ = (sel) => document.querySelector(sel);

let gameId = null;
let state = null;
let lastOracle = null;

const diceRow = $("#dice-row");
const newBtn = $("#new-game");
const oracleBtn = $("#oracle");
const clearOracleBtn = $("#clear-oracle");
const youFirstCheckbox = $("#you-first");

function buildDiceButtons() {
  diceRow.innerHTML = "";
  for (let n = 0; n <= 10; n++) {
    const btn = document.createElement("button");
    btn.className = "die-btn";
    btn.dataset.n = n;
    btn.innerHTML = `${n}<span class="annot"></span>`;
    btn.addEventListener("click", () => rollDice(n));
    diceRow.appendChild(btn);
  }
}

async function apiPost(path, body) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  if (!r.ok) throw new Error(`POST ${path} -> ${r.status}`);
  return r.json();
}

async function newGame() {
  clearOracle();
  const data = await apiPost("/api/new", { you_first: youFirstCheckbox.checked });
  gameId = data.id;
  $("#log-list").innerHTML = "";
  state = data;
  render();
}

async function rollDice(n) {
  if (!state || state.finished || state.turn !== "you") return;
  clearOracle();
  const data = await apiPost(`/api/roll/${gameId}`, { num_dice: n });
  state = data;
  appendEvents(data.events || []);
  render();
}

async function askOracle() {
  if (!state || state.finished || state.turn !== "you") return;
  const data = await apiPost(`/api/oracle/${gameId}`, {});
  lastOracle = data;
  render();
}

function clearOracle() {
  lastOracle = null;
  document.querySelectorAll(".die-btn").forEach((b) => {
    b.classList.remove("best");
    b.querySelector(".annot").classList.remove("shown");
    b.querySelector(".annot").textContent = "";
  });
}

function fmtPct(p) {
  return `${(p * 100).toFixed(1)}%`;
}

function render() {
  if (!state) return;
  $("#score-you").textContent = state.you;
  $("#score-ai").textContent = state.ai;
  $("#bar-you").style.width = Math.min(100, state.you) + "%";
  $("#bar-ai").style.width = Math.min(100, state.ai) + "%";

  $("#turn-badge-you").classList.toggle("active", !state.finished && state.turn === "you");
  $("#turn-badge-ai").classList.toggle("active", !state.finished && state.turn === "ai");
  $("#card-you").classList.toggle("active", !state.finished && state.turn === "you");
  $("#card-ai").classList.toggle("active", !state.finished && state.turn === "ai");

  if (state.finished) {
    $("#turn-badge-you").classList.remove("active");
    $("#turn-badge-ai").classList.remove("active");
    $("#prob-value").textContent =
      state.winner === "you" ? "You won!" : "AI won";
  } else if (state.win_probability_you != null) {
    $("#prob-value").textContent = fmtPct(state.win_probability_you);
    const left = 100 * state.win_probability_you;
    $("#probbar-fill").style.left = `calc(${left}% - 1px)`;
  }

  const myTurn = !state.finished && state.turn === "you";
  document.querySelectorAll(".die-btn").forEach((b) => {
    b.disabled = !myTurn;
  });

  if (lastOracle) {
    const probs = lastOracle.probabilities;
    const best = lastOracle.best_action;
    document.querySelectorAll(".die-btn").forEach((b) => {
      const n = parseInt(b.dataset.n, 10);
      const a = b.querySelector(".annot");
      a.textContent = fmtPct(probs[n]);
      a.classList.add("shown");
      b.classList.toggle("best", n === best);
    });
  }
}

function appendEvents(events) {
  const list = $("#log-list");
  for (const e of events) {
    const li = document.createElement("li");
    const who = e.actor === "you" ? "You" : "AI";
    const actorClass = e.actor === "you" ? "actor-you" : "actor-ai";
    let descr;
    if (e.num_dice === 0) {
      descr = `rolled 0 dice (Boar Brawl): +${e.gained}`;
    } else {
      descr = `rolled ${e.num_dice} (${e.rolls.join(", ")}): +${e.gained}`;
    }
    let tags = "";
    if (e.boar_brawl) tags += `<span class="tag boar">boar brawl</span>`;
    if (e.sow_sad) tags += `<span class="tag sow">sow sad</span>`;
    if (e.sus_fuss) tags += `<span class="tag sus">sus fuss</span>`;
    li.innerHTML =
      `<span class="${actorClass}">${who}</span> ${descr} ` +
      `&rarr; ${e.score_after}${tags}`;
    list.appendChild(li);
  }
  list.parentElement.scrollTop = list.parentElement.scrollHeight;
}

newBtn.addEventListener("click", newGame);
oracleBtn.addEventListener("click", askOracle);
clearOracleBtn.addEventListener("click", () => { clearOracle(); render(); });

buildDiceButtons();
newGame();
