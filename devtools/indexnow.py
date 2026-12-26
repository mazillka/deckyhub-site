#!/usr/bin/env python3
"""Tells IndexNow (Bing, Yandex, Seznam, Naver and others; not Google) which pages changed, after a deploy.

Sends the sitemap's pages whose lastmod is yesterday or today. The key is public by design: docs/<key>.txt
proves the sender owns the site.
"""

import json
import re
import sys
import time
import urllib.request

HOST = "deckyhub.com"
KEY = "6afb86f4b5c1e45937e014ec5512e52a"


def changed(sitemap: str, since: str) -> list[str]:
    """The URLs whose lastmod (YYYY-MM-DD) is `since` or later; a page without one is never sent."""
    pages = re.findall(r"<url><loc>([^<]+)</loc><lastmod>([^<]+)</lastmod></url>", sitemap)
    return [url for url, date in pages if date >= since]


def main() -> None:
    now = time.time()
    # The query string gets past the copy of the sitemap cached from before this deploy. The name is needed:
    # Cloudflare answers 403 (error 1010) to Python's own.
    sitemap = urllib.request.Request(f"https://{HOST}/sitemap.xml?{int(now)}", headers={"User-Agent": "deckyhub-site"})
    with urllib.request.urlopen(sitemap, timeout=60) as response:
        urls = changed(response.read().decode("utf-8"), time.strftime("%Y-%m-%d", time.gmtime(now - 86400)))
    if not urls:
        print("No page changed since yesterday.")
        return
    body = json.dumps({"host": HOST, "key": KEY, "urlList": urls[:10000]}).encode("utf-8")
    request = urllib.request.Request(
        "https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        print(f"Sent {len(urls[:10000])} changed pages to IndexNow: HTTP {response.status}")


if __name__ == "__main__":
    sys.exit(main())
