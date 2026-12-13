"use strict";

function countText(text) {
  const monograms = new Map();
  const digrams = new Map();

  for (const line of text.split(/\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]/)) {
    const filtered = line.toLowerCase().replace(/[^a-z,./;]/g, "");
    for (let i = 0; i < filtered.length; i += 1) {
      const character = filtered[i];
      monograms.set(character, (monograms.get(character) || 0) + 1);
      if (i > 0) {
        const pair = filtered[i - 1] + character;
        const reverse = character + filtered[i - 1];
        const key = digrams.has(reverse) ? reverse : pair;
        digrams.set(key, (digrams.get(key) || 0) + 1);
      }
    }
  }
  return { monograms, digrams };
}

const KEYS = "abcdefghijklmnopqrstuvwxyz,./;";
const LAYOUT_COLS = 10;
const FINGER_OF_COL = [0, 1, 2, 3, 3, 6, 6, 7, 8, 9];
const COLUMN_EFFORT = [1.0, 0.6, 0.3, 0.1, 0.5, 0.5, 0.1, 0.3, 0.6, 1.0];
const ROW_EFFORT = [1.0, 0.0, 1.5];
const SAME_FINGER_PENALTY = 2.0;
const ALTERNATION_COST = 0.1;
// Weight of per-key effort versus digram travel; keeps frequent keys on the home row.
const MONO_WEIGHT = 3.0;

const SLOT_DIST = (() => {
  const n = KEYS.length;
  const dist = Array.from({ length: n }, () => new Float64Array(n));
  for (let a = 0; a < n; a += 1) {
    for (let b = 0; b < n; b += 1) {
      if (a === b) continue;
      const rowA = Math.floor(a / LAYOUT_COLS), colA = a % LAYOUT_COLS;
      const rowB = Math.floor(b / LAYOUT_COLS), colB = b % LAYOUT_COLS;
      if ((colA < 5) !== (colB < 5)) {
        dist[a][b] = ALTERNATION_COST;
      } else {
        dist[a][b] = Math.hypot(rowA - rowB, colA - colB) + (FINGER_OF_COL[colA] === FINGER_OF_COL[colB] ? SAME_FINGER_PENALTY : 0);
      }
    }
  }
  return dist;
})();
const SLOT_EFFORT = KEYS.split("").map((_, slot) => ROW_EFFORT[Math.floor(slot / LAYOUT_COLS)] + COLUMN_EFFORT[slot % LAYOUT_COLS]);

