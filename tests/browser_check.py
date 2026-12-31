"""Run web/tests/browser.html in headless Chromium and report the result."""
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

WEB_ROOT = Path(__file__).resolve().parents[1] / "web"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass


def main() -> int:
    handler = partial(QuietHandler, directory=str(WEB_ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as playwright:
            # CHROMIUM_PATH selects an already installed browser.
            browser = playwright.chromium.launch(
                executable_path=os.environ.get("CHROMIUM_PATH")
            )
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{server.server_port}/tests/browser.html")
            page.wait_for_function(
                "document.getElementById('result').textContent !== 'Running...'"
            )
            result = page.inner_text("#result")
            browser.close()
        server.shutdown()
    print(result)
    return 0 if result == "All browser tests passed." else 1


if __name__ == "__main__":
    sys.exit(main())
