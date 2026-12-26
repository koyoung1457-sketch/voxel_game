"""핫바와 가방은 일반 저장 공간이며, 제작 재료는 별도 칸에 둔다."""
from crafting import CraftingGrid
from items import ITEMS, ItemStack


HOTBAR_SIZE = 9
BAG_ROWS = 3
PLAYER_SLOTS = HOTBAR_SIZE * (1 + BAG_ROWS)


class Inventory:
    def __init__(self, size=HOTBAR_SIZE):
        if type(size) is not int or size <= 0:
            raise ValueError("슬롯 수는 양의 정수여야 합니다.")
        self.slots = [ItemStack() for _ in range(size)]
        self.crafting = CraftingGrid()

    def __len__(self):
        return len(self.slots)

    def __getitem__(self, index):
        return self.slots[index]

    def slot(self, index):
        """UI의 슬롯 번호로 찾는다. 일반 수량 계산과 자동 줍기에는 제작 칸을 제외한다."""
        if index < len(self):
            return self.slots[index]
        return self.crafting.slots[index - len(self)]

    def clear(self):
        self.slots = [ItemStack() for _ in self.slots]
        self.crafting = CraftingGrid()

    def swap(self, a, b):
        src, dst = self.slot(a), self.slot(b)
        src.kind, dst.kind = dst.kind, src.kind
        src.count, dst.count = dst.count, src.count

    def move(self, source, target, count):
        """같은 종류 또는 빈칸에 넣을 수 있는 만큼 옮기고 실제 이동량을 반환한다."""
        src, dst = self.slot(source), self.slot(target)
        if source == target or not src.kind or dst.kind not in (None, src.kind):
            return 0
        if type(count) is not int or count <= 0:
            return 0
        moved = min(count, src.count, src.data.max_stack - dst.count)
        if moved:
            dst.kind = src.kind
            dst.count += moved
            src.consume(moved)
        return moved

    def quick_move(self, source):
        """제작 칸은 저장 공간으로, 핫바와 가방은 서로 반대편으로 옮긴다."""
        if source >= len(self):
            targets = range(len(self))
        elif source < HOTBAR_SIZE:
            targets = range(HOTBAR_SIZE, len(self))
        else:
            targets = range(HOTBAR_SIZE)
        stack = self.slot(source)
        for kind in (stack.kind, None):
            for target in targets:
                if not stack.kind:
                    return
                if self[target].kind == kind:
                    self.move(source, target, stack.count)

    def return_materials(self):
        """공간이 부족하면 남은 재료는 같은 플레이어의 제작 칸에 보관한다."""
        for i, stack in enumerate(self.crafting.slots):
            if stack.kind:
                self.quick_move(len(self) + i)

    def count(self, kind):
        return sum(slot.count for slot in self.slots if slot.kind == kind)

    def has(self, kind, count=1):
        return type(count) is int and count > 0 and self.count(kind) >= count

    def space_for(self, kind):
        limit = ITEMS[kind].max_stack
        return sum(limit - slot.count for slot in self.slots if slot.kind in (None, kind))

    def add(self, kind, count=1) -> bool:
        """기존 묶음부터 채운다. 전부 넣을 공간이 없으면 변경하지 않는다."""
        if kind not in ITEMS or type(count) is not int or count <= 0:
            return False
        if self.space_for(kind) < count:
            return False
        limit = ITEMS[kind].max_stack
        partial = [s for s in self.slots if s.kind == kind and s.count < limit]
        empty = [s for s in self.slots if s.kind is None]

        for slot in partial + empty:
            amount = min(count, limit - slot.count)
            slot.kind = kind
            slot.count += amount
            count -= amount
            if count == 0:
                break
        return True

    def remove(self, kind, count=1) -> bool:
        """여러 슬롯에서 재료를 차감한다. 부족하면 수량을 유지한다."""
        if not self.has(kind, count):
            return False
        for slot in self.slots:
            if slot.kind == kind:
                amount = min(count, slot.count)
                slot.consume(amount)
                count -= amount
                if count == 0:
                    break
        return True


class InventoryCursor:
    """실제로 놓은 수량만 차감한다. 창을 닫으면 아직 든 수량은 원래 칸에 남는다."""

    def __init__(self, inventory):
        self.inventory = inventory
        self.source = None
        self.amount = 0

    def cancel(self):
        self.source = None
        self.amount = 0

    def visible_count(self, index):
        count = self.inventory.slot(index).count
        return count - self.amount if self.source == index else count

    def pick_up(self, index, half=False):
        count = self.inventory.slot(index).count
        if self.source is None and count:
            self.source = index
            self.amount = (count + 1) // 2 if half else count

    def place(self, target, one=False):
        if self.source is None:
            return
        src, dst = self.inventory.slot(self.source), self.inventory.slot(target)
        if self.source == target:
            self.amount -= 1 if one else self.amount
        elif dst.kind in (None, src.kind):
            self.amount -= self.inventory.move(self.source, target, 1 if one else self.amount)
        elif not one and self.amount == src.count:
            # 원래 칸에 남아 있는 다른 수량을 덮어쓰지 않도록 전체 묶음만 교환한다.
            self.inventory.swap(self.source, target)
            self.amount = 0
        if not self.amount:
            self.cancel()
