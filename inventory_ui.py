"""E키 인벤토리. 좌표 판정과 그리기에 같은 슬롯 사각형을 사용한다."""
from collections import Counter

import pygame

import texture
from crafting import GRID_SIZE
from inventory import BAG_ROWS, HOTBAR_SIZE, PLAYER_SLOTS, InventoryCursor
from items import ITEMS, ItemType
from recipes import RECIPES, IngredientGroup, choices


INK = (15, 27, 45)
PANEL = (25, 43, 65)
BORDER = (66, 96, 124)
TEXT = (242, 248, 255)
MUTED = (167, 194, 216)
GOLD = (255, 210, 79)
MINT = (103, 233, 192)
RED = (253, 121, 105)
CRAFT_HEIGHT = 238
RECIPES_PER_PAGE = 2
TYPES = {
    ItemType.BLOCK: "블록", ItemType.SPAWN_EGG: "소환 알",
    ItemType.MATERIAL: "재료", ItemType.TOOL: "도구",
}


def _backpack():
    icon = pygame.Surface((48, 48), pygame.SRCALPHA)
    pattern = (
        "....####....",
        "...#....#...",
        "..########..",
        ".#++++++++#.",
        ".#@oooooo@#.",
        ".#oo####oo#.",
        "##oo++++oo##",
        "#o########o#",
        "#o#++++++#o#",
        "#o#oo@@oo#o#",
        ".##oooooo##.",
        "..########..",
    )
    colors = {"#": (145, 78, 37), "+": GOLD, "o": (234, 151, 50), "@": (255, 246, 181)}
    for y, row in enumerate(pattern):
        for x, pixel in enumerate(row):
            if pixel in colors:
                icon.fill(colors[pixel], (x * 4, y * 4, 4, 4))
    return icon


