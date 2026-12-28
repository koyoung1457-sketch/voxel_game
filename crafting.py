"""인벤토리의 2×2 제작 칸과 화로 제련."""
from __future__ import annotations

from items import ItemStack
from recipes import GRID_WIDTH, RECIPES, SMELTING, RecipeData, trim


GRID_SIZE = GRID_WIDTH ** 2


def smelt(inventory, index) -> bool:
    """선택한 칸의 원석과 보관 중인 석탄을 한 개씩 써서 주괴 한 개를 만든다."""
    ore = inventory[index]
    product = SMELTING.get(ore.kind)
    if product is None:
        return False
    fuel = min((stack for stack in inventory if stack.kind == "coal"),
               key=lambda stack: stack.count, default=None)
    if fuel is None:
        return False
    # 마지막 원석이나 석탄을 소모하면 해당 칸도 주괴를 받을 수 있다.
    if ore.count > 1 and fuel.count > 1 and not inventory.space_for(product):
        return False
    ore.consume()
    fuel.consume()
    return inventory.add(product)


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