function mulberry32(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function layoutCost(assign, mono, weights) {
  let pairCost = 0, effort = 0;
  for (let i = 0; i < assign.length; i += 1) {
    effort += mono[i] * SLOT_EFFORT[assign[i]] * MONO_WEIGHT;
    for (let j = 0; j < assign.length; j += 1) pairCost += weights[i][j] * SLOT_DIST[assign[i]][assign[j]];
  }
  return pairCost / 2 + effort;
}

function sinkhorn(matrix, iterations = 20) {
  const n = matrix.length;
  for (let it = 0; it < iterations; it += 1) {
    for (let i = 0; i < n; i += 1) {
      let sum = 0;
      for (let j = 0; j < n; j += 1) sum += matrix[i][j];
      for (let j = 0; j < n; j += 1) matrix[i][j] /= sum;
    }
    for (let j = 0; j < n; j += 1) {
      let sum = 0;
      for (let i = 0; i < n; i += 1) sum += matrix[i][j];
      for (let i = 0; i < n; i += 1) matrix[i][j] /= sum;
    }
  }
}

// Relax key->slot assignment to a doubly stochastic matrix and descend with
// exponentiated gradient steps, then round and polish with pairwise swaps.
function optimizeLayout(monograms, digrams, { steps = 120, restarts = 3, seed = 1 } = {}) {
  const n = KEYS.length;
  const index = new Map(KEYS.split("").map((key, i) => [key, i]));
  const mono = new Float64Array(n);
  const weights = Array.from({ length: n }, () => new Float64Array(n));
  let monoTotal = 0, weightTotal = 0;
  for (const [key, count] of monograms) { mono[index.get(key)] += count; monoTotal += count; }
  for (const [pair, count] of digrams) {
    const i = index.get(pair[0]), j = index.get(pair[1]);
    if (i === j) continue;
    weights[i][j] += count;
    weights[j][i] += count;
    weightTotal += 2 * count;
  }
  for (let i = 0; i < n; i += 1) {
    if (monoTotal) mono[i] /= monoTotal;
    if (weightTotal) for (let j = 0; j < n; j += 1) weights[i][j] /= weightTotal;
  }

  const random = mulberry32(seed);
  const gradient = (p) => {
    const grad = Array.from({ length: n }, () => new Float64Array(n));
    for (let i = 0; i < n; i += 1) {
      // (W P D)[i][s] = sum over keys k and slots t of W[i][k] P[k][t] D[t][s]
      const wp = new Float64Array(n);
      for (let k = 0; k < n; k += 1) {
        const w = weights[i][k];
        if (w === 0) continue;
        for (let t = 0; t < n; t += 1) wp[t] += w * p[k][t];
      }
      for (let s = 0; s < n; s += 1) {
        let sum = 0;
        for (let t = 0; t < n; t += 1) sum += wp[t] * SLOT_DIST[t][s];
        grad[i][s] = sum + MONO_WEIGHT * mono[i] * SLOT_EFFORT[s];
      }
    }
    return grad;
  };

  let bestAssign = null, bestCost = Infinity;
  const uniform = Array.from({ length: n }, () => new Float64Array(n).fill(1 / n));
  let scale = 0;
  for (const row of gradient(uniform)) for (const v of row) scale = Math.max(scale, Math.abs(v));
  scale = Math.max(scale, 1e-12);

  for (let r = 0; r < restarts; r += 1) {
    const p = Array.from({ length: n }, () => Float64Array.from({ length: n }, () => (1 / n) * Math.exp(0.1 * (random() - 0.5) * 3.46)));
    sinkhorn(p);
    for (let step = 0; step < steps; step += 1) {
      const grad = gradient(p);
      let mean = 0;
      for (const row of grad) for (const v of row) mean += v;
      mean /= n * n;
      const eta = (0.5 * (1 + 20 * step / steps)) / scale;
      for (let i = 0; i < n; i += 1) for (let s = 0; s < n; s += 1) p[i][s] *= Math.exp(-eta * (grad[i][s] - mean));
      sinkhorn(p);
    }
    const assign = roundAssignment(p);
    polishAssignment(assign, mono, weights);
    const cost = layoutCost(assign, mono, weights);
    if (cost < bestCost) { bestCost = cost; bestAssign = assign; }
  }
  return bestAssign;
}

function roundAssignment(p) {
  const n = p.length;
  const entries = [];
  for (let i = 0; i < n; i += 1) for (let s = 0; s < n; s += 1) entries.push([p[i][s], i, s]);
  entries.sort((a, b) => b[0] - a[0] || a[1] - b[1] || a[2] - b[2]);
  const assign = new Array(n).fill(-1);
  const taken = new Array(n).fill(false);
  for (const [, key, slot] of entries) {
    if (assign[key] < 0 && !taken[slot]) { assign[key] = slot; taken[slot] = true; }
  }
  return assign;
}

function polishAssignment(assign, mono, weights) {
  let best = layoutCost(assign, mono, weights);
  let improved = true;
  while (improved) {
    improved = false;
    for (let i = 0; i < assign.length; i += 1) {
      for (let j = i + 1; j < assign.length; j += 1) {
        [assign[i], assign[j]] = [assign[j], assign[i]];
        const cost = layoutCost(assign, mono, weights);
        if (cost < best - 1e-12) { best = cost; improved = true; } else { [assign[i], assign[j]] = [assign[j], assign[i]]; }
      }
    }
  }
}

const TOP_PAIRS = 8;
const TOP_EDGES = 60;
const SAMPLE_TEXT = "It is a truth universally acknowledged, that a single man in possession of a good fortune, must be in want of a wife.";

const input = document.getElementById("typing-input");
const youCard = document.getElementById("card-you");
const modelCard = document.getElementById("card-model");
const matchScore = document.getElementById("match-score");
const matchBar = document.getElementById("match-bar");
const matchNote = document.getElementById("match-note");
let model = null;
const layoutEmpty = document.getElementById("layout-empty");
const layoutGrid = document.getElementById("layout-grid");
const gutenbergEmpty = document.getElementById("gutenberg-empty");
const gutenbergGrid = document.getElementById("gutenberg-grid");
const gutenbergStatus = document.getElementById("gutenberg-status");
const gutenbergSummary = document.getElementById("gutenberg-summary");
const gutenbergCaption = document.getElementById("gutenberg-caption");

function renderLayoutGrid(grid, slots, usedKeys) {
  grid.replaceChildren();
  slots.forEach((key, slot) => {
    if (slot % LAYOUT_COLS === 5) grid.append(document.createElement("span"));
    const cell = document.createElement("span");
    cell.className = usedKeys.has(key) ? "layout-key used" : "layout-key";
    cell.textContent = key;
    cell.style.setProperty("--delay", `${slot * 12}ms`);
    grid.append(cell);
  });
  grid.setAttribute("aria-label", `Optimized layout: ${[0, 1, 2].map((row) => slots.slice(row * LAYOUT_COLS, (row + 1) * LAYOUT_COLS).join(" ")).join(", ")}`);
}

function renderLayout(monograms, digrams) {
  const hasPairs = digrams.size > 0;
  layoutGrid.toggleAttribute("hidden", !hasPairs);
  layoutEmpty.hidden = hasPairs;
  layoutGrid.replaceChildren();
  if (!hasPairs) return;

  const assign = optimizeLayout(monograms, digrams);
  const slots = new Array(KEYS.length);
  assign.forEach((slot, key) => { slots[slot] = KEYS[key]; });
  renderLayoutGrid(layoutGrid, slots, monograms);
}

function validateModel(model) {
  if (model.schemaVersion !== 1 || model.type !== "keyboard-layout" || model.keys !== KEYS) {
    throw new Error("The saved model has an unsupported format.");
  }
  if (!Array.isArray(model.layout) || model.layout.length !== 3 || model.layout.some((row) => !Array.isArray(row) || row.length !== 10)) {
    throw new Error("The saved model does not contain a 3 by 10 keyboard.");
  }
  const slots = model.layout.flat();
  if (new Set(slots).size !== KEYS.length || [...KEYS].some((key) => !slots.includes(key))) {
    throw new Error("The saved model does not contain each key exactly once.");
  }
  return slots;
}

async function loadGutenbergModel() {
  try {
    const response = await fetch("data/model.json", { cache: "no-store" });
    if (!response.ok) throw new Error(`Could not load data/model.json (${response.status}).`);
    const saved = await response.json();
    const slots = validateModel(saved);
    const bookCount = saved.corpus?.books?.length;
    const characters = saved.metrics?.characters;
    const improvement = saved.metrics?.improvement;
    if (!Number.isInteger(bookCount) || !Number.isFinite(characters) || !Number.isFinite(improvement)) {
      throw new Error("The saved model is missing corpus metrics.");
    }
    const toMap = (object) => new Map(Object.entries(object || {}));
    const monograms = toMap(saved.frequencies?.monogram);
    const digrams = toMap(saved.frequencies?.digram);
    if (!monograms.size || !digrams.size) throw new Error("The saved model is missing frequency data.");
    model = { monograms, digrams };
    renderCard(modelCard, model, "Trained model's");
    renderLayoutGrid(gutenbergGrid, slots, new Set(monograms.keys()));
    updateMatch(countText(input.value));
    gutenbergEmpty.hidden = true;
    gutenbergGrid.hidden = false;
    gutenbergStatus.lastChild.textContent = " TRAINED";
    gutenbergSummary.textContent = `Optimized from ${bookCount.toLocaleString()} public-domain Project Gutenberg books and ${characters.toLocaleString()} analyzed characters.`;
    gutenbergCaption.textContent = `${Math.round(improvement * 100)}% LOWER MODELED COST THAN QWERTY`;
  } catch (error) {
    gutenbergStatus.classList.add("error");
    gutenbergStatus.lastChild.textContent = " UNAVAILABLE";
    gutenbergSummary.textContent = error.message;
    gutenbergEmpty.querySelector("p").textContent = "The saved model could not be loaded. Run the app through Main.py after training.";
    console.error(error);
  }
}

function svgElement(name, attributes) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attributes)) {
    element.setAttribute(key, String(value));
  }
  return element;
}

