from base import KeyValueStore, EvictionPolicy
from eviction_policy_lru import EvictionPolicyLRU
from typing import Any
import threading

class InMemoryKeyValueStore(KeyValueStore):
    def __init__(self, capacity: int, eviction_policy: EvictionPolicy):
        if capacity <= 0:
            raise ValueError("Capacity must be greater than 0")
            
        self.capacity = capacity
        self.eviction_policy = eviction_policy
        self.storage: dict[str, Any] = {}

    def get(self, key: str) -> Any:
        if key not in self.storage:
            return None
        value = self.storage[key]
        self.eviction_policy.key_accessed(key)
        return value

    def put(self, key: str, value: Any):
        if key not in self.storage and len(self.storage) >= self.capacity:
            evicted_key = self.eviction_policy.evict()
            if evicted_key and evicted_key in self.storage:
                del self.storage[evicted_key]
        self.storage[key] = value
        self.eviction_policy.key_accessed(key)

    def delete(self, key: str) -> bool:
        if key not in self.storage:
            return False
        del self.storage[key]
        self.eviction_policy.key_deleted(key)
        return True


class ThreadSafeKeyValueStore(KeyValueStore):
    def __init__(self, store: KeyValueStore):
        self._store = store
        self._lock = threading.RLock() # Reentrant lock to prevent self-deadlocks

    def get(self, key: str) -> Any | None:
        with self._lock:
            return self._store.get(key)

    def put(self, key: str, value: Any) -> None:
        with self._lock:
            self._store.put(key, value)

    def delete(self, key: str) -> bool:
        with self._lock:
            return self._store.delete(key)


def main():
    print("=== In-Memory Key-Value Store with LRU Eviction ===")

    # 1. Create a Key-Value Store with a small capacity of 2!
    # Notice: We pass the LRU policy directly into the store! (Strategy Pattern)
    store = InMemoryKeyValueStore(
        capacity=2, eviction_policy=EvictionPolicyLRU()
    )

    # 2. Put two keys: A and B
    print("\n1. Inserting 'A' and 'B'...")
    store.put("A", 100)
    store.put("B", 200)

    # Both should be present
    print("Get 'A':", store.get("A"))  # Returns: 100
    print("Get 'B':", store.get("B"))  # Returns: 200

    # 3. Access 'A' again!
    # This makes 'A' the MOST recently used, and 'B' becomes the LEAST recently used!
    print("\n2. Accessing 'A' to make it Most Recently Used...")
    store.get("A")

    # 4. Insert key 'C'!
    # Capacity is 2, so the store is FULL!
    # Who should be evicted? 'B' (because 'A' was accessed more recently)!
    print("\n3. Inserting 'C' (Forces eviction of LRU key)...")
    store.put("C", 300)

    # 5. Verify who survived and who died!
    print("Get 'A':", store.get("A"))  # Returns: 100 (Survived!)
    print("Get 'B':", store.get("B"))  # Returns: None (Evicted! 404)
    print("Get 'C':", store.get("C"))  # Returns: 300 (Survived!)

    # 6. Test manual delete
    print("\n4. Deleting 'A' manually...")
    deleted = store.delete("A")
    print("Deleted 'A':", deleted)  # Returns: True
    print("Get 'A':", store.get("A"))  # Returns: None

    print("\n5. Testing Thread-Safety with Concurrent Threads...")
        
    # 1. Create the raw store and wrap it with thread safety
    raw_store = InMemoryKeyValueStore(capacity=50, eviction_policy=EvictionPolicyLRU())
    safe_store = ThreadSafeKeyValueStore(raw_store)

    # 2. Worker function that each thread will run
    def worker(thread_id: int):
        for i in range(10):
            key = f"key_{thread_id}_{i}"
            safe_store.put(key, i)
            safe_store.get(key)

    # 3. Spawn 10 threads running simultaneously!
    threads = []
    for t_id in range(10):
        t = threading.Thread(target=worker, args=(t_id,))
        threads.append(t)
        t.start()

    # 4. Wait for all threads to complete
    for t in threads:
        t.join()

    print("All 10 threads completed successfully with zero crashes!")


if __name__ == "__main__":
  main()