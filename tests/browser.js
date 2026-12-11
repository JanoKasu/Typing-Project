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

    type("Ab ba!\nA c");
    assert(read("#character-count") === "6", "Count filtered characters");
    assert(read("#pair-count") === "3", "Combine reverse pairs and respect newlines");
    assert(read("#top-pair") === "ab" && read("#top-pair-count") === "2 occurrences", "Find most frequent pair");
    assert(doc.querySelectorAll("#pairs-list li").length === 3, "Display frequency rows");
    assert(!doc.getElementById("graph").hasAttribute("hidden"), "Show the graph");
    assert(doc.querySelectorAll("#graph circle").length === 3, "Display character nodes");
    assert(doc.querySelectorAll("#graph line").length === 2, "Exclude self-pair edges");

    type("a\nb");
    assert(read("#pair-count") === "0", "Do not connect across newlines");
    assert(doc.querySelectorAll("#graph line").length === 0, "Remove old graph edges");

    type("A!!");
    assert(read("#character-count") === "1", "Ignore unsupported characters");
    assert(doc.querySelectorAll("#graph circle").length === 1, "Show isolated characters");

    type("abcdefghijklmnopqrstuvwxyz");
    assert(doc.querySelectorAll("#pairs-list li").length === 8, "Limit the chart to eight pairs");
    doc.getElementById("clear-button").click();
    assert(input.value === "" && read("#character-count") === "0", "Clear text and statistics");
    assert(doc.getElementById("graph").hasAttribute("hidden"), "Hide empty graph");
    assert(!doc.getElementById("graph-empty").hidden, "Show empty graph message");
    assert(doc.activeElement === input, "Return focus to the input");

    result.textContent = "All browser tests passed.";
  } catch (error) {
    result.textContent = `Browser tests failed: ${error.message}`;
    throw error;
  }
});
