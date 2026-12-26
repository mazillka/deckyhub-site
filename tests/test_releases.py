import ast
import io
import json
import os
import sys
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "devtools"))
from download import download  # noqa: E402

SOURCE = (Path(__file__).resolve().parent.parent / "devtools" / "build-site.py").read_text(encoding="utf-8")


class FetchReleasesTest(unittest.TestCase):
    def test_reads_every_page(self):
        # build-site.py builds the site on import, so only this function is loaded.
        node = next(n for n in ast.parse(SOURCE).body if getattr(n, "name", "") == "fetch_releases")
        names = {
            "download": download,
            "json": json,
            "os": os,
            "sys": sys,
            "urllib": urllib,
            "RELEASES_URL": "https://x/releases?per_page=100",
        }
        exec(compile(ast.Module([node], []), "build-site.py", "exec"), names)
        pages = [[{}] * 100, [{}] * 13]
        replies = [io.BytesIO(json.dumps(page).encode()) for page in pages]
        with mock.patch.object(urllib.request, "urlopen", side_effect=replies):
            self.assertEqual(len(names["fetch_releases"]()), 113)
