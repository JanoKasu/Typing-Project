"use strict";

window.addEventListener("load", () => {
  const result = document.getElementById("result");
  try {
    const app = document.getElementById("app").contentWindow;
    const doc = app.document;
    const input = doc.getElementById("typing-input");
    const read = (selector) => doc.querySelector(selector).textContent.trim();
    const assert = (condition, message) => {
      if (!condition) throw new Error(message);
    };
    const type = (text) => {
      input.value = text;
      input.dispatchEvent(new app.Event("input", { bubbles: true }));
    };

    const you = (selector) => doc.querySelector(`#card-you ${selector}`);
    const youAll = (selector) => doc.querySelectorAll(`#card-you ${selector}`);
    const stat = (key) => you(`[data-stat="${key}"]`).textContent.trim();
    const graph = you('[data-role="graph"]');

    type("Ab ba!\nA c");
    assert(stat("characters") === "6", "Count filtered characters");
    assert(stat("pairs") === "3", "Combine reverse pairs and respect newlines");
    assert(stat("top") === "ab", "Find most frequent pair");
    assert(youAll('[data-role="pairs"] li').length === 3, "Display frequency rows");
    assert(!graph.hasAttribute("hidden"), "Show the graph");
    assert(youAll('[data-role="graph"] circle').length === 3, "Display character nodes");
    assert(youAll('[data-role="graph"] line').length === 2, "Exclude self-pair edges");

    type("a\nb");
    assert(stat("pairs") === "0", "Do not connect across newlines");
    assert(youAll('[data-role="graph"] line').length === 0, "Remove old graph edges");

    type("A!!");
    assert(stat("characters") === "1", "Ignore unsupported characters");
    assert(youAll('[data-role="graph"] circle').length === 1, "Show isolated characters");

    type("abcdefghijklmnopqrstuvwxyz");
    assert(youAll('[data-role="pairs"] li').length === 8, "Limit the chart to eight pairs");
    doc.getElementById("clear-button").click();
    assert(input.value === "" && stat("characters") === "0", "Clear text and statistics");
    assert(graph.hasAttribute("hidden"), "Hide empty graph");
    assert(!you('[data-role="graph-empty"]').hidden, "Show empty graph message");
    assert(doc.activeElement === input, "Return focus to the input");
    assert(doc.getElementById("layout-grid").hasAttribute("hidden"), "Hide empty layout");
    assert(app.localStorage.length === 0 && app.sessionStorage.length === 0, "Do not store input");
    type("the quick brown fox jumps over the lazy dog; pack my box, then rest.");
    setTimeout(() => {
      try {
        const keys = [...doc.querySelectorAll("#layout-grid .layout-key")].map((key) => key.textContent);
        assert(keys.length === 30 && new Set(keys).size === 30, "Place every key exactly once");
        const modelKeys = [...doc.querySelectorAll("#gutenberg-grid .layout-key")].map((key) => key.textContent);
        assert(modelKeys.length === 30 && new Set(modelKeys).size === 30, "Load every model key exactly once");
        assert(!doc.getElementById("gutenberg-grid").hasAttribute("hidden"), "Show the saved model");
        const model = (selector) => doc.querySelector(`#card-model ${selector}`);
        assert(model('[data-stat="pairs"]').textContent !== "0", "Show model pair statistics");
        assert(doc.querySelectorAll('#card-model [data-role="pairs"] li').length === 8, "Show model frequency rows");
        assert(doc.querySelectorAll('#card-model [data-role="graph"] circle').length === 30, "Show model graph nodes");
        assert(doc.querySelectorAll('#card-model [data-role="graph"] line').length === 60, "Show model graph connections");
        assert(/^\d+%$/.test(read("#match-score")), "Show a model match score");
        type("he");
        const forwardScore = read("#match-score");
        type("eh");
        assert(forwardScore !== "0%" && read("#match-score") === forwardScore, "Score a pair and its reverse the same");
        assert(read("#gutenberg-status") === "TRAINED", "Mark the saved model as trained");
        assert(read("#gutenberg-summary").includes("5 public-domain Project Gutenberg books"), "Show model provenance");
        assert(app.localStorage.length === 0, "Do not store input");
        result.textContent = "All browser tests passed.";
      } catch (error) {
        result.textContent = `Browser tests failed: ${error.message}`;
      }
    }, 3000);
  } catch (error) {
    result.textContent = `Browser tests failed: ${error.message}`;
    throw error;
  }
});
