"""Exercise the Vite production bundle or an explicitly supplied public URL."""
import argparse
import shutil
import subprocess
import time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--url",default="")
args=parser.parse_args()
server=None
url=args.url.rstrip("/") or "http://127.0.0.1:18647"
try:
    if not args.url:
        server=subprocess.Popen([shutil.which("node"),"node_modules/vite/bin/vite.js","preview","--port","18647","--strictPort","--host","127.0.0.1"],cwd=root/"frontend",stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for attempt in range(60):
            try:
                with urlopen(url,timeout=1): break
            except OSError: time.sleep(.2)
    with sync_playwright() as p:
        browser=p.chromium.launch(channel="msedge")
        for label,width in [("desktop",1440),("mobile",390)]:
            page=browser.new_page(viewport={"width":width,"height":900})
            errors=[]
            page.on("pageerror",lambda err:errors.append(str(err)))
            page.goto(url)
            page.get_by_text("48 titles",exact=True).wait_for()
            page.get_by_text("193 copies",exact=True).wait_for()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.screenshot(path=str(root/f"docs/screenshots/{label}.png"))
            page.get_by_role("link",name="Explore the voice operations demo").click()
            page.get_by_role("button",name="Simulate example call").click()
            page.get_by_text("Demonstration completed.").wait_for()
            page.locator(".ops").screenshot(path=str(root/f"docs/screenshots/demo-{label}.png"))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.goto(url+"/catalogue")
            page.get_by_label("Search catalogue").fill("Artificial Intelligence: A Modern Approach")
            assert page.locator(".shelves a").count()==1
            page.locator(".shelves a").first.click()
            page.get_by_role("heading",name="Physical copies").wait_for()
            page.screenshot(path=str(root/f"docs/screenshots/title-{label}.png"))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.get_by_role("link",name="Ask about this book").click()
            page.get_by_role("heading",name="Ask the librarian").wait_for()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors,errors
            page.close()
            print(label,"public release checks passed")
        browser.close()
finally:
    if server:
        server.terminate()
        server.wait(timeout=10)
