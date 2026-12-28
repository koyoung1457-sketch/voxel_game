"""아이템 공통 정보와 한 슬롯의 수량을 분리한다."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from blocks import BLOCKS


class ItemType(Enum):
    BLOCK = "block"
    MATERIAL = "material"
    TOOL = "tool"
    SPAWN_EGG = "spawn_egg"


@dataclass(frozen=True)
class ItemData:
    name: str
    icon: str
    category: ItemType
    max_stack: int = 64
    mob: str | None = None

    def __post_init__(self):
        if not isinstance(self.category, ItemType):
            raise ValueError(f"{self.name}의 아이템 분류를 확인하세요.")
        if type(self.max_stack) is not int or self.max_stack < 1:
            raise ValueError(f"{self.name}의 최대 수량은 양의 정수여야 합니다.")
        if (self.category is ItemType.SPAWN_EGG) != bool(self.mob):
            raise ValueError(f"{self.name}의 소환 대상 설정을 확인하세요.")


FOLLOWER_EGG = "follower_spawn_egg"

# 블록과 같은 ID로 아이템을 자동 등록한다. 그 외의 아이템만 별도로 적는다.
ITEMS = {
    kind: ItemData(block.name, block.icon, ItemType.BLOCK, block.max_stack)
    for kind, block in BLOCKS.items()
}

EXTRA_ITEMS = {
    "stick": ItemData("막대기", "textures/stick.png", ItemType.MATERIAL),
    "coal": ItemData("석탄", "textures/coal.png", ItemType.MATERIAL),
    "raw_iron": ItemData("철 원석", "textures/raw_iron.png", ItemType.MATERIAL),
    "iron_ingot": ItemData("철 주괴", "textures/iron_ingot.png", ItemType.MATERIAL),
    "raw_copper": ItemData("구리 원석", "textures/raw_copper.png", ItemType.MATERIAL),
    "copper_ingot": ItemData("구리 주괴", "textures/copper_ingot.png", ItemType.MATERIAL),
    "raw_gold": ItemData("금 원석", "textures/raw_gold.png", ItemType.MATERIAL),
    "gold_ingot": ItemData("금 주괴", "textures/gold_ingot.png", ItemType.MATERIAL),
    "crystal_shard": ItemData("수정 조각", "textures/crystal_shard.png", ItemType.MATERIAL),
    "crystal_chunk": ItemData("수정 덩어리", "textures/crystal_chunk.png", ItemType.MATERIAL),
    "life_core": ItemData("생명 코어", "textures/life_core.png", ItemType.MATERIAL),
    FOLLOWER_EGG: ItemData(
        "Follower 소환 알", "textures/follower_spawn_egg.png",
        ItemType.SPAWN_EGG, mob="follower",
    ),
}

for kind, item in EXTRA_ITEMS.items():
    if kind in BLOCKS or item.category is ItemType.BLOCK:
        raise ValueError(f"블록 아이템은 BLOCKS에서만 등록하세요. {kind}")
ITEMS.update(EXTRA_ITEMS)

for kind, block in BLOCKS.items():
    if block.drop is not None and block.drop not in ITEMS:
        raise ValueError(f"{kind}의 드롭 아이템 {block.drop}이 등록되지 않았습니다.")


@dataclass
class ItemStack:
    """한 슬롯에 든 아이템. 빈 슬롯은 항상 (None, 0)이다."""
    kind: str | None = None
    count: int = 0

    def __post_init__(self):
        if type(self.count) is not int:
            raise ValueError("아이템 수량은 정수여야 합니다.")
        if self.kind is None and self.count == 0:
            return
        if self.kind not in ITEMS or not 1 <= self.count <= ITEMS[self.kind].max_stack:
            raise ValueError(f"잘못된 아이템 또는 수량입니다. {self.kind}, {self.count}")

    @property
    def data(self) -> ItemData | None:
        return ITEMS[self.kind] if self.kind is not None else None

    def consume(self, count=1) -> bool:
        if type(count) is not int or count <= 0 or count > self.count:
            return False
        self.count -= count
        if self.count == 0:
            self.kind = None
        return True
