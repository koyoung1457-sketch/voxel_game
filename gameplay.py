"""준비된 월드를 받아 입력, 물리 갱신, 화면 출력을 담당한다."""
import pygame

import raycast
import texture
from blocks import BLOCKS
from entity import DroppedItem
from world import World


class Gameplay:
    def __init__(self, screen, render, ui, on_progress):
        self.screen = screen
        self.render = render
        self.ui = ui
        self.on_progress = on_progress
        self.gravity = 25
        self.world = None
        self._textures_ready = False

    def start(self, world: World):
        """전달받은 월드의 현재 위치와 인벤토리, 몹을 유지한 채 시작한다."""
        self.world = world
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

    def handle_events(self):
        player = self.world.player
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_RETURN:
                    print(player.x, player.y, player.z)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
                self._click(event.button)
        return True

    def _target(self):
        player = self.world.player
        return raycast.raycast(
            player.cx, player.cy, player.cz, player.camera.yaw, player.camera.pitch,
            self.world, max_dist=10.0
        )

    def _click(self, button):
        hit, place = self._target()
        if hit is None:
            return
        world = self.world
        if button == 1:
            kind = world.get_kind(hit)
            drop = BLOCKS[kind].drop or kind
            world.entities.append(DroppedItem(*hit, 0, 0, 0, drop))
            world.remove(hit)
        elif button == 3:
            world.player.use_item(world, hit, place, world.mobs)

    def update(self, dt):
        world = self.world
        player = world.player
        player.move(pygame.key.get_pressed(), self.screen)
        player.update(world, dt, self.gravity)

        # 아이템을 줍거나 몹이 사라져도 다음 객체의 갱신을 건너뛰지 않는다.
        for item in world.entities.copy():
            item.update(world, dt, self.gravity)
            if (item.x - player.x)**2 + (item.y - player.y)**2 + (item.z - player.z)**2 < 1:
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
            player.spawn(world, keep_inventory=True)

    def draw(self):
        world = self.world
        player = world.player
        camera = (player.cx, player.cy, player.cz, player.camera.yaw, player.camera.pitch)
        self.render.begin_frame()
        self.render.painters_algorithm(
            *camera, world, world.get_visible_chunks(player.pos), world.entities, world.mobs
        )

        hit, _ = self._target()
        egg_ready = None
        if hit is not None:
            color = (0, 0, 0)
            mob_type = player.spawn_type
            if mob_type is not None:
                egg_ready = mob_type.spawn_position(world, hit, player, world.mobs) is not None
                color = (70, 255, 175) if egg_ready else (255, 75, 70)
            self.render.draw_block_wireframe(*camera, hit, color)

        self.ui.update()
        self.render.draw_surface(self.ui.draw(player.inventory, player.inventory_idx, player.hp, egg_ready))
        pygame.display.flip()
