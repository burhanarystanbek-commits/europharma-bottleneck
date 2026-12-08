"""Polite HTTP helper for europharma.kz: retries, delay, on-disk cache."""
import hashlib
import os
import pathlib
import tempfile
import time

import requests

BASE = "https://europharma.kz"
# Short path on purpose: Windows refuses paths over 260 characters.
CACHE = pathlib.Path(os.environ.get("EP_CACHE", pathlib.Path(tempfile.gettempdir()) / "epcache"))
CACHE.mkdir(exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0 (student data-analytics project; low rate)"}


def city_url(city, path):
    """The city is chosen by subdomain (almaty., ast., shymkent., ...)."""
    return f"https://{city}.europharma.kz{path}"


def get(path, cookies=None, use_cache=True, delay=1.0, tries=6, cache_dir=None):
    # No shared session: the site stores the chosen city in a cookie,
    # so a reused session would silently keep the first city.
    url = path if path.startswith("http") else BASE + path
    key = hashlib.md5((url + repr(sorted((cookies or {}).items()))).encode()).hexdigest()
    d = CACHE / cache_dir if cache_dir else CACHE
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{key}.html"
    if use_cache and f.exists():
        return f.read_text(encoding="utf-8")
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, headers=HEADERS, cookies=cookies, timeout=60)
            if r.status_code == 200 and r.text:
                f.write_text(r.text, encoding="utf-8")
                time.sleep(delay)
                return r.text
            last = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            last = repr(e)
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"failed {url}: {last}")