function sortedPairs(digrams) {
  return [...digrams].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
}

const sum = (values) => [...values].reduce((total, value) => total + value, 0);

// Cosine similarity between two pair-frequency distributions, in the range 0..1.
function similarity(a, b) {
  let dot = 0;
  for (const [pair, count] of a) dot += count * (b.get(pair) || 0);
  const magnitude = (map) => Math.sqrt(sum([...map.values()].map((count) => count * count)));
  const denominator = magnitude(a) * magnitude(b);
  return denominator ? dot / denominator : 0;
}

function renderCard(card, { monograms, digrams }, name) {
  const part = (role) => card.querySelector(`[data-role="${role}"]`);
  const stat = (key) => card.querySelector(`[data-stat="${key}"]`);
  const pairs = sortedPairs(digrams);
  const totalPairs = sum(digrams.values());

  stat("characters").textContent = sum(monograms.values()).toLocaleString();
  stat("pairs").textContent = digrams.size.toLocaleString();
  stat("top").textContent = pairs.length ? pairs[0][0] : "—";

  const list = part("pairs");
  list.replaceChildren();
  part("pairs-empty").hidden = pairs.length > 0;
  for (const [index, [pair, count]] of pairs.slice(0, TOP_PAIRS).entries()) {
    const share = (count / totalPairs) * 100;
    const row = document.createElement("li");
    row.style.setProperty("--delay", `${index * 35}ms`);
    const label = document.createElement("span");
    label.className = "pair-label";
    label.textContent = pair;
    const track = document.createElement("span");
    track.className = "bar-track";
    const bar = document.createElement("span");
    bar.className = "bar-fill";
    bar.style.width = `${(count / pairs[0][1]) * 100}%`;
    track.append(bar);
    const value = document.createElement("span");
    value.className = "pair-value";
    value.textContent = `${share.toFixed(share < 10 ? 1 : 0)}%`;
    row.title = `${pair}: ${count.toLocaleString()} occurrences`;
    row.setAttribute("aria-label", `${pair}: ${count} occurrences, ${share.toFixed(1)} percent of pairs`);
    row.append(label, track, value);
    list.append(row);
  }

  const graph = part("graph");
  const nodes = [...monograms.keys()].sort();
  const edges = pairs.filter(([pair]) => pair[0] !== pair[1]).slice(0, TOP_EDGES);
  graph.replaceChildren();
  graph.toggleAttribute("hidden", nodes.length === 0);
  part("graph-empty").hidden = nodes.length > 0;
  if (!nodes.length) return;

  graph.setAttribute("aria-label", `${name} character relationship graph: ${nodes.length} characters, ${edges.length} strongest connections shown.`);
  const positions = new Map(nodes.map((node, index) => {
    const angle = (2 * Math.PI * index) / nodes.length - Math.PI / 2;
    return [node, [220 + 145 * Math.cos(angle), 180 + 145 * Math.sin(angle)]];
  }));
  const maxWeight = edges.length ? edges[0][1] : 1;
  for (const [index, [pair, weight]] of [...edges].reverse().entries()) {
    const [x1, y1] = positions.get(pair[0]);
    const [x2, y2] = positions.get(pair[1]);
    const strength = weight / maxWeight;
    graph.append(svgElement("line", {
      x1, y1, x2, y2,
      "stroke-width": 0.8 + 4 * strength,
      "stroke-opacity": 0.2 + 0.7 * strength,
      pathLength: 1,
      class: "graph-edge",
      style: `--delay: ${Math.min(index * 8, 280)}ms`,
    }));
  }
  for (const [index, node] of nodes.entries()) {
    const [cx, cy] = positions.get(node);
    const group = svgElement("g", { style: `--delay: ${120 + index * 10}ms` });
    group.append(svgElement("circle", { cx, cy, r: 12, class: "graph-node" }));
    const text = svgElement("text", { x: cx, y: cy, "text-anchor": "middle", "dominant-baseline": "central", class: "graph-label" });
    text.textContent = node;
    group.append(text);
    graph.append(group);
  }
}

