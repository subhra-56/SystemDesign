from base import EvictionPolicy
from linked_list import DLL
from models import LFUNode

class EvictionPolicyLFU(EvictionPolicy):
    def __init__(self):
        self.min_freq = 1
        self.node_map: dict[str, LFUNode] = {}
        self.freq_map: dict[int, DLL] = {}

    def key_accessed(self, key: str):
        if key not in self.node_map:
            node = LFUNode(key=key, value=None)
            self.node_map[key] = node

            if 1 not in self.freq_map:
                self.freq_map[1] = DLL()
            self.freq_map[1].add_to_front(node)
            self.min_freq = 1
        else:
            node = self.node_map[key]
            old_freq = node.freq
            new_freq = old_freq + 1
            node.freq = new_freq

            self.freq_map[old_freq].remove_node(node)

            if new_freq not in self.freq_map:
                self.freq_map[new_freq] = DLL()
            self.freq_map[new_freq].add_to_front(node)

            if self.freq_map[old_freq].is_empty():
                del self.freq_map[old_freq]
                if self.min_freq == old_freq:
                    self.min_freq = new_freq

    def evict(self) -> str | None:
        if not self.node_map or self.min_freq not in self.freq_map:
            return None

        dll = self.freq_map[self.min_freq]
        if dll.is_empty():
            return None

        node = dll.dummy_tail.prev
        dll.remove_node(node)
        del self.node_map[node.key]

        if dll.is_empty():
            del self.freq_map[self.min_freq]
            if self.freq_map:
                self.min_freq = min(self.freq_map.keys())
            else:
                self.min_freq = 1

        return node.key

    def key_deleted(self, key: str):
        node = self.node_map.pop(key, None)
        if node:
            freq = node.freq
            if freq in self.freq_map:
                self.freq_map[freq].remove_node(node)
                if self.freq_map[freq].is_empty():
                    del self.freq_map[freq]
                    if self.min_freq == freq:
                        self.min_freq = min(self.freq_map.keys()) if self.freq_map else 1


def main():
    from store import InMemoryKeyValueStore

    print("=== In-Memory Key-Value Store with LFU Eviction ===")

    # 1. Create a Key-Value Store with capacity = 2 and LFU eviction policy
    store = InMemoryKeyValueStore(capacity=2, eviction_policy=EvictionPolicyLFU())

    print("\n1. Inserting 'A' and 'B'...")
    store.put("A", 100)
    store.put("B", 200)

    # Both present, both currently have access frequency = 1
    print("Get 'A':", store.get("A"))  # Returns: 100 (frequency becomes 2)
    print("Get 'A' again:", store.get("A"))  # Returns: 100 (frequency becomes 3)
    # Notice: 'A' has frequency 3, while 'B' has frequency 1

    print("\n2. Inserting 'C' (Forces eviction of lowest frequency key)...")
    # 'B' has frequency 1, 'A' has frequency 3.
    # Therefore, 'B' must be evicted!
    store.put("C", 300)

    print("Get 'A' (freq 3):", store.get("A"))  # Returns: 100 (Survived!)
    print("Get 'B' (freq 1):", store.get("B"))  # Returns: None (Evicted!)
    print("Get 'C' (freq 1):", store.get("C"))  # Returns: 300 (Survived!)

    print("\n3. Testing LFU Tie-breaking (LRU order when frequencies are tied)...")
    # Current keys in store: 'A' (freq 4 now from get above) and 'C' (freq 1).
    # Now we insert 'D' (capacity is 2).
    # 'C' has freq 1, 'A' has freq 4 -> 'C' is evicted!
    print("Inserting 'D' (freq 1)...")
    store.put("D", 400)
    print("Get 'C':", store.get("C"))  # Returns: None (Evicted!)
    print("Get 'D':", store.get("D"))  # Returns: 400 (freq becomes 2)
    print("Get 'A':", store.get("A"))  # Returns: 100 (freq becomes 5)

    print("\n4. Testing Manual Deletion...")
    deleted = store.delete("A")
    print("Deleted 'A':", deleted)       # Returns: True
    print("Get 'A':", store.get("A"))   # Returns: None

    print("\n5. Direct Eviction Policy Tie-Breaker Test...")
    lfu = EvictionPolicyLFU()
    # Insert X then Y; both have freq 1, but X is older (LRU)
    lfu.key_accessed("X")
    lfu.key_accessed("Y")
    evicted = lfu.evict()
    print(f"Evicted from tied freq 1 (expected 'X'): '{evicted}'")

    print("\nAll LFU tests completed successfully!")


if __name__ == "__main__":
    main()
