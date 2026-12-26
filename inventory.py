"""플레이어 핫바와 향후 보관함에서 공유할 수량 관리."""
from items import ITEMS, ItemStack


HOTBAR_SIZE = 9


class Inventory:
    def __init__(self, size=HOTBAR_SIZE):
        if type(size) is not int or size <= 0:
            raise ValueError("슬롯 수는 양의 정수여야 합니다.")
        self.slots = [ItemStack() for _ in range(size)]

    def __len__(self):
        return len(self.slots)

    def __getitem__(self, index):
        return self.slots[index]

    def clear(self):
        self.slots = [ItemStack() for _ in self.slots]

    def count(self, kind):
        return sum(slot.count for slot in self.slots if slot.kind == kind)

    def has(self, kind, count=1):
        return type(count) is int and count > 0 and self.count(kind) >= count

    def add(self, kind, count=1) -> bool:
        """기존 묶음부터 채운다. 전부 넣을 공간이 없으면 변경하지 않는다."""
        if kind not in ITEMS or type(count) is not int or count <= 0:
            return False
        limit = ITEMS[kind].max_stack
        partial = [s for s in self.slots if s.kind == kind and s.count < limit]
        empty = [s for s in self.slots if s.kind is None]
        if sum(limit - s.count for s in partial) + len(empty) * limit < count:
            return False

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
