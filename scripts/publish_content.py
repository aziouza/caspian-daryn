"""Validate and prepare an institutional public-content change from the GitHub admin form.

No private data or uploads. All text is intended for public release and Git history.
The file path and editable sections are fixed; this script never runs shell commands.
"""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

SECTIONS = frozenset((
    "news", "events", "contests", "documents", "resources", "about", "science",
    "arts", "projects", "pupils", "tasks", "teachers", "methods", "schools",
    "ability", "parents", "apply", "remote", "games", "story", "support",
    "rules", "training", "robotics", "workshops", "faq",
))
FILE = Path(__file__).resolve().parents[1] / "data" / "content.json"


def multilingual(value, label, limit, required=False):
    value = value.strip()
    if not value and not required:
        return ""
    parts = [x.strip() for x in value.split("|")]
    if len(parts) != 3 or any(not p or len(p) > limit or re.search(r"[\x00-\x1f\x7f<>]", p) for p in parts):
        raise ValueError(f"{label}: provide three plain-text translations separated by |")
    return "|".join(parts)


def iso(value, label, required=False):
    value = value.strip()
    if not value and not required:
        return ""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError(f"{label}: use YYYY-MM-DD")
    date.fromisoformat(value)
    return value


def public_link(value):
    value = value.strip()
    if not value:
        return ""
    p = urlsplit(value)
    if len(value) > 1000 or re.search(r"[\x00-\x20\x7f\\]", value) or p.scheme != "https" or not p.hostname or p.username or p.password:
        raise ValueError("Link must be a public HTTPS URL, without credentials")
    return value


def apply_content(data, inputs):
    section = inputs.get("section", "")
    if section not in SECTIONS or section not in data or not isinstance(data[section], list):
        raise ValueError("Section is not editable")
    title = multilingual(inputs.get("title", ""), "Title", 240, True)
    description = multilingual(inputs.get("description", ""), "Description", 1800)
    start = iso(inputs.get("date", ""), "Date", section == "events")
    end = iso(inputs.get("end_date", ""), "End date")
    venue = multilingual(inputs.get("venue", ""), "Venue", 240)
    if section != "events" and (end or venue):
        raise ValueError("End date and venue are only used for events")
    if end and end < start:
        raise ValueError("End date must not be before start date")
    link = public_link(inputs.get("link", ""))
    fields = dict(title=title, description=description, date=start, link=link)
    if section == "events":
        fields.update(endDate=end or start, venue=venue)
    rows = data[section]
    existing_id = inputs.get("existing_id", "").strip()
    if existing_id:
        if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,128}", existing_id):
            raise ValueError("Invalid existing ID")
        matches = [i for i, item in enumerate(rows) if item.get("id") == existing_id]
        if len(matches) != 1:
            raise ValueError("Existing ID not found exactly once in the chosen section")
        row = {"id": existing_id, **fields}
        if rows[matches[0]] == row:
            return row, False
        rows[matches[0]] = row
        return row, True
    digest = hashlib.sha256(json.dumps([section,fields], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]
    row = {"id": "admin-" + digest, **fields}
    for old in rows:
        if old.get("id") == row["id"]:
            if old != row:
                raise ValueError("Content ID conflict")
            return row, False
    rows.insert(0, row)
    return row, True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", required=True, type=Path)
    parser.add_argument("--file", type=Path, default=FILE)
    args = parser.parse_args()
    event = json.loads(args.event.read_text(encoding="utf-8"))
    inputs = event.get("inputs", {})
    confirmed = inputs.get("publish") in (True, "true")
    data = json.loads(args.file.read_text(encoding="utf-8"))
    row, changed = apply_content(data, inputs)
    # Preview mode exercises validation without modifying even the worktree.
    if confirmed and changed:
        args.file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Valid content saved:",row["id"])
    elif confirmed:
        print("Identical content already exists:",row["id"])
    else:
        print("Preview valid. No file changed. Content ID:",row["id"])


if __name__ == "__main__":
    main()
