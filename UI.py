import pygame
import texture
from inventory import HOTBAR_SIZE
from inventory_ui import InventoryPanel
from items import ITEMS, ItemType

class UI:
    def __init__(self, width, height, font_path=None):
        self.surface = pygame.Surface(
            (width, height),
            pygame.SRCALPHA
        )
        self.fnt = pygame.font.SysFont(None, 50)
        self.inventory_panel = InventoryPanel((width, height), font_path)
        self.hint_font = pygame.font.Font(font_path, 20)
        self.egg_hints = {}
        for kind, item in ITEMS.items():
            if item.category is ItemType.SPAWN_EGG:
                self.egg_hints[kind] = {
                    None: self.hint_font.render(f"{item.name}  ·  블록을 조준하세요", True, (255, 255, 255)),
                    True: self.hint_font.render(f"{item.name}  ·  우클릭으로 소환", True, (145, 255, 195)),
                    False: self.hint_font.render(f"{item.name}  ·  블록 위에 공간이 부족해요", True, (255, 170, 160)),
                }

    def update(self):
        pass

    def _draw_mining(self, name, progress):
        label = self.hint_font.render(name, True, (242, 248, 255))
        percent = self.hint_font.render(f"{int(progress * 100)}%", True, (103, 233, 192))
        box = pygame.Rect(0, 0, max(232, label.get_width() + 108), 58)
        box.midtop = self.width // 2, self.height // 2 + 36
        pygame.draw.rect(self.surface, (12, 24, 40, 225), box, border_radius=8)
        self.surface.blit(label, label.get_rect(midleft=(box.left + 14, box.top + 20)))
        self.surface.blit(percent, percent.get_rect(midright=(box.right - 14, box.top + 20)))
        bar = pygame.Rect(box.left + 14, box.bottom - 18, box.width - 28, 7)
        pygame.draw.rect(self.surface, (61, 86, 109), bar, border_radius=3)
        bar.width = round(progress * bar.width)
        pygame.draw.rect(self.surface, (103, 233, 192), bar, border_radius=3)

    def draw(self, inventory, inventory_idx, hp, egg_ready=None, mining=None, station_hint=None):
        self.surface.fill((0, 0, 0, 0))

        # 십자선
        cx = self.width // 2
        cy = self.height // 2

        pygame.draw.line(
            self.surface, (0, 0, 0),
            (cx - 10, cy), (cx + 10, cy), 2
        )

        pygame.draw.line(
            self.surface, (0, 0, 0),
            (cx, cy - 10), (cx, cy + 10), 2
        )

        for i in range(HOTBAR_SIZE):
            pygame.draw.rect(
                self.surface,
                (255, 255, 255),
                (self.width * (2 * i + 1) / 20, self.height * 17 / 20,
                 self.width * 1 / 10, self.height / 10),
                5
            )
            if inventory[i].kind is not None:
                self.surface.blit(
                    texture.get_item_texture(inventory[i].kind),
                    (self.width * (2 * i + 1) / 20+10, self.height * 17 / 20+10))
                count = self.fnt.render(str(inventory[i].count), True, (255, 255, 255))

                self.surface.blit(
                    count,
                    (
                        self.width * (2 * i + 1) / 20 + self.width / 10 - count.get_width() - 5,
                        self.height * 17 / 20 + self.height / 10 - count.get_height() - 5
                    )
                )

        pygame.draw.rect(
            self.surface,
            (127, 127, 127),
            (self.width * (2 * inventory_idx + 1) / 20, self.height * 17 / 20,
             self.width * 1 / 10, self.height / 10),
            10
        )

        selected = inventory[inventory_idx].kind
        if mining:
            self._draw_mining(*mining)
        elif selected in self.egg_hints or station_hint:
            hint = (self.egg_hints[selected][egg_ready] if selected in self.egg_hints
                    else self.hint_font.render(station_hint, True, (145, 255, 195)))
            box = hint.get_rect(center=(cx, self.height * 17 // 20 - 36))
            pygame.draw.rect(self.surface, (15, 24, 36, 220), box.inflate(28, 14), border_radius=6)
            self.surface.blit(hint, box)

        return self.surface

    @property
    def width(self):
        return self.surface.get_width()

    @property
    def height(self):
        return self.surface.get_height()
