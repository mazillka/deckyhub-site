"""Downloads for the build, tried again when the server is only briefly unavailable (GitHub's raw files answer 503 at times)."""

import sys
import time
import urllib.request
from http.client import HTTPException
from urllib.error import HTTPError

WAITS = (2, 5, 15)  # seconds before each new try


def download(request: str | urllib.request.Request, timeout: int = 60) -> bytes:
    for wait in (*WAITS, None):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except (OSError, HTTPException) as error:
            # Any other HTTP error, such as a missing file, stays the same however often it's asked.
            temporary = not isinstance(error, HTTPError) or error.code == 429 or error.code >= 500
            if wait is None or not temporary:
                raise
            url = request if isinstance(request, str) else request.full_url
            print(f"{url}: {error}, trying again in {wait} s", file=sys.stderr)
            time.sleep(wait)
