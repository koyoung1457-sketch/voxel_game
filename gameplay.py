"""준비된 월드를 받아 입력, 물리 갱신, 화면 출력을 담당한다."""
import math

import pygame

import raycast
import texture
from blocks import BLOCKS
from entity import DroppedItem
from inventory import HOTBAR_SIZE
from items import ITEMS
from recipes import SMELTING
from world import World


class Gameplay:
    def __init__(self, screen, render, ui, on_progress):
        self.screen = screen
        self.render = render
        self.ui = ui
        self.on_progress = on_progress
        self.gravity = 25
        self.world = None
        self.inventory_open = False
        self._textures_ready = False
        self.smelt_notice = ""
        self.smelt_notice_until = 0
        self._reset_mining()

    def start(self, world: World):
        """전달받은 월드의 현재 위치와 인벤토리, 몹을 유지한 채 시작한다."""
        self.world = world
        self.smelt_notice_until = 0
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)
        try:
            self._prepare()
            pygame.mouse.set_pos(self.screen.get_rect().center)
            clock = pygame.time.Clock()
            while True:
                dt = clock.tick(60) / 1000.0
                if not self.handle_events():
                    return
                self.update(dt)
                self.draw()
        finally:
            self._reset_mining()
            if self.inventory_open:
                self.ui.inventory_panel.hide()
                self.inventory_open = False
            pygame.event.set_grab(False)
            pygame.mouse.set_visible(True)
            self.render.clear_world()
            self.world = None

    def _prepare(self):
        # 텍스처는 같은 창에서 공유하고, 청크는 월드마다 새로 준비한다.
        if not self._textures_ready:
            texture.load_all_textures(on_step=lambda: self.on_progress(0))
            self._textures_ready = True

        player = self.world.player
        self.render.set_projection(player.camera.fov)
        chunks = self.world.get_visible_chunks(player.pos)
        self.render.prepare_spawn(self.world, chunks, self.on_progress)

    def _set_inventory_open(self, opened):
        self._reset_mining()
        self.inventory_open = opened
        if opened:
            self.ui.inventory_panel.open(self.world.player.inventory)
        else:
            self.ui.inventory_panel.hide()
        pygame.event.set_grab(not opened)
        pygame.mouse.set_visible(opened)
        if not opened:
            pygame.mouse.set_pos(self.screen.get_rect().center)

    def handle_events(self):
        player = self.world.player
        closed_this_frame = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.WINDOWFOCUSLOST:
                self._reset_mining()
                continue
            if event.type == pygame.MOUSEWHEEL:
                player.inventory_idx = (player.inventory_idx - event.y) % HOTBAR_SIZE
                continue
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_e, pygame.K_ESCAPE):
                    if event.key == pygame.K_ESCAPE and not self.inventory_open:
                        return False
                    closed_this_frame = self.inventory_open
                    self._set_inventory_open(not self.inventory_open)
                elif pygame.K_1 <= event.key <= pygame.K_9:
                    player.inventory_idx = event.key - pygame.K_1
                elif event.key == pygame.K_q:
                    if self.inventory_open:
                        panel = self.ui.inventory_panel
                        index = panel.slot_at(pygame.mouse.get_pos())
                        if index is not None and panel.cursor.source is None:
                            self._drop_one(index)
                    elif not closed_this_frame:
                        self._drop_one(player.inventory_idx)
                elif event.key == pygame.K_RETURN and not self.inventory_open:
                    print(player.x, player.y, player.z)
            if event.type not in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                continue
            if event.button not in (1, 3):
                continue
            pressed = event.type == pygame.MOUSEBUTTONDOWN
            if self.inventory_open:
                panel = self.ui.inventory_panel
                if pressed and event.button == 1 and panel.close.collidepoint(event.pos):
                    self._set_inventory_open(False)
                    closed_this_frame = True
                else:
                    panel.mouse_event(event)
            elif pressed and not closed_this_frame:
                self._click(event.button)
            elif event.button == 1:
                self._reset_mining()
        return True

    def _drop_one(self, index):
        player = self.world.player
        stack = player.inventory.slot(index)
        if stack.kind is None:
            return
        yaw = player.camera.yaw
        # 제작 칸에서 버려도 일시정지 중인 카메라 안에 아이템이 생기지 않게 한다.
        drop = DroppedItem(player.cx, player.cy - 0.45, player.cz,
                           4 * math.sin(yaw), 1.2, 4 * math.cos(yaw), stack.kind)
        drop.pickup_delay = 0.55
        stack.consume()
        self.world.entities.append(drop)

    def _target(self):
        player = self.world.player
        return raycast.raycast(
            player.cx, player.cy, player.cz, player.camera.yaw, player.camera.pitch,
            self.world, max_dist=10.0
        )

    def _click(self, button):
        if button == 1:
            self.mining_held = True
        elif button == 3:
            hit, place = self._target()
            if hit is None:
                return
            player = self.world.player
            target = self.world.get_kind(hit)
            selected = player.selected_stack.kind
            if target == "crafting_table" and selected is None:
                self._set_inventory_open(True)
                return
            used = player.use_item(self.world, hit, place, self.world.mobs)
            if target == "furnace" and selected in SMELTING:
                if used:
                    self.smelt_notice = f"{ITEMS[SMELTING[selected]].name} 1개 제련 완료"
                elif not player.inventory.has("coal"):
                    self.smelt_notice = "석탄 1개가 필요해요"
                else:
                    self.smelt_notice = "주괴를 넣을 공간이 부족해요"
                self.smelt_notice_until = pygame.time.get_ticks() + 1400

    def _station_hint(self, hit):
        if hit is None:
            return None
        target = self.world.get_kind(hit)
        kind = self.world.player.selected_stack.kind
        if target == "crafting_table":
            return "제작대  ·  빈손으로 우클릭하면 제작 화면이 열려요"
        if target == "furnace":
            if pygame.time.get_ticks() < self.smelt_notice_until:
                return self.smelt_notice
            if kind in SMELTING:
                return f"우클릭  ·  {ITEMS[kind].name} 1개 + 석탄 1개 → {ITEMS[SMELTING[kind]].name} 1개"
            if kind in (None, "coal"):
                return "화로  ·  철, 구리, 금 원석을 들고 우클릭하세요"
        return None

    def _reset_mining(self, *, held=False):
        self.mining_held = held
        self.mining_target = None
        self.mining_elapsed = 0.0

    def _update_mining(self, dt):
        if not self.mining_held:
            return
        hit, _ = self._target()
        kind = self.world.get_kind(hit) if hit is not None else None
        if kind is None:
            self._reset_mining(held=True)
            return

        # 같은 좌표의 블록이 교체되어도 이전 블록의 채굴 시간은 물려주지 않는다.
        if self.mining_target != (hit, kind):
            self.mining_target = (hit, kind)
            self.mining_elapsed = 0.0
        self.mining_elapsed += dt
        block = BLOCKS[kind]
        if self.mining_elapsed + 1e-9 < block.hardness:
            return

        self.world.remove(hit)
        self.world.entities.append(DroppedItem(*hit, 0, 0, 0, block.drop or kind))
        self._reset_mining(held=True)

    def _mining_status(self, hit):
        if self.mining_target is None or self.mining_target[0] != hit:
            return None
        block = BLOCKS[self.mining_target[1]]
        return block.name, self.mining_elapsed / block.hardness

    def update(self, dt):
        if self.inventory_open:
            return
        world = self.world
        player = world.player
        player.move(pygame.key.get_pressed(), self.screen)
        player.update(world, dt, self.gravity)

        # 아이템을 줍거나 몹이 사라져도 다음 객체의 갱신을 건너뛰지 않는다.
        for item in world.entities.copy():
            item.update(world, dt, self.gravity)
            distance_sq = (item.x - player.x)**2 + (item.y - player.y)**2 + (item.z - player.z)**2
            if item.pickup_delay <= 0 and distance_sq < 1:
                if player.inventory.add(item.kind):
                    world.entities.remove(item)
            elif item.y < -50:
                world.entities.remove(item)

        for mob in world.mobs.copy():
            mob.move(player)
            mob.update(world, dt, self.gravity)
            if mob.rect.y < -50:
                world.mobs.remove(mob)

        if player.y < -50:
            self._reset_mining()
            player.spawn(world, keep_inventory=True)
        self._update_mining(dt)

    def draw(self):
        world = self.world
        player = world.player
        camera = (player.cx, player.cy, player.cz, player.camera.yaw, player.camera.pitch)
        self.render.begin_frame()
        self.render.painters_algorithm(
            *camera, world, world.get_visible_chunks(player.pos), world.entities, world.mobs
        )
        if self.inventory_open:
            self.render.draw_surface(self.ui.inventory_panel.draw(self.ui.surface, player.inventory_idx))
            pygame.display.flip()
            return

        hit, _ = self._target()
        mining = self._mining_status(hit)
        egg_ready = None
        if hit is not None:
            color = (103, 233, 192) if mining else (0, 0, 0)
            mob_type = player.spawn_type
            if mob_type is not None and not mining:
                egg_ready = mob_type.spawn_position(world, hit, player, world.mobs) is not None
                color = (70, 255, 175) if egg_ready else (255, 75, 70)
            self.render.draw_block_wireframe(*camera, hit, color)

        self.ui.update()
        self.render.draw_surface(self.ui.draw(
            player.inventory, player.inventory_idx, player.hp, egg_ready, mining, self._station_hint(hit)
        ))
        pygame.display.flip()
