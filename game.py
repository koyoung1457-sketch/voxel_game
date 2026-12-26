"""타이틀과 월드 진입을 관리한다."""
import math

import pygame

import title
from gameplay import Gameplay
from rendering import Rendering
from UI import UI
from world import World


class Game:
    def __init__(self):
        pygame.display.set_caption(title.GAME_TITLE)
        self.screen = pygame.display.set_mode((1000, 1000), pygame.DOUBLEBUF | pygame.OPENGL)
        self.render = Rendering(*self.screen.get_size())
        self.font_path = pygame.font.match_font(
            "malgungothic,malgun gothic,apple sd gothic neo,noto sans cjk kr"
        )
        self.loading = LoadingScreen(self.render, self.font_path)
        ui = UI(self.render.width, self.render.height, self.font_path)
        self.play = Gameplay(self.screen, self.render, ui, self.loading.prepare_progress)

    def show_title(self):
        return title.show_title(self.render, self.font_path)

    def create_world(self):
        self.loading.draw()
        return World.create(seed=0, radius=48, on_progress=self.loading.terrain_progress)

    def run(self):
        if not self.show_title():
            return

        try:
            world = self.create_world()
            self.play.start(world)
        except LoadingCancelled:
            # 로딩 도중 창을 닫거나 Esc를 눌렀을 때도 main에서 한 번만 종료한다.
            return


class LoadingCancelled(Exception):
    """중첩된 지형 생성 및 렌더링 준비 작업을 중단한다."""


class LoadingScreen:
    def __init__(self, render, font_path):
        self.render = render
        self.surface = pygame.Surface((render.width, render.height), pygame.SRCALPHA)
        font = pygame.font.Font(font_path, 38)
        self.label = font.render("로딩중...", True, (242, 249, 255))
        self.last_draw = -100

    def terrain_progress(self, fraction):
        self.draw(0.2 * fraction)

    def prepare_progress(self, fraction):
        self.draw(0.2 + 0.8 * fraction)

    def draw(self, progress=None):
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                raise LoadingCancelled

        now = pygame.time.get_ticks()
        if progress not in (None, 1) and now - self.last_draw < 33:
            return
        self.last_draw = now
        cx, cy = self.surface.get_rect().center
        self.surface.fill((17, 26, 43))
        self.surface.blit(self.label, self.label.get_rect(center=(cx, cy)))
        for i in range(3):
            x = cx + (i - 1) * 36 - 12
            y = cy - 70 - round(12 * math.sin(now / 150 - i * 1.2))
            pygame.draw.rect(self.surface, (141, 93, 62), (x, y, 24, 24))
            pygame.draw.rect(self.surface, (110, 220, 130), (x, y, 24, 8))
        if progress is not None:
            pygame.draw.rect(self.surface, (45, 62, 82), (cx - 140, cy + 48, 280, 6))
            pygame.draw.rect(self.surface, (110, 220, 130), (cx - 140, cy + 48, round(280 * progress), 6))
        self.render.begin_frame()
        self.render.draw_surface(self.surface)
        pygame.display.flip()
