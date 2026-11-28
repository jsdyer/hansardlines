"""Exercise a real search at a project subpath on mobile and desktop."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        shutil.copytree(ROOT / "dist", Path(temp) / "hansardlines")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler,directory=temp))
        base = f"http://127.0.0.1:{server.server_port}/hansardlines/"
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
                page = browser.new_page(viewport={"width":390,"height":844})
                errors = []
                page.on("pageerror",lambda e: errors.append(str(e)))
                page.goto(base)
                expect(page.get_by_role("button",name="Search debates")).to_be_in_viewport()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.screenshot(path=str(screenshots/"mobile.png"))
                report = page.locator(".tiles a").first
                report.click()
                expect(page.locator("h1")).to_contain_text("housing")
                assert page.locator("tbody tr").count() > 0
                page.get_by_role("link",name="Explore “housing” by speaker or party").click()
                expect(page.locator("#status")).to_have_text("Search complete.",timeout=20000)
                expect(page.locator("#summary")).to_contain_text("mentions per 10,000")
                assert "#Int-" in page.locator("#matches a").first.get_attribute("href")
                page.locator("#breakdown summary").click()
                expect(page.locator("#by-day tbody tr").first).to_be_visible()
                page.locator("#party").select_option(index=1)
                page.locator("#speaker").select_option(index=1)
                page.locator("#sitting").select_option(index=1)
                assert "speaker=" in page.url
                page.locator("#phrase").fill("a completely absent expression qzxvq")
                page.get_by_role("button",name="Search debates").click()
                expect(page.locator("#status")).to_contain_text("No matches")
                page.locator("#party").select_option("")
                page.locator("#speaker").select_option("")
                page.locator("#sitting").select_option("")
                page.locator("#phrase").fill("the")
                page.get_by_role("button",name="Search debates").click()
                expect(page.locator("#more")).to_be_visible()
                page.locator("#more").click()
                assert page.locator("#matches li").count() == 30
                page.set_viewport_size({"width":1120,"height":850})
                page.screenshot(path=str(screenshots/"desktop.png"))
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
