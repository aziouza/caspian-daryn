"""Real-browser regression suite; uses an isolated browser context per locale."""
import json
from datetime import datetime
import os
import sys
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip("/") + "/"
subjects = [0, 1, 2, *range(6, 17)]
locales = [
    ("index.html", "kk", "Математика", 360),
    ("ru.html", "ru", "Математика", 768),
    ("en.html", "en", "Mathematics", 1440),
]
with sync_playwright() as p:
    options = {"headless": True}
    if os.getenv("CHROMIUM_EXECUTABLE"):
        options["executable_path"] = os.environ["CHROMIUM_EXECUTABLE"]
    browser = p.chromium.launch(**options)
    for filename, lang, keyword, width in locales:
        context = browser.new_context(viewport={"width": width, "height": 850}, has_touch=width==360)
        page = context.new_page()
        page.set_default_timeout(10000)
        errors, writes, failed = [], [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: writes.append(r.method) if r.method not in ("GET", "HEAD") else None)
        page.on("requestfailed", lambda r: failed.append(r.url))
        page.clock.set_fixed_time(datetime(2026, 12, 26, 12, 0))
        assert page.goto(urljoin(base, filename)).ok
        page.wait_for_selector("#schedule .planner")
        assert page.locator("html").get_attribute("lang") == lang
        assert page.locator("body").evaluate("e => e.classList.contains('winter-mode')")
        assert page.locator(".winter-garland").count() == 2
        assert page.locator(".winter-forest i").count() == 4
        assert page.locator(".winter-snow").is_visible()
        assert page.locator(".winter-snow").evaluate("e => getComputedStyle(e).pointerEvents") == "none"
        page.click(".winter-toggle")
        assert page.locator(".winter-snow").is_hidden()
        page.reload()
        assert page.locator(".winter-snow").is_hidden()
        page.click(".winter-toggle")
        assert page.locator(".winter-snow").is_visible()
        page.emulate_media(reduced_motion="reduce")
        assert page.locator(".winter-snow").is_hidden()
        page.emulate_media(reduced_motion="no-preference")
        page.locator(".winter-snow").wait_for(state="visible")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert sorted(map(int, page.locator(".practice").evaluate_all("els=>els.map(e=>e.dataset.test)"))) == subjects
        assert page.locator(".section-trigger").count() == 32
        for img in page.locator("img").all():
            assert img.evaluate("e=>e.complete && e.naturalWidth>0")
        if width <= 1180:
            page.click("#toggle")
            assert page.locator("header nav").is_visible()
            page.click("#toggle")
            assert not page.locator("header nav").is_visible()
        month = page.locator("#schedule .month strong").inner_text()
        page.click("#schedule .month button:last-child")
        assert page.locator("#schedule .month strong").inner_text() != month
        page.click("#schedule .month button:first-child")
        assert page.locator("#schedule .month strong").inner_text() == month
        day = page.locator("#schedule [data-day]").first
        if day.count():
            expected = int(day.get_attribute("aria-label").split(" · ")[-1])
            day.click()
            assert page.locator("#schedule .plan-row").count() == expected
        assert page.locator("#exams").is_hidden() and page.locator("#info-page").is_hidden()
        page.wait_for_selector("#headlines article")
        page.click(".service-links a[href*='view=info#resources']")
        page.wait_for_selector("dialog input[type=search]")
        page.click("#close")
        assert page.locator("#info-page").is_visible()
        if width <= 980:
            assert page.locator("#directory").is_hidden()
            page.click("#directory-toggle")
            assert page.locator("#directory").is_visible()
            page.click("#directory-toggle")
            assert page.locator("#directory").is_hidden()
            page.click("#directory-toggle")
        # Backdrop dismissal uses actual coordinates, not a synthetic element click.
        link = page.locator(".directory a").first
        link.click()
        page.locator("dialog").wait_for(state="visible")
        page.wait_for_timeout(250)  # allow the short opening animation to settle
        rect = page.locator("dialog").bounding_box()
        assert rect
        page.locator("#dialog-title").click()
        assert page.locator("dialog").is_visible()
        # Every available margin on desktop and mobile closes the same panel.
        points = [(2, rect["y"] + rect["height"]/2),
                  (width-2, rect["y"] + rect["height"]/2),
                  (width/2, 2), (width/2, 848)]
        tested = 0
        for x, y in points:
            if rect["x"] <= x < rect["x"] + rect["width"] and rect["y"] <= y < rect["y"] + rect["height"]:
                continue
            if not page.locator("dialog").is_visible():
                link.click()
                page.wait_for_timeout(250)
            if width == 360:
                page.touchscreen.tap(x, y)
            else:
                page.mouse.click(x, y)
            page.locator("dialog").wait_for(state="hidden")
            tested += 1
        assert tested >= 2, "Backdrop margins not exercised"
        link.click()
        page.click("#close")
        page.locator("dialog").wait_for(state="hidden")
        assert page.locator(".hero").is_hidden()
        assert page.locator(".winter-snow").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.fill("#topic", "ProEco")
        assert page.locator('.directory a[href="#science"]').is_visible()
        page.fill("#topic", "")
        assert page.locator(".directory a:visible").count() == 30
        for link in page.locator(".directory a").all():
            name = link.inner_text()
            link.click()
            assert page.locator("dialog").is_visible()
            assert page.locator("#dialog-title").inner_text() == name
            page.wait_for_selector(".entries > *")
            if link.get_attribute("href") == "#results":
                assert page.locator("dialog input[type=search]").count() == 0
            page.wait_for_timeout(220)
            rect = page.locator("dialog").bounding_box()
            assert rect and rect["x"] > 2
            if width == 360:
                page.touchscreen.tap(2, rect["y"] + rect["height"]/2)
            else:
                page.mouse.click(2, rect["y"] + rect["height"]/2)
            page.locator("dialog").wait_for(state="hidden")
        page.click("#resources .section-trigger")
        page.wait_for_selector("dialog input[type=search]")
        page.fill("dialog input[type=search]", "Абай")
        assert "3 / 100" in page.locator("dialog").inner_text()
        page.fill("dialog input[type=search]", "not-a-real-book-123")
        assert "0 / 100" in page.locator("dialog").inner_text()
        # Search inputs may consume Escape to clear their value. Exercise the real close control.
        page.click("#close")
        page.locator("dialog").wait_for(state="hidden")
        if width <= 1180:
            page.click("#toggle")
        page.click('[data-route="practice"]')
        page.wait_for_selector("#exams")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.fill("#search", keyword)
        assert page.locator("[data-category]:visible").count() == 1
        page.fill("#search", "")
        for category, count in [("3", 8), ("1", 6), ("0", 14)]:
            page.click(f'[data-filter="{category}"]')
            assert page.locator("[data-category]:visible").count() == count
        # Independent known maths answer; dynamic question and option ordering.
        correct = {"4x + 6 = 34. x = ?":"7","3, 6, 12, 24, ?":"48","√81 + 4² = ?":"25",
                   "3(x − 2) = 21. x = ?":"9","2⁵ − 3² = ?":"23","15% × 240 = ?":"36",
                   "x + y = 12, x − y = 4. xy = ?":"32","1/3 + 1/6 = ?":"1/2","2, 5, 10, 17, 26, ?":"37"}
        page.click('[data-test="0"]')
        first = set(page.locator("dialog legend").all_text_contents())
        page.wait_for_timeout(250)
        rect = page.locator("dialog").bounding_box()
        if width == 360:
            page.touchscreen.tap(2, rect["y"] + rect["height"]/2)
        else:
            page.mouse.click(2, rect["y"] + rect["height"]/2)
        page.locator("dialog").wait_for(state="hidden")
        page.click('[data-test="0"]')
        second = set(page.locator("dialog legend").all_text_contents())
        assert {s.split(". ",1)[1] for s in first}.isdisjoint({s.split(". ",1)[1] for s in second})
        for fieldset in page.locator("dialog fieldset").all():
            prompt = fieldset.locator("legend").inner_text().split(". ", 1)[1]
            for label in fieldset.locator("label").all():
                if label.inner_text().strip() == correct[prompt]:
                    label.locator("input").check()
                    break
            else:
                raise AssertionError(prompt)
        page.click("dialog form button")
        assert "4 / 4" in page.locator(".cert").inner_text()
        assert page.locator("dialog input").count() == 0, "Practice certificate must remain anonymous"
        assert page.pdf().startswith(b"%PDF")
        page.keyboard.press("Escape")
        for subject in subjects:
            if subject == 0:
                continue
            page.click(f'[data-test="{subject}"]')
            assert page.locator("dialog fieldset").count() == 3
            for fieldset in page.locator("dialog fieldset").all():
                fieldset.locator("input").first.check()
            page.click("dialog form button")
            assert "/ 3" in page.locator(".cert").inner_text()
            page.keyboard.press("Escape")
        page.reload()
        assert page.locator("#history article").count() == 14
        if lang == "kk":
            page.goto(urljoin(base,"en.html?view=practice"))
            assert "Mathematics" in page.locator("#history").inner_text()
            page.goto(urljoin(base,filename+"?view=practice"))
        page.click("#clear")
        page.click("#cancel-clear")
        assert page.locator("#history article").count() == 14
        page.click("#clear")
        page.click("#confirm-clear")
        assert page.locator("#history article").count() == 0
        assert not errors and not writes and not failed, (errors, writes, failed)
        assert page.locator('a[href*="admin/"],a[href*="certificates/"],a[href^="verify/"]').count() == 0
        assert page.locator('a[href*="content-admin.yml"]').count() == 0
        print(f"PASS: {lang} {width}px — search, filters, calendar, 30 sections, books, all 14 subjects, PDF, history")
        context.close()
    page = browser.new_page()
    for path in ("admin/", "admin/index.html", "admin/editor.js", "certificates/index.html", "certificates/admin.js"):
        assert page.request.get(urljoin(base, path)).status == 404, path
    page.goto(urljoin(base, "verify/"))
    assert page.locator(".brand img").evaluate("e=>e.complete && e.naturalWidth>0")
    assert page.locator(".brand img").get_attribute("src") == "../assets/caspian-daryn.webp"
    assert page.locator("#check").is_disabled(), "Unconfigured verifier must fail closed"
    assert page.locator("#result").is_hidden()
    print("PASS: staff routes excluded; unconfigured verifier fails closed")
    browser.close()
