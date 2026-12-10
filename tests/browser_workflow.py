"""Run the live frontend against an isolated FastAPI database and a local browser."""
import hashlib
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work:
    password = secrets.token_urlsafe()
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1).hex()
    api = "http://127.0.0.1:18641"
    site = "http://127.0.0.1:18642"
    env = dict(os.environ, DATABASE_URL="sqlite:///" + (Path(work) / "test.db").as_posix(),
               ADMIN_PASSWORD_HASH=salt.hex()+"$"+digest, CORS_ORIGINS=site, APP_ENV="test",
               GEMINI_API_KEY="", VITE_API_BASE_URL=api)
    commands = [([sys.executable,"-m","uvicorn","main:app","--port","18641"],"backend"),
                ([shutil.which("node"),"node_modules/vite/bin/vite.js","--port","18642","--strictPort","--host","127.0.0.1"],"frontend")]
    processes = []
    try:
        for command, directory in commands:
            processes.append(subprocess.Popen(command,cwd=root/directory,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
        for url in [api+"/health",site]:
            for attempt in range(80):
                try:
                    with urlopen(url,timeout=1):
                        break
                except OSError:
                    time.sleep(.25)
            else:
                raise RuntimeError("Local test service did not start")
        with sync_playwright() as runner:
            browser=runner.chromium.launch(channel=os.getenv("PLAYWRIGHT_CHANNEL","msedge"))
            page=browser.new_page()
            errors=[]
            page.on("pageerror",lambda exc: errors.append(str(exc)))
            page.goto(site+"/admin/books")
            page.wait_for_url("**/admin/login")
            page.get_by_label("Administrator password").fill(password)
            page.get_by_role("button",name="Sign in",exact=True).click()
            page.wait_for_url("**/admin/overview")
            page.get_by_role("link",name="Books",exact=True).click()
            page.get_by_role("textbox",name="title",exact=True).fill("Browser verification title")
            page.get_by_label("author",exact=True).fill("Library staff")
            page.get_by_label("category",exact=True).fill("Reference")
            page.get_by_role("button",name="Save title").click()
            page.get_by_role("option",name="Browser verification title").wait_for(state="attached")
            page.get_by_role("link",name="Inventory",exact=True).click()
            page.get_by_label("Title",exact=True).select_option(label="Browser verification title")
            for field,value in {"accession number":"E2E-1","floor":"First","shelf number":"A","rack number":"1","department":"IT"}.items():
                page.get_by_label(field,exact=True).fill(value)
            page.get_by_role("button",name="Save copy").click()
            page.get_by_text("Saved to library inventory.").wait_for()
            page.goto(site+"/catalogue")
            page.get_by_label("Search catalogue").fill("Browser verification title")
            page.locator(".shelves a").click()
            page.get_by_text("E2E-1",exact=False).wait_for()
            page.goto(site+"/admin/live-calls")
            page.get_by_text("Connected",exact=True).wait_for()
            page.locator(".ops").screenshot(path=str(root/"docs/screenshots/staff-live.png"))
            page.goto(site+"/admin/agent")
            page.get_by_label("Opening greeting").fill("Welcome to the library help desk.")
            page.get_by_role("button",name="Save preferences").click()
            page.get_by_text("Preferences saved for new telephone calls.").wait_for()
            page.reload()
            assert page.get_by_label("Opening greeting").input_value()=="Welcome to the library help desk."
            page.get_by_role("button",name="Sign out").click()
            page.wait_for_url("**/admin/login")
            for name,width in [("desktop",1440),("mobile",390)]:
                page.set_viewport_size({"width":width,"height":900})
                page.goto(site)
                page.get_by_role("heading",level=1).wait_for()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                # Production screenshots are captured by public_release.py against the 48-title catalogue.
                if width<768:
                    page.get_by_role("button",name="Open menu").click()
                    page.get_by_role("link",name="Staff sign-in").wait_for()
                    page.keyboard.press("Escape")
                page.goto(site+"/demo")
                page.get_by_role("button",name="Simulate example call").click()
                page.get_by_text("Demonstration completed.").wait_for()
                page.locator(".ops").screenshot(path=str(root/f"docs/screenshots/demo-{name}.png"))
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors,errors
            browser.close()
            print("PASS: login, book creation, copy creation, live catalogue, staff WebSocket and logout")
    finally:
        for proc in processes:
            proc.terminate()
        for proc in processes:
            proc.wait(timeout=10)
