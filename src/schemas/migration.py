from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


ChangeCategory = Literal["param_replace", "logic_replace", "block_insert", "block_remove"]
ChangeStatus = Literal["pending", "approved", "rejected", "applied", "failed"]


@dataclass
class ChangeItem:
    id: str
    category: ChangeCategory
    location: dict
    original: str
    replacement: str
    reason: str
    feature_source: str
    status: ChangeStatus = "pending"

    def to_dict(self) -> dict:
        return self.__dict__.copy()


@dataclass
class MigrationPlan:
    target_file: str
    summary: str
    items: list[ChangeItem] = field(default_factory=list)
    requires_approval: bool = True

    def approved_items(self) -> list[ChangeItem]:
        return [item for item in self.items if item.status == "approved"]

    def to_dict(self) -> dict:
        return {
            "target_file": self.target_file,
            "summary": self.summary,
            "requires_approval": self.requires_approval,
            "items": [item.to_dict() for item in self.items],
        }
