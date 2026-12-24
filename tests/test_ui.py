"""Playwright end-to-end UI tests for SportIQ."""
import subprocess
import time
import urllib.request
import pytest
from playwright.sync_api import sync_playwright


@pytest.fixture(scope="module")
def dash_server():
    proc = subprocess.Popen(
        [".venv/bin/python", "app.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    for _ in range(30):
        try:
            urllib.request.urlopen("http://127.0.0.1:8050", timeout=1)
            break
        except Exception:
            time.sleep(0.5)
    yield "http://127.0.0.1:8050"
    proc.terminate()
    proc.wait(timeout=5)


def test_all_seven_routes_render(dash_server):
    routes = [
        "/",
        "/data-lab",
        "/player-analytics",
        "/player-dna",
        "/prediction-lab",
        "/team-builder",
        "/match-center",
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        for r in routes:
            page.goto(f"{dash_server}{r}", wait_until="networkidle")
            assert page.locator("text=SportIQ").first.is_visible()
        browser.close()
