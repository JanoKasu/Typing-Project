"""Drives the built site in headless Chromium. This is the only part not written in Blood.

Build with `blood run site.main -- /Typing-Project` first, so the check also covers
serving under a path, as GitHub Pages does.
"""
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

SITE = Path(__file__).resolve().parents[1] / "target" / "site"
BASE = "/Typing-Project"


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path: str) -> str:
        if not path.startswith(BASE + "/"):
            return str(SITE / "missing")
        return super().translate_path(path[len(BASE):])

    def log_message(self, *args) -> None:
        pass


def check(page) -> None:
    text = page.get_by_label("Text to analyze")
    you, model = page.locator("#card-you"), page.locator("#card-model")
    score = page.locator("#match-score")
    stats, keys = you.locator("dd"), you.locator(".layout-key")

    expect(model.locator(".layout-key")).to_have_count(30)
    expect(model.locator(".pairs-list li")).to_have_count(8)
    expect(model.locator("circle")).to_have_count(30)
    expect(model.locator("line")).to_have_count(60)
    expect(score).to_have_text("—")

    text.fill("Ab ba!\nA c")
    expect(stats).to_have_text(["6", "3", "ab"])
    expect(you.locator(".pairs-list li")).to_have_count(3)
    expect(you.locator("circle")).to_have_count(3)
    expect(you.locator("line")).to_have_count(2)
    expect(keys).to_have_count(30)
    assert len(set(keys.all_inner_texts())) == 30

    text.fill("he")
    expect(score).to_have_text("29%")
    text.fill("eh")
    expect(stats).to_have_text(["2", "1", "eh"])
    expect(score).to_have_text("29%")

    page.get_by_role("button", name="Try sample text").click()
    expect(score).to_have_text("68%")
    expect(text).to_be_focused()
    page.get_by_role("button", name="Clear text").click()
    expect(text).to_have_value("")
    expect(text).to_be_focused()
    expect(score).to_have_text("—")
    expect(keys).to_have_count(0)

    # Real key presses, faster than the layout can be solved.
    page.keyboard.type("the quick brown fox", delay=15)
    expect(text).to_have_value("the quick brown fox")
    expect(stats.first).to_have_text("16")
    expect(score).to_have_text("27%")
    expect(keys).to_have_count(30)
    assert page.evaluate("localStorage.length + sessionStorage.length") == 0


def main() -> int:
    handler = partial(Handler, directory=str(SITE))
    problems = []
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as playwright:
            # CHROMIUM_PATH selects an already installed browser.
            browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
            page = browser.new_page()
            page.set_default_timeout(10_000)
            page.on("pageerror", lambda error: problems.append(str(error)))
            page.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
            page.on("response", lambda r: problems.append(f"{r.status} {r.url}")
                    if r.status >= 400 else None)
            page.goto(f"http://127.0.0.1:{server.server_port}{BASE}/")
            check(page)
            browser.close()
        server.shutdown()
    print("\n".join(problems) or "All browser checks passed.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
