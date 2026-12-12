import time

import requests

from .config import UA


class FetchError(RuntimeError):
    def __init__(self, url, status):
        super().__init__(f"fetch failed: {url} (status {status})")
        self.url, self.status = url, status


def get(url: str, session=None, retries: int = 3, backoff: float = 2.0) -> bytes | None:
    """Bytes of url; None on HTTP 404 (no file that day). Other failures retry, then raise."""
    s = session or requests.Session()
    status = None
    for i in range(retries):
        try:
            r = s.get(url, headers={"User-Agent": UA}, timeout=60)
            status = r.status_code
            if status == 404:
                return None
            if status == 200:
                return r.content
            if status < 500:  # 403, 429 etc.: not a missing file, don't retry blindly
                break
        except requests.RequestException:
            status = "network error"
        time.sleep(backoff * (i + 1))
    raise FetchError(url, status)
