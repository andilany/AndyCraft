"""Optional operator check using existing Playwright. Never run model-supplied code."""

import hashlib
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent
PIN = "b81b0b89285d1cbaf61c30c328e1de6bcc4b7a77906ac039acbb99bcc7b0dd79"


def protocol():
    spec = json.loads((ROOT / "protocol.json").read_text(encoding="utf-8"))
    if hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest() != PIN:
        raise ValueError("Unreviewed browser fixture")
    return spec


def render(browser, task, props):
    """Feed only validated prop codes to a fresh, offline page."""
    allowed = {f"{phase}:{i:03b}" for phase in task["oracle"] for i in range(8)}
    if not props or any(code not in allowed for code in props):
        raise ValueError("Invalid props")
    page = browser.new_page(offline=True)
    try:
        page.route(
            "**/*",
            lambda route: route.fulfill(
                content_type="text/html", body="<main><output></output><button></button></main>"
            ),
        )
        page.goto("https://workbench.invalid/")
        page.add_script_tag(content=task["view"])
        page.evaluate("""() => {
            window.switchTo = code => {
                history.replaceState(null, '', '?__state=' + code)
                const [phase, bits] = new URLSearchParams(location.search).get('__state').split(':')
                const [message, label] = view(phase, ...Array.from(bits, Number)).split('/')
                document.querySelector('output').textContent = message
                const action = document.querySelector('button')
                action.textContent = label
                action.disabled = label === '-'
            }
        }""")
        results = []
        for code in props:
            page.evaluate("code => switchTo(code)", code)
            message = page.locator("output").inner_text()
            action = page.locator("button")
            if not message or not action.is_visible() or not page.url.endswith("=" + code):
                raise ValueError("Blank or stale render")
            results.append(message + "/" + (action.inner_text() if action.is_enabled() else "-"))
        return results
    finally:
        page.close()


if __name__ == "__main__":
    with sync_playwright() as driver:
        chromium = driver.chromium.launch()
        print(chromium.version)
        for name, task in protocol()["tasks"].items():
            expected = {
                f"{phase}:{i:03b}": value
                for phase, values in task["oracle"].items()
                for i, value in enumerate(values)
            }
            if render(chromium, task, list(expected)) != list(expected.values()):
                raise SystemExit(f"Oracle mismatch in {name}")
            print(name, len(expected), len(set(expected.values())))
        chromium.close()
