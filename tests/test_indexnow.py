import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "devtools"))
import indexnow


class IndexNowTests(unittest.TestCase):
    def test_only_pages_changed_since_the_date_are_sent(self):
        sitemap = (
            "<url><loc>https://deckyhub.com/</loc></url>\n"
            "<url><loc>https://deckyhub.com/old</loc><lastmod>2026-01-01</lastmod></url>\n"
            "<url><loc>https://deckyhub.com/new</loc><lastmod>2026-01-03</lastmod></url>\n"
        )
        self.assertEqual(indexnow.changed(sitemap, "2026-01-02"), ["https://deckyhub.com/new"])

    def test_the_key_file_holds_the_key(self):
        self.assertEqual((ROOT / "docs" / f"{indexnow.KEY}.txt").read_text(), indexnow.KEY)
