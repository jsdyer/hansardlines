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
                requests=[]
                page.on("request",lambda r: requests.append(r.url))
                page.goto(base)
                expect(page.locator("#bars")).to_be_in_viewport()
                assert page.locator("#bars button").count()>0
                assert not any("corpus.json" in u for u in requests)
                page.get_by_role("button",name="Halifax / Vancouver").click()
                expect(page.locator("#legend")).to_contain_text("Halifax")
                page.locator("#measure").select_option("rate")
                page.locator("#bars button").first.click()
                first=page.locator("#pick-date").input_value()
                assert "sitting="+first in page.url
                page.reload()
                expect(page.locator("#pick-date")).to_have_value(first)
                expect(page.locator("#measure")).to_have_value("rate")
                assert "ourcommons.ca" in page.locator("#day a").first.get_attribute("href")
                page.locator("#bars button").first.press("End")
                assert page.locator("#bars button").last.get_attribute("aria-pressed")=="true"
                page.locator("#expand").click()
                page.get_by_role("button",name="AI / artificial intelligence").click()
                assert not any("corpus.json" in u for u in requests)
                page.get_by_role("button",name="All speeches and filters").click()
                expect(page.locator("#results")).to_be_visible(timeout=20000)
                page.locator("#choices button").nth(1).click()
                expect(page.locator("#result-title")).to_contain_text("artificial intelligence")
                page.goto(base+"#q=housing&preview=1")
                page.get_by_role("button",name="housing / groceries").click()
                if page.locator("#expand").get_attribute("aria-expanded")=="true":page.locator("#expand").click()
                page.evaluate("scrollTo(0,0)")
                expect(page.get_by_role("button",name="Search debates")).to_be_in_viewport()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.screenshot(path=str(screenshots/"mobile.png"))
                report = page.locator(".tiles a").first
                report.click()
                expect(page.locator("h1")).to_contain_text("housing")
                assert page.locator("tbody tr").count() > 0
                page.get_by_role("link",name="Explore “housing” by speaker or party").click()
                expect(page.locator("#status")).to_contain_text("Search complete.",timeout=20000)
                expect(page.locator("#summary")).to_contain_text("mentions per 10,000")
                assert "#Int-" in page.locator("#matches a").first.get_attribute("href")
                page.locator("#leaders button").first.click()
                assert "speaker=" in page.url
                page.get_by_role("button",name="Show all speakers").click()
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
                page.set_viewport_size({"width":320,"height":700})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.set_viewport_size({"width":1120,"height":850})
                page.screenshot(path=str(screenshots/"desktop.png"))
                page.locator("#phrase").fill("housing")
                page.locator("#other").fill("")
                page.locator("#joint-search").click()
                expect(page.locator("#other")).to_be_focused()
                page.locator("#other").fill("groceries")
                page.locator("#joint-search").click()
                expect(page.locator("#summary")).to_contain_text("containing both phrases")
                assert "show=both" in page.url
                page.reload()
                expect(page.locator("#summary")).to_contain_text("containing both phrases")
                if page.locator("#matches li").count():
                    marked=page.locator("#matches li").first.locator("mark")
                    assert [m.lower() for m in marked.all_text_contents()]==["housing","groceries"]
                page.locator("#reading-mode button").nth(1).click()
                assert "show=2" in page.url
                expect(page.locator("#choices button").nth(1)).to_have_attribute("aria-pressed","true")
                page.locator("#jump-search").click()
                expect(page.locator("#phrase")).to_be_focused()
                page.goto(base+"history/tariffs/")
                expect(page.locator("#comparison .era")).to_have_count(2)
                expect(page.locator("#comparison")).to_contain_text("2024-12-17")
                expect(page.locator("#comparison")).to_contain_text("2025-05-26")
                page.locator("#window").select_option("20")
                page.locator("#cut").fill("2024-06-01")
                page.get_by_role("button",name="Compare",exact=True).click()
                expect(page.locator("#comparison")).to_contain_text("20 sittings")
                assert '#Int-' in page.locator('#comparison a').first.get_attribute('href')
                with page.expect_download() as saved:
                    page.locator('#download').click()
                assert len(saved.value.path().read_text().splitlines()) == 41
                page.reload()
                expect(page.locator("#cut")).to_have_value("2024-06-01")
                page.locator("#month").click()
                assert page.locator("#timeline .era").count()>12
                assert "2025-03 ·" not in page.locator("#timeline").inner_text()
                page.locator("#topic").select_option("housing")
                expect(page.locator("h1")).to_contain_text("housing")
                expect(page.locator("#cut")).to_have_value("2024-06-01")
                page.set_viewport_size({"width":320,"height":700})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