class InventoryPanel:
    def __init__(self, size, font_path):
        bold = pygame.font.match_font("malgungothic", bold=True) or font_path
        self.title = pygame.font.Font(bold, 30)
        self.label = pygame.font.Font(bold, 20)
        self.small = pygame.font.Font(font_path, 17)
        self.number = pygame.font.Font(pygame.font.match_font("consolas", bold=True), 21)
        self.icon = _backpack()
        self.icons = {}
        self.box = pygame.Rect(0, 0, 830, 636 + CRAFT_HEIGHT)
        self.box.center = size[0] // 2, size[1] // 2
        x, y = self.box.topleft
        self.close = pygame.Rect(self.box.right - 136, y + 23, 104, 42)
        self.slots = []
        for row in range(BAG_ROWS + 1):
            top = y + CRAFT_HEIGHT + (446 if row == 0 else 138 + (row - 1) * 86)
            for column in range(HOTBAR_SIZE):
                self.slots.append(pygame.Rect(x + 32 + column * 86, top, 78, 78))
        for i in range(GRID_SIZE):
            self.slots.append(pygame.Rect(x + 32 + (i % 2) * 86, y + 138 + (i // 2) * 86, 78, 78))
        # 결과는 미리보기 겸 버튼이다. 이동이나 버리기 대상으로 취급하지 않는다.
        self.output = pygame.Rect(x + 282, y + 174, 92, 92)
        self.prev_page = pygame.Rect(x + 664, y + 94, 36, 34)
        self.next_page = pygame.Rect(x + 762, y + 94, 36, 34)
        self.recipe_page = 0
        self.last_recipe = None
        self.notice = ""
        self.notice_until = 0
        self.cursor = None
        self.drag_button = None

    def open(self, inventory):
        self.cursor = InventoryCursor(inventory)
        self.drag_button = None
        self.notice_until = 0
        self.recipe_page = 0
        self.last_recipe = None

    def hide(self):
        if self.cursor is not None:
            self.cursor.cancel()
            self.cursor.inventory.return_materials()
        self.cursor = None
        self.drag_button = None

    @property
    def active_recipe(self):
        # 제작 칸에서 손으로 든 재료는 놓을 곳이 정해질 때까지 소비하지 않는다.
        if self.cursor.source is not None and self.cursor.source >= PLAYER_SLOTS:
            return None
        return self.cursor.inventory.crafting.recipe

    @property
    def craft_result(self):
        recipe = self.active_recipe
        return recipe.result if recipe else None

    @property
    def page_count(self):
        return max(1, (len(RECIPES) + RECIPES_PER_PAGE - 1) // RECIPES_PER_PAGE)

    def slot_at(self, pos):
        return next((i for i, rect in enumerate(self.slots) if rect.collidepoint(pos)), None)

    def mouse_event(self, event):
        """클릭-클릭과 드래그를 모두 지원하되 한 동작을 두 번 처리하지 않는다."""
        index = self.slot_at(event.pos)
        cursor = self.cursor
        if event.type == pygame.MOUSEBUTTONUP:
            if self.drag_button == event.button:
                if index is None:
                    cursor.cancel()
                elif cursor.source != index:
                    cursor.place(index)
                self.drag_button = None
            return
        self.drag_button = None
        if event.button == 1 and self.prev_page.collidepoint(event.pos):
            self.recipe_page = (self.recipe_page - 1) % self.page_count
        elif event.button == 1 and self.next_page.collidepoint(event.pos):
            self.recipe_page = (self.recipe_page + 1) % self.page_count
        elif self.output.collidepoint(event.pos):
            result = self.craft_result
            if event.button == 1 and result is not None:
                cursor.cancel()
                bulk = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
                batches = cursor.inventory.crafting.craft_into(cursor.inventory, bulk)
                if batches:
                    self.notice = f"{result.data.name} {result.count * batches}개 제작 완료"
                    self.notice_until = pygame.time.get_ticks() + 1600
        elif index is None:
            cursor.cancel()
        elif cursor.source is not None:
            cursor.place(index, one=event.button == 3)
        elif event.button == 1 and pygame.key.get_mods() & pygame.KMOD_SHIFT:
            cursor.inventory.quick_move(index)
        else:
            cursor.pick_up(index, half=event.button == 3)
            if cursor.source is not None:
                self.drag_button = event.button

    @staticmethod
    def _text(screen, font, text, color, pos, anchor="midleft"):
        label = font.render(text, True, color)
        screen.blit(label, label.get_rect(**{anchor: pos}))

    def _icon(self, screen, kind, center, size):
        key = kind, size
        if key not in self.icons:
            self.icons[key] = pygame.transform.scale(texture.get_item_texture(kind), (size, size))
        icon = self.icons[key]
        screen.blit(icon, icon.get_rect(center=center))

    def _stack(self, screen, kind, count, center):
        self._icon(screen, kind, center, 52)
        if count > 1:
            pos = center[0] + 32, center[1] + 24
            label = self.number.render(str(count), True, TEXT)
            rect = label.get_rect(midright=pos)
            pygame.draw.rect(screen, INK, rect.inflate(6, 0), border_radius=4)
            screen.blit(label, rect)

    def _slot(self, screen, index, selected, hovered):
        rect = self.slots[index]
        cursor = self.cursor
        stack = cursor.inventory.slot(index)
        rim, fill = BORDER, (15, 29, 47)
        if index == selected:
            rim, fill = GOLD, (69, 60, 42)
        if index == cursor.source:
            rim, fill = MINT, (25, 67, 73)
        if index == hovered:
            rim, fill = MINT, (34, 85, 88)
            if cursor.source is not None and index != cursor.source:
                src = cursor.inventory.slot(cursor.source)
                if ((stack.kind == src.kind and stack.count == stack.data.max_stack) or
                        (stack.kind not in (src.kind, None) and cursor.amount < src.count)):
                    rim, fill = RED, (80, 47, 61)
        edge = 6 if index in (selected, hovered, cursor.source) else 3
        pygame.draw.rect(screen, rim, rect, border_radius=7)
        pygame.draw.rect(screen, fill, rect.inflate(-edge, -edge), border_radius=6)
        count = cursor.visible_count(index)
        if count:
            self._stack(screen, stack.kind, count, rect.center)
        if index < HOTBAR_SIZE:
            tag = pygame.Rect(rect.left + 4, rect.top + 4, 21, 21)
            pygame.draw.rect(screen, GOLD if index == selected else PANEL, tag, border_radius=4)
            self._text(screen, self.small, str(index + 1), INK if index == selected else MUTED, tag.center, "center")

    @staticmethod
    def _arrow(screen, center, color, scale):
        x, y = center
        for dy in range(-3, 4):
            start = -4 if abs(dy) <= 1 else 1
            width = 5 - abs(dy) - start
            screen.fill(color, (x + start * scale, y + dy * scale, width * scale, scale))

    def _hints(self, screen, left, top, width, hints):
        lengths = [self.small.size(k)[0] + self.small.size(s)[0] + 28 for k, s in hints]
        gap = (width - sum(lengths)) // (len(lengths) - 1)
        for (key, action), length in zip(hints, lengths):
            badge = pygame.Rect(left, top, self.small.size(key)[0] + 18, 34)
            pygame.draw.rect(screen, INK, badge, border_radius=5)
            self._text(screen, self.small, key, MINT, badge.center, "center")
            self._text(screen, self.small, action, TEXT, (badge.right + 10, badge.centery))
            left += length + gap

    def _short_name(self, name, width):
        if self.small.size(name)[0] <= width:
            return name
        while name and self.small.size(name + "…")[0] > width:
            name = name[:-1]
        return name + "…"

    def _recipe_row(self, screen, top, recipe, active):
        row = pygame.Rect(self.box.x + 430, top, 368, 58)
        pygame.draw.rect(screen, (25, 67, 73) if active else INK, row, border_radius=7)
        if active:
            pygame.draw.rect(screen, MINT, row, 2, border_radius=7)
        x, y = row.left, row.centery
        pattern = recipe.pattern
        preview = self.cursor.inventory.crafting.pattern if active else pattern
        rows, cols = len(pattern), len(pattern[0])
        names = []
        for j, line in enumerate(pattern):
            for i, cell in enumerate(line):
                if cell is None:
                    continue
                names.append(cell.name if isinstance(cell, IngredientGroup) else ITEMS[cell].name)
                center = x + 31 + (2*i - cols + 1)*11, y + (2*j - rows + 1)*11
                self._icon(screen, choices(preview[j][i])[0], center, 34 if rows == cols == 1 else 20)
        counts = Counter(names)
        if len(counts) == 2:
            label, detail = (f"{name} {count}개" for name, count in counts.items())
        else:
            label = names[0] if len(counts) == 1 else f"재료 {len(counts)}종"
            detail = f"{len(names)}개"
        self._text(screen, self.small, self._short_name(label, 115), TEXT, (x + 61, y - 11))
        self._text(screen, self.small, self._short_name(detail, 115), MUTED, (x + 61, y + 11))
        self._arrow(screen, (x + 184, y), MINT if active else MUTED, 2)
        self._icon(screen, recipe.output, (x + 218, y), 34)
        output = ITEMS[recipe.output].name
        self._text(screen, self.small, self._short_name(output, 116), TEXT, (x + 244, y - 11))
        self._text(screen, self.small, f"{recipe.count}개", MINT if active else MUTED, (x + 244, y + 11))
        return row

    def _recipe_list(self, screen, pos, active):
        x, y = self.box.topleft
        recipes = list(RECIPES.values())
        if active is not self.last_recipe:
            if active:
                self.recipe_page = recipes.index(active) // RECIPES_PER_PAGE
            self.last_recipe = active
        self._text(screen, self.label, "제작법", TEXT, (x + 430, y + 111))
        if self.page_count > 1:
            for button, step in ((self.prev_page, -1), (self.next_page, 1)):
                hover = button.collidepoint(pos)
                pygame.draw.rect(screen, BORDER if hover else INK, button, border_radius=6)
                cx, cy = button.center
                pygame.draw.lines(screen, MINT if hover else TEXT, False,
                                  [(cx - 3*step, cy - 6), (cx + 3*step, cy), (cx - 3*step, cy + 6)], 3)
            page = f"{self.recipe_page + 1}/{self.page_count}"
            self._text(screen, self.small, page, MUTED, (x + 731, y + 111), "center")
        start = self.recipe_page * RECIPES_PER_PAGE
        hovered = None
        for i, recipe in enumerate(recipes[start:start + RECIPES_PER_PAGE]):
            row = self._recipe_row(screen, y + 138 + i*67, recipe, recipe is active)
            if row.collidepoint(pos):
                hovered = recipe
        return hovered

    def _draw_crafting(self, screen, pos):
        x, y = self.box.topleft
        inv = self.cursor.inventory
        active = self.active_recipe
        result = active.result if active else None
        full = result is not None and inv.space_for(result.kind) < result.count
        hovered = self.output.collidepoint(pos)
        color = RED if full else MINT if result else BORDER
        self._text(screen, self.label, "제작", TEXT, (x + 32, y + 111))
        self._text(screen, self.small, "2 × 2", MUTED, (x + 86, y + 112))
        self._text(screen, self.label, "결과", TEXT, (self.output.centerx, y + 111), "center")
        self._arrow(screen, (x + 237, self.output.centery), color, 4)
        pygame.draw.rect(screen, color, self.output, border_radius=9)
        fill = (34, 85, 88) if hovered and result and not full else INK
        edge = 8 if result else 4
        pygame.draw.rect(screen, fill, self.output.inflate(-edge, -edge), border_radius=7)
        if result:
            self._stack(screen, result.kind, result.count, self.output.center)
            label = "저장 공간 부족" if full else self._short_name(result.data.name, 144)
            self._text(screen, self.small, label, color, (self.output.centerx, y + 288), "center")

        screen.fill(BORDER, (x + 404, y + 106, 1, 196))
        hovered_recipe = self._recipe_list(screen, pos, active)
        self._hints(screen, x + 430, y + 272, 368, [("결과 클릭", "1회 제작"), ("Shift + 클릭", "최대 제작")])
        screen.fill(BORDER, (x + 32, y + 85 + CRAFT_HEIGHT, 766, 1))
        return hovered_recipe

    def _recipe_tooltip(self, screen, recipe, pos):
        def name(cell):
            if cell is None:
                return "빈칸"
            return cell.name + " (아무 종류)" if isinstance(cell, IngredientGroup) else ITEMS[cell].name
        lines = ["  /  ".join(name(cell) for cell in row) for row in recipe.pattern]
        width = max(self.small.size(line)[0] for line in lines)
        title = f"{ITEMS[recipe.output].name} × {recipe.count}"
        tip = pygame.Rect(pos[0] + 16, pos[1] + 16, max(width, self.label.size(title)[0]) + 32, 54 + 26*len(lines))
        tip.clamp_ip(screen.get_rect().inflate(-16, -16))
        pygame.draw.rect(screen, INK, tip, border_radius=7)
        pygame.draw.rect(screen, MINT, tip, 2, border_radius=7)
        self._text(screen, self.label, title, MINT, (tip.x + 16, tip.y + 23))
        for i, line in enumerate(lines):
            self._text(screen, self.small, line, TEXT, (tip.x + 16, tip.y + 52 + 26*i))

    def _tooltip(self, screen, stack, pos):
        data = stack.data
        subtitle = f"{TYPES[data.category]}   ·   {stack.count} / {data.max_stack}"
        width = max(self.label.size(data.name)[0], self.small.size(subtitle)[0]) + 34
        tip = pygame.Rect(pos[0] + 18, pos[1] - 88, width, 76)
        tip.clamp_ip(screen.get_rect().inflate(-16, -16))
        pygame.draw.rect(screen, (9, 20, 35), tip, border_radius=7)
        pygame.draw.rect(screen, MINT, tip, 2, border_radius=7)
        self._text(screen, self.label, data.name, TEXT, (tip.x + 16, tip.y + 23))
        self._text(screen, self.small, subtitle, MUTED, (tip.x + 16, tip.y + 51))

    def draw(self, screen, selected):
        cursor = self.cursor
        inv = cursor.inventory
        pos = pygame.mouse.get_pos()
        hovered = self.slot_at(pos)
        x, y = self.box.topleft
        right = self.box.right - 32
        screen.fill((8, 16, 29, 156))
        pygame.draw.rect(screen, (9, 17, 32), self.box.inflate(10, 10).move(0, 5), border_radius=17)
        pygame.draw.rect(screen, PANEL, self.box, border_radius=13)
        pygame.draw.rect(screen, BORDER, self.box, 2, border_radius=13)
        screen.blit(self.icon, (x + 32, y + 19))
        self._text(screen, self.title, "인벤토리", TEXT, (x + 97, y + 44))
        if pygame.time.get_ticks() < self.notice_until:
            self._text(screen, self.small, self.notice, MINT, (self.close.left - 24, y + 44), "midright")
        pygame.draw.rect(screen, BORDER if self.close.collidepoint(pos) else INK, self.close, border_radius=7)
        self._text(screen, self.small, "E   닫기", TEXT, self.close.center, "center")
        screen.fill(BORDER, (x + 32, y + 85, 766, 1))

        hovered_recipe = self._draw_crafting(screen, pos)
        y += CRAFT_HEIGHT
        used = sum(s.kind is not None for s in inv[HOTBAR_SIZE:])
        self._text(screen, self.label, "가방", TEXT, (x + 32, y + 111))
        self._text(screen, self.small, f"{used} / {len(inv) - HOTBAR_SIZE}칸", MUTED, (right, y + 111), "midright")
        self._text(screen, self.label, "핫바", GOLD, (x + 32, y + 417))
        self._text(screen, self.small, "숫자키 1–9 또는 마우스 휠", MUTED, (right, y + 417), "midright")
        for i in range(len(self.slots)):
            self._slot(screen, i, selected, hovered)

        screen.fill(BORDER, (x + 32, y + 548, 766, 1))
        hints = [("좌클릭", "이동"), ("우클릭", "절반 들기"), ("Shift + 좌클릭", "빠른 이동"), ("Q", "1개 버리기")]
        if cursor.source is not None:
            action = "놓기 / 교환" if cursor.amount == inv.slot(cursor.source).count else "내려놓기"
            hints = [("좌클릭", action), ("우클릭", "1개 놓기"), ("칸 밖 클릭", "들기 취소")]
        self._hints(screen, x + 32, y + 574, 766, hints)

        if cursor.source is not None:
            # 손에 든 묶음이 놓을 칸의 수량을 가리지 않게 포인터 위에 표시한다.
            held = pygame.Rect(pos[0] + 8, pos[1] - 86, 78, 78)
            held.clamp_ip(screen.get_rect())
            pygame.draw.rect(screen, INK, held, border_radius=6)
            pygame.draw.rect(screen, MINT, held, 2, border_radius=6)
            self._stack(screen, inv.slot(cursor.source).kind, cursor.amount, held.center)
        elif hovered_recipe:
            self._recipe_tooltip(screen, hovered_recipe, pos)
        elif hovered is not None and inv.slot(hovered).kind:
            self._tooltip(screen, inv.slot(hovered), pos)
        return screen
