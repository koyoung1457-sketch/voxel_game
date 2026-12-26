"""인벤토리의 2×2 제작 칸. 결과 미리보기는 실제 아이템을 생성하거나 소비하지 않는다."""
from __future__ import annotations

from items import ItemStack
from recipes import GRID_WIDTH, RECIPES, RecipeData, trim


GRID_SIZE = GRID_WIDTH ** 2


class CraftingGrid:
    def __init__(self):
        # 왼쪽 위부터 행 순서로 0, 1 / 2, 3
        self.slots = [ItemStack() for _ in range(GRID_SIZE)]

    @property
    def pattern(self):
        kinds = [slot.kind for slot in self.slots]
        return trim([kinds[i:i + GRID_WIDTH] for i in range(0, GRID_SIZE, GRID_WIDTH)])

    @property
    def recipe(self) -> RecipeData | None:
        pattern = self.pattern
        return next((recipe for recipe in RECIPES.values() if recipe.matches(pattern)), None)

    @property
    def result(self) -> ItemStack | None:
        recipe = self.recipe
        return recipe.result if recipe else None

    def craft_into(self, inventory, bulk=False) -> int:
        """완성품을 모두 넣을 수 있는 횟수만큼 제작하고 실제 제작 횟수를 반환한다."""
        result = self.result
        if result is None:
            return 0
        ingredients = [slot for slot in self.slots if slot.kind]
        batches = min(slot.count for slot in ingredients) if bulk else 1
        batches = min(batches, inventory.space_for(result.kind) // result.count)
        if not batches or not inventory.add(result.kind, batches * result.count):
            return 0
        for slot in ingredients:
            slot.consume(batches)
        return batches
