from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass
class Node:
    key: str
    value: Any
    prev: Node | None = None
    next: Node | None = None

@dataclass
class LFUNode:
    key: str
    value: Any
    freq: int = 1
    prev: Node | None = None
    next: Node | None = None