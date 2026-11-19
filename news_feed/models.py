from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass
class User:
    id: int
    name: str

@dataclass
class Post:
    id: int
    user_id: int
    content: Any
    ts: datetime