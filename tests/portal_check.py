"""Offline smoke test. Run with Python 3.11+ from a repository checkout."""
import json
import tomllib
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

root = Path(__file__).resolve().parents[1]
roles = set("frontend-dev a11y-expert i18n-expert qa-engineer seo-specialist code-reviewer".split())
for role in sorted(roles):
    path = root / ".codex" / "agents" / (role + ".toml")
    config = tomllib.loads(path.read_text(encoding="utf-8"))
    assert config["name"] == role and all(config[k].strip() for k in ("description", "developer_instructions")), role

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.feeds, self.links, self.tests = [], [], [], []
        self.lang = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        for key, items in (("id", self.ids), ("data-feed", self.feeds), ("data-test", self.tests)):
            if key in a:
                items.append(a[key])
        if tag == "a":
            self.links.append(a.get("href", ""))

data = json.loads((root / "data/content.json").read_text(encoding="utf-8"))
for section, rows in data.items():
    for i, row in enumerate(rows):
        for field in ("title", "description", "venue"):
            value = row.get(field, "")
            if "|" in value:
                parts = value.split("|")
                assert len(parts) == 3 and all(x.strip() for x in parts), (section, i, field)
for event in data["events"]:
    assert date.fromisoformat(event["date"]) <= date.fromisoformat(event.get("endDate") or event["date"])
for file, lang in (("index.html", "kk"), ("ru.html", "ru"), ("en.html", "en")):
    page = Page()
    page.feed((root / file).read_text(encoding="utf-8"))
    assert page.lang == lang and len(set(page.ids)) == len(page.ids), file
    assert sorted(page.feeds) == sorted(data), file
    assert sorted(map(int, page.tests)) == [0, 1, 2, *range(6, 17)], file
    for link in page.links:
        if link.startswith("#") and len(link) > 1:
            assert link[1:] in page.ids, (file, link)
        assert not link.startswith(("admin/", "certificates/")), file
for staff in ("admin/index.html", "admin/editor.js", "certificates/index.html", "certificates/admin.js"):
    assert not (root / staff).exists(), staff
print(f"PASS: {len(roles)} agent profiles, 3 locales, {len(data)} sections, {len(data['events'])} events")


books = json.loads((root / "data/books.json").read_text(encoding="utf-8"))["books"]
assert len(books) == 100 and all(isinstance(row[0], str) and isinstance(row[1], list) for row in books)
assert not any(row["title"].strip().lower() in {"test", "test1"} for row in data["news"])
print("PASS: 100 catalogue entries, no known test news")

# Preserve the institution's original mark on the public QR verifier.
verifier = (root / "verify/index.html").read_text(encoding="utf-8")
assert 'src="../assets/caspian-daryn.webp"' in verifier
assert '<svg' not in verifier
assert 'name="referrer" content="no-referrer"' in verifier
for file in ("index.html", "ru.html", "en.html"):
    html = (root / file).read_text(encoding="utf-8")
    assert 'name="referrer" content="no-referrer"' in html, file
    assert 'http-equiv="refresh"' not in html.lower(), file
print("PASS: original QR logo, referrer privacy, no unexpected meta redirect")

for weight in ("Regular","Bold"):
    original=root/"assets"/"fonts"/f"IBM-Plex-Sans-{weight}.ttf"
    compressed=original.with_suffix(".woff2")
    assert compressed.read_bytes()[:4] == b"wOF2"
    assert compressed.stat().st_size < original.stat().st_size
print("PASS: locally hosted WOFF2 font files and TTF fallbacks")

for file in ("index.html","ru.html","en.html"):
    html=(root/file).read_text(encoding="utf-8")
    assert 'href="verify/' not in html
    assert 'content-admin.yml' not in html
assert "Лақап ат|Псевдоним|Alias" not in (root/"assets/ui.js").read_text(encoding="utf-8")
print("PASS: anonymous practice, no public QR navigation, no public content admin link")

# Localized discoverability and mobile navigation.
for file in ("index.html", "ru.html", "en.html"):
    html = (root/file).read_text(encoding="utf-8")
    for tag in ('name="description"', 'property="og:title"', 'property="og:description"',
                'property="og:image"', 'property="og:url"', 'name="twitter:card"',
                'rel="canonical"', 'hreflang="kk"', 'hreflang="ru"', 'hreflang="en"',
                'hreflang="x-default"', 'rel="manifest"', 'aria-controls="directory"'):
        assert tag in html, (file,tag)
    assert 'src=""' not in html
manifest = json.loads((root/"manifest.json").read_text(encoding="utf-8"))
assert all((root/i["src"]).is_file() for i in manifest["icons"])
assert (root/"assets/favicon.ico").is_file()
assert "Зерде|Зерде|Zerde" in (root/"data/content.json").read_text(encoding="utf-8")
print("PASS: localized metadata, manifest icons, collapsible directory, Zerde translation")
