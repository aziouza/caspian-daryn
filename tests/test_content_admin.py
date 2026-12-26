import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from publish_content import apply_content

BASE = {"news":[],"events":[],"results":[]}
ITEM = dict(section="news", title="Жаңалық|Новость|News", description="Жаңа|Новая|New", date="2026-12-26")


class ContentAdmin(unittest.TestCase):
    def test_new_update_and_idempotence(self):
        d = copy.deepcopy(BASE)
        row, changed = apply_content(d, ITEM)
        self.assertTrue(changed)
        self.assertEqual(apply_content(d, ITEM), (row, False))
        updated, changed = apply_content(d, dict(ITEM, existing_id=row["id"], title="Жаңарту|Обновление|Update"))
        self.assertTrue(changed)
        self.assertEqual(len(d["news"]), 1)
        self.assertEqual(updated["id"], row["id"])
    def test_event_dates_and_scope(self):
        d=copy.deepcopy(BASE)
        for edits in ({"section":"results"},{"section":"events","date":""},
                      {"section":"events","end_date":"2026-01-01"},
                      {"title":"<script>|b|c"},{"link":"javascript:alert(1)"},
                      {"link":"https://user:password@example.org"},{"existing_id":"missing"}):
            with self.subTest(edits=edits):
                with self.assertRaises(ValueError):
                    apply_content(d,dict(ITEM,**edits))
        self.assertEqual(d, BASE)
        row,_=apply_content(d,dict(ITEM,section="events",venue="Ақтау|Актау|Aktau"))
        self.assertEqual(row["endDate"],row["date"])
    def test_preview_does_not_modify(self):
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/"content.json"
            event=Path(folder)/"event.json"
            file.write_text(json.dumps(BASE))
            event.write_text(json.dumps({"inputs":dict(ITEM,publish="false")}))
            before=file.read_bytes()
            result=subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/"scripts/publish_content.py"),"--event",str(event),"--file",str(file)],check=True,capture_output=True)
            self.assertEqual(file.read_bytes(),before)
            self.assertIn(b"Preview valid",result.stdout)

if __name__ == "__main__":
    unittest.main()
