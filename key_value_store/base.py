from abc import ABC, abstractmethod
from typing import Any

class KeyValueStore(ABC):
    @abstractmethod
    def get(self, key: str) -> Any | None:
        pass
    
    @abstractmethod
    def put(self, key: str, value: Any) -> None:
        pass

    @abstractmethod
    def delete(self, key: str) -> bool:
        pass

class EvictionPolicy(ABC):
    @abstractmethod
    def key_accessed(self, key: str) -> None:
        pass
    
    @abstractmethod
    def evict(self) -> str | None:
        pass

    @abstractmethod
    def key_deleted(self, key: str) -> None:
        pass