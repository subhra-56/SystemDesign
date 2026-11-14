import time
import threading
from typing import Any
from base import UrlStore

class InMemUrlStore(UrlStore):
    def __init__(self):
        self.store : dict[str, Any] = {}
        self.lock = threading.Lock()

    def get(self, code: str) -> str:
        with self.lock:
            if code in self.store:
                if self.store[code]["expires_at"] and time.time() > self.store[code]["expires_at"]:
                    return None
                else:
                    self.store[code]["clicks"] += 1
                    return self.store[code]["long_url"]
            return None

    def exists(self, code: str) -> bool:
        with self.lock:
            return code in self.store


    def save(self, long_url: str, code: str | None = None, ttl_seconds: int | None = None) -> str | None:
        with self.lock:
            now = time.time()
            self.store[code] = {
                "long_url": long_url,
                "code": code,
                "created_at": now,
                "expires_at": now + ttl_seconds if ttl_seconds else None,
                "clicks": 0
            }
            return "Saved"

    def get_analytics(self, code: str) -> dict | None:
        with self.lock:
            if code in self.store:
                item = self.store[code]
                return {
                    "total_clicks": item["clicks"],
                    "long_url": item["long_url"],
                    "created_at": item["created_at"],
                    "expires_at": item["expires_at"]
                }
            return None
