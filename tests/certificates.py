"""Browser integration test with synthetic data and mocked Supabase HTTP layer.
Run: python tests/certificates.py http://127.0.0.1:8765/
No live credentials or student records are used.
"""
import json, sys, tempfile, os
from pathlib import Path
from playwright.sync_api import sync_playwright
from openpyxl import Workbook
base=sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8765/"
code="12345678-1234-4234-8234-123456789abc"
record={"code":code,"number":"TEST-001","recipient":"Тест Оқушы","kind":"diploma","issuer":"Test Institution","purpose":"Test Olympiad","achievement":"І орын","issued_on":"2026-12-21","revoked":False}
records=[record.copy()]
deny=[False]
with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"),args=["--no-sandbox"])
    ctx=browser.new_context(accept_downloads=True,viewport={"width":390,"height":844})
    page=ctx.new_page()
    page.goto(base+"certificates/")
    assert page.locator("#login-button").is_disabled()
    assert page.locator("#workspace").is_hidden()
    page.route("**/certificates/config.js",lambda r:r.fulfill(content_type="application/javascript",body='window.CD_CONFIG={url:"https://test.supabase.co",key:"sb_publishable_test",verificationUrl:"https://example.org/verify/"}'))
    def mock(route):
        req=route.request;url=req.url;method=req.method
        headers={"access-control-allow-origin":"*","access-control-allow-headers":"*","access-control-allow-methods":"GET,POST,PATCH,OPTIONS"}
        def send(data=None,status=200):route.fulfill(status=status,headers=headers,content_type="application/json",body="" if data is None else json.dumps(data))
        if method=="OPTIONS":return send(None,204)
        if "/auth/v1/token" in url:return send({"access_token":"mock","expires_in":3600,"user":{"email":"test@example.org"}})
        if "cd_is_admin" in url:return send(not deny[0])
        if "cd_verify" in url:
            c=req.post_data_json["p_code"];r=next((x for x in records if x["code"]==c),None)
            return send({"status":"not_found"} if not r else {"status":"revoked"} if r["revoked"] else dict(r,status="valid"))
        if "/auth/v1/logout" in url:return send(None,204)
        if "cd_certificates" in url:
            assert req.headers.get("authorization")=="Bearer mock"
            if method=="POST":
                data=req.post_data_json;assert data and all(x.get("number") and x.get("recipient") for x in data)
                records.extend(dict(x,code=code,revoked=False) for x in data);return send(None,201)
            if method=="PATCH":
                records[0]["revoked"]=True;return send(None,204)
            return send(records)
        raise AssertionError(url)
    page.route("https://test.supabase.co/**",mock)
    def login():
        page.locator("#email").fill("test@example.org");page.locator("#password").fill("test-password");page.locator("#login-button").click()
    page.goto(base+"certificates/?lang=en")
    deny[0]=True;login();page.get_by_text("Access denied.").wait_for();assert page.locator("#workspace").is_hidden()
    deny[0]=False;login();page.locator("#workspace").wait_for();page.get_by_text("Тест Оқушы",exact=True).wait_for()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    with page.expect_download() as d:page.get_by_role("button",name="QR PNG").first.click()
    dest=Path(tmp)/"qr.png";d.value.save_as(dest);assert dest.read_bytes().startswith(b"\x89PNG")
    with page.expect_download() as d:page.get_by_role("button",name="PDF",exact=True).first.click()
    dest=Path(tmp)/"doc.pdf";d.value.save_as(dest);assert dest.read_bytes().startswith(b"%PDF-1.4")
    import fitz
    doc=fitz.open(dest);assert len(doc)==1 and doc[0].rect.width>800
    page.locator('[name=recipient]').fill("Manual Test")
    page.locator('[name=purpose]').fill("Manual Purpose")
    page.locator('[name=issued_on]').fill("2026-12-21")
    page.locator("#create-form button").click()
    page.get_by_text("Manual Test",exact=True).wait_for()
    wb=Workbook();ws=wb.active
    ws.append(["number","recipient","kind","issuer","purpose","achievement","issued_on"])
    ws.append(["TEST-XLSX","Excel Test","certificate","Test","Contest","First","2026-12-21"])
    xlsx=Path(tmp)/"test.xlsx";wb.save(xlsx)
    page.locator("#file").set_input_files(xlsx);page.get_by_text("Excel Test ·",exact=False).wait_for()
    page.locator("#import").click();page.get_by_text("Excel Test",exact=True).wait_for()
    csv=Path(tmp)/"bad.csv";csv.write_text("recipient,kind,issuer,purpose,issued_on\nTest,invalid,Test,Test,2026-12-21\n")
    page.locator("#file").set_input_files(csv);page.get_by_text("Row 2:",exact=False).wait_for();assert page.locator("#import").is_disabled()
    page.on("dialog",lambda d:d.accept());page.get_by_role("button",name="Revoke").first.click()
    page.get_by_text("Document revoked",exact=True).first.wait_for()
    # Public verification; valid synthetic record, revoked and unknown.
    page.goto(base+"verify/?lang=ru#code="+code);page.get_by_text("Документ аннулирован",exact=True).wait_for()
    records[0]["revoked"]=False;page.goto(base+"verify/#code="+code);page.get_by_text("Құжат расталды",exact=True).wait_for()
    assert page.get_by_text("Тест Оқушы",exact=True).is_visible()
    page.goto(base+"verify/?lang=en#code=00000000-0000-4000-8000-000000000002");page.get_by_text("Document not found",exact=True).wait_for()
    browser.close()
print("PASS: unconfigured, denied login, admin login, PNG/PDF, single issuance, XLSX import, invalid CSV, mobile width, revoked/valid/unknown verification and 3 languages.")
