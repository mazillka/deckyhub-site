import io
import sys
import unittest
from http.client import IncompleteRead
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "devtools"))
from download import WAITS, download  # noqa: E402

URL = "https://example.com/plugins.json"


def http_error(code: int) -> HTTPError:
    return HTTPError(URL, code, "refused", {}, io.BytesIO())


class DownloadTest(unittest.TestCase):
    def run_with(self, replies):
        with (
            mock.patch("urllib.request.urlopen", side_effect=replies) as urlopen,
            mock.patch("time.sleep") as sleep,
            mock.patch("sys.stderr", io.StringIO()),
        ):
            try:
                return download(URL), urlopen.call_count, sleep.call_count
            except HTTPError as error:
                return error.code, urlopen.call_count, sleep.call_count

    def test_a_brief_failure_is_tried_again(self):
        for failure in (http_error(503), http_error(429), URLError("reset"), TimeoutError(), IncompleteRead(b"")):
            with self.subTest(failure=failure):
                self.assertEqual(self.run_with([failure, io.BytesIO(b"data")]), (b"data", 2, 1))

    def test_a_missing_file_fails_at_once(self):
        self.assertEqual(self.run_with([http_error(404), io.BytesIO(b"data")]), (404, 1, 0))

    def test_a_lasting_failure_still_fails(self):
        tries = len(WAITS) + 1
        self.assertEqual(self.run_with([http_error(503) for _ in range(tries)]), (503, tries, tries - 1))
