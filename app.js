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

const input = document.getElementById("typing-input");
const clearButton = document.getElementById("clear-button");
const characterCount = document.getElementById("character-count");
const pairCount = document.getElementById("pair-count");
const topPair = document.getElementById("top-pair");
const topPairCount = document.getElementById("top-pair-count");
const pairsEmpty = document.getElementById("pairs-empty");
const pairsList = document.getElementById("pairs-list");
const graphEmpty = document.getElementById("graph-empty");
const graph = document.getElementById("graph");

function svgElement(name, attributes) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attributes)) {
    element.setAttribute(key, String(value));
  }
  return element;
}

function renderPairs(pairs) {
  pairsList.replaceChildren();
  pairsEmpty.hidden = pairs.length > 0;
  for (const [pair, count] of pairs.slice(0, 8)) {
    const row = document.createElement("li");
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
    value.textContent = count.toLocaleString();
    row.setAttribute("aria-label", `${pair}: ${count}`);
    row.append(label, track, value);
    pairsList.append(row);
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

function update() {
  const { monograms, digrams } = countText(input.value);
  const pairs = [...digrams].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  characterCount.textContent = [...monograms.values()].reduce((sum, count) => sum + count, 0).toLocaleString();
  pairCount.textContent = digrams.size.toLocaleString();
  topPair.textContent = pairs.length ? pairs[0][0] : "—";
  topPairCount.textContent = pairs.length ? `${pairs[0][1].toLocaleString()} ${pairs[0][1] === 1 ? "occurrence" : "occurrences"}` : "Waiting for input";
  renderPairs(pairs);
  renderGraph(monograms, pairs);
}

input.addEventListener("input", update);
clearButton.addEventListener("click", () => {
  input.value = "";
  update();
  input.focus();
});
update();
