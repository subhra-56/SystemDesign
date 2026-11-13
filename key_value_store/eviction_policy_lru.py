from base import EvictionPolicy
from linked_list import DLL
from models import Node

class EvictionPolicyLRU(EvictionPolicy):
    def __init__(self):
        self.ll = DLL()
        self.node_map = {}

    def key_accessed(self, key: str):
        if key not in self.node_map:
            node = Node(key, None)
            self.node_map[key] = node
        else:
            node = self.node_map[key]
            self.ll.remove_node(node)
        self.ll.add_to_front(node)

    def evict(self):
        if self.ll.dummy_head.next == self.ll.dummy_tail:
            return
        node = self.ll.dummy_tail.prev
        self.ll.remove_node(node)
        del self.node_map[node.key]
        return node.key

    def key_deleted(self, key: str):
        node = self.node_map.pop(key, None)
        if node:
            self.ll.remove_node(node)

