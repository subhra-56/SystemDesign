from abc import ABC, abstractmethod

class UrlStore(ABC):
    @abstractmethod
    def get(self, code: str):
        pass

    @abstractmethod
    def save(self, long_url: str, code: str | None = None, ttl_seconds: int | None = None):
        pass

    @abstractmethod
    def exists(self, code: str):
        pass

    @abstractmethod
    def get_analytics(self, code: str) -> dict | None:
        pass


class UrlEncoder(ABC):
    @abstractmethod
    def encode(self, key: int) -> str:
        pass