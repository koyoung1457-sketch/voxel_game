"""2×2 제작법 등록부. 새 제작법은 아래 RECIPES에 한 항목만 추가한다."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Sequence

from items import ITEMS, ItemStack


GRID_WIDTH = 2


@dataclass(frozen=True)
class IngredientGroup:
    """같은 칸에 쓸 수 있는 재료들. 각 칸에서 독립적으로 하나를 고른다."""
    name: str
    kinds: tuple[str, ...]

    def __post_init__(self):
        if (not isinstance(self.kinds, (tuple, list)) or not self.kinds
                or any(not isinstance(kind, str) or kind not in ITEMS for kind in self.kinds)):
            raise ValueError(f"{self.name} 재료 그룹에 등록된 아이템 ID를 확인하세요. {self.kinds}")
        object.__setattr__(self, "kinds", tuple(self.kinds))


def choices(cell):
    return cell.kinds if isinstance(cell, IngredientGroup) else (cell,)


def trim(pattern):
    """빈 테두리만 잘라낸다. 내부의 빈칸과 좌우·상하 방향은 유지한다."""
    occupied = [(x, y) for y, row in enumerate(pattern) for x, cell in enumerate(row) if cell is not None]
    if not occupied:
        return ()
    xs, ys = zip(*occupied)
    return tuple(tuple(row[min(xs):max(xs) + 1]) for row in pattern[min(ys):max(ys) + 1])


@dataclass(frozen=True)
class RecipeData:
    pattern: Sequence[Sequence[str | IngredientGroup | None]]
    output: str
    count: int = 1

    def __post_init__(self):
        if not isinstance(self.output, str) or self.output not in ITEMS:
            raise ValueError(f"등록되지 않은 제작 결과입니다. {self.output}")
        if type(self.count) is not int or not 1 <= self.count <= ITEMS[self.output].max_stack:
            raise ValueError(f"{self.output} 제작 수량은 1개부터 한 묶음까지 가능합니다.")
        if (not isinstance(self.pattern, (tuple, list)) or not 1 <= len(self.pattern) <= GRID_WIDTH
                or any(not isinstance(row, (list, tuple)) or not 1 <= len(row) <= GRID_WIDTH
                       or len(row) != len(self.pattern[0]) for row in self.pattern)):
            raise ValueError(f"{self.output} 제작법은 가로와 세로가 각각 1~2칸인 직사각형이어야 합니다.")
        pattern = trim(self.pattern)
        if not pattern:
            raise ValueError(f"{self.output} 제작법에 재료가 없습니다.")
        for row in pattern:
            for cell in row:
                if cell is not None and not isinstance(cell, IngredientGroup):
                    if not isinstance(cell, str) or cell not in ITEMS:
                        raise ValueError(f"{self.output} 제작법의 재료 ID를 확인하세요. {cell}")
        object.__setattr__(self, "pattern", pattern)

    @property
    def result(self):
        return ItemStack(self.output, self.count)

    def matches(self, pattern):
        if len(pattern) != len(self.pattern) or len(pattern[0]) != len(self.pattern[0]):
            return False
        # 등록할 때는 두 제작법의 재료 그룹이 겹치는지도 같은 규칙으로 검사한다.
        return all(
            not set(choices(required)).isdisjoint(choices(actual))
            for row, inputs in zip(self.pattern, pattern)
            for required, actual in zip(row, inputs)
        )


def validate_recipes(recipes):
    for (key, recipe), (other_key, other) in combinations(recipes.items(), 2):
        if recipe.matches(other.pattern):
            raise ValueError(f"같은 배치로 만들 수 있는 제작법이 겹칩니다. {key}, {other_key}")


# 재료 그룹은 여러 제작법에서 함께 쓸 수 있다.
PLANKS = IngredientGroup("판자", ("oak_planks", "birch_planks", "pine_planks"))

# 딕셔너리에 적은 순서대로 인벤토리의 제작법 목록에 표시한다.
RECIPES = {
    "oak_planks": RecipeData([["oak_log"]], "oak_planks", 4),
    "stick": RecipeData([[PLANKS], [PLANKS]], "stick", 4),
    "birch_planks": RecipeData([["birch_log"]], "birch_planks", 4),
    "pine_planks": RecipeData([["pine_log"]], "pine_planks", 4),
    "crafting_table": RecipeData([[PLANKS, PLANKS], [PLANKS, PLANKS]], "crafting_table"),
    "furnace": RecipeData([["stone", "stone"], ["stone", "coal"]], "furnace"),
    "crystal_chunk": RecipeData(
        [["crystal_shard", "crystal_shard"], ["crystal_shard", "crystal_shard"]],
        "crystal_chunk",
    ),
    "life_core": RecipeData(
        [["crystal_chunk", "crystal_chunk"], ["crystal_chunk", "crystal_chunk"]],
        "life_core",
    ),
}

validate_recipes(RECIPES)

# 화로에서 원석 한 개와 석탄 한 개로 주괴 한 개를 만든다.
SMELTING = {
    "raw_iron": "iron_ingot",
    "raw_copper": "copper_ingot",
    "raw_gold": "gold_ingot",
}

for ore, ingot in SMELTING.items():
    if ore not in ITEMS or ingot not in ITEMS or ore == "coal":
        raise ValueError(f"화로 재료와 결과 ID를 확인하세요. {ore}, {ingot}")