function updateMatch(you) {
  let percent = null;
  let note = "Type something to compare.";
  if (!model) note = "Model data unavailable.";
  else if (you.digrams.size) {
    percent = Math.round(similarity(you.digrams, model.digrams) * 100);
    note = percent >= 85 ? "Very close to the model's habits." : percent >= 60 ? "Some shared habits." : "Quite different from the model.";
  }
  matchScore.textContent = percent === null ? "—" : `${percent}%`;
  matchBar.style.width = `${percent || 0}%`;
  matchNote.textContent = note;
  if (percent !== null) {
    matchScore.classList.remove("score-pop");
    requestAnimationFrame(() => matchScore.classList.add("score-pop"));
  }
}

function renderGraph(monograms, pairs) {
  const nodes = [...monograms.keys()].sort();
  graph.replaceChildren();
  graph.toggleAttribute("hidden", nodes.length === 0);
  graphEmpty.hidden = nodes.length > 0;
  if (!nodes.length) return;

  graph.setAttribute("aria-label", `Character relationship graph with ${nodes.length} characters and ${pairs.filter(([pair]) => pair[0] !== pair[1]).length} connections.`);
  const positions = new Map(nodes.map((node, index) => {
    const angle = 2 * Math.PI * index / nodes.length - Math.PI / 2;
    return [node, [220 + 145 * Math.cos(angle), 180 + 145 * Math.sin(angle)]];
  }));
  const maxWeight = pairs.length ? pairs[0][1] : 1;
  for (const [pair, weight] of pairs) {
    if (pair[0] === pair[1]) continue;
    const [x1, y1] = positions.get(pair[0]);
    const [x2, y2] = positions.get(pair[1]);
    graph.append(svgElement("line", { x1, y1, x2, y2, "stroke-width": 0.8 + 4 * weight / maxWeight, class: "graph-edge" }));
  }
  for (const node of nodes) {
    const [cx, cy] = positions.get(node);
    const group = svgElement("g", {});
    group.append(svgElement("circle", { cx, cy, r: 12, class: "graph-node" }));
    const label = svgElement("text", { x: cx, y: cy, "text-anchor": "middle", "dominant-baseline": "central", class: "graph-label" });
    label.textContent = node;
    group.append(label);
    graph.append(group);
  }
}

let layoutTimer;
let typingTimer;

function update() {
  const { monograms, digrams } = countText(input.value);
  renderCard(youCard, { monograms, digrams }, "Your");
  updateMatch({ monograms, digrams });
  document.body.classList.add("is-typing");
  clearTimeout(typingTimer);
  typingTimer = setTimeout(() => document.body.classList.remove("is-typing"), 350);
  clearTimeout(layoutTimer);
  if (digrams.size) layoutTimer = setTimeout(() => renderLayout(monograms, digrams), 250);
  else renderLayout(monograms, digrams);
}

input.addEventListener("input", update);
document.getElementById("clear-button").addEventListener("click", () => {
  input.value = "";
  update();
  input.focus();
});
document.getElementById("sample-button").addEventListener("click", () => {
  input.value = SAMPLE_TEXT;
  update();
  input.focus();
});
update();
loadGutenbergModel();
