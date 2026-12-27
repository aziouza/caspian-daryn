"""Build a narrowly scoped GitHub Pages artifact, excluding staff and repo files."""
from pathlib import Path
import shutil
import sys
root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve()
if out.exists():
    raise SystemExit("Output directory must not already exist")
out.mkdir(parents=True)
files = [
    ".nojekyll", "index.html", "ru.html", "en.html", "manifest.json",
    "assets/share-preview.jpg", "assets/favicon.ico", "assets/icon-192.png", "assets/icon-512.png",
    "assets/main.css", "assets/mangystau.css", "assets/ui.js",
    "assets/winter.css", "assets/winter.js",
    "assets/caspian-daryn.webp", "assets/hero-students.webp", "assets/coast.svg", "assets/coast-winter.svg",
    "assets/ornament.svg", "assets/tide.svg", "assets/fonts/IBM-Plex-Sans-Regular.ttf",
    "assets/fonts/IBM-Plex-Sans-Bold.ttf", "assets/fonts/IBM-Plex-Sans-Regular.woff2",
    "assets/fonts/IBM-Plex-Sans-Bold.woff2", "assets/fonts/OFL.txt",
    "data/content.json", "data/books.json", "verify/index.html",
    "certificates/config.js", "certificates/core.js", "certificates/i18n.js",
    "certificates/style.css", "certificates/verify.js",
]
for relative in files:
    source = root / relative
    assert source.is_file() and not source.is_symlink(), relative
    destination = out / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
print(f"PASS: {len(files)} allowlisted public files; no private staff, SQL, QR/PDF issuance tools or tests")
