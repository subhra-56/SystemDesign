from __future__ import annotations
from models import Node

class DLL:
    def __init__(self):
        self.dummy_head = Node("dummy_head", None)
        self.dummy_tail = Node("dumm_tail", None)

        self.dummy_head.next = self.dummy_tail
        self.dummy_tail.prev = self.dummy_head

    def add_to_front(self, node: Node):
        next_node = self.dummy_head.next

        self.dummy_head.next = node
        node.prev = self.dummy_head

        node.next = next_node
        next_node.prev = node 

    def remove_node(self, node: Node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def is_empty(self) -> bool:
        return self.dummy_head.next == self.dummy_tail



