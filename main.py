import math
import pygame, sys
from pygame.locals import DOUBLEBUF, OPENGL

import raycast
import texture
from blocks import FOLLOWER_EGG
from player import Player
from world import World
from terrain import generate_terrain, terrain_height
from rendering import Rendering
from rect3 import *
import entity as Entity
import mob as Mob
from UI import UI
from title import GAME_TITLE, show_title

WIDTH, HEIGHT = 1000, 1000
WORLD_SEED = 0

pygame.init()
pygame.display.set_caption(GAME_TITLE)

# 기존에는 pygame.display.set_mode((1000, 1000)) 만으로 2D 서피스를 만들고
# 거기에 픽셀을 직접 찍었지만, OpenGL을 쓰려면 DOUBLEBUF | OPENGL 플래그로
# OpenGL 렌더링 컨텍스트가 붙은 창을 만들어야 합니다.
screen = pygame.display.set_mode((WIDTH, HEIGHT), DOUBLEBUF | OPENGL)

# OpenGL 컨텍스트(창)가 생긴 '뒤에' 텍스처를 불러와야 합니다.
render = Rendering(WIDTH, HEIGHT)
font_path = pygame.font.match_font("malgungothic,malgun gothic,apple sd gothic neo,noto sans cjk kr")
if not show_title(render, font_path):
    pygame.quit()
    sys.exit()

pygame.mouse.set_visible(False)
pygame.event.set_grab(True)
loading_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
loading_font = pygame.font.Font(font_path, 38)
label = loading_font.render("로딩중...", True, (242, 249, 255))
last_draw = -100


def draw_loading(progress=None):
    global last_draw
    for event in pygame.event.get():
        if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            pygame.quit()
            sys.exit()

    now = pygame.time.get_ticks()
    if now - last_draw < 33 and progress != 1:
        return
    last_draw = now
    cx, cy = WIDTH // 2, HEIGHT // 2
    loading_surface.fill((17, 26, 43))
    loading_surface.blit(label, label.get_rect(center=(cx, cy)))
    # 세 블록이 차례로 위아래로 움직입니다.
    for i in range(3):
        x = cx + (i - 1) * 36 - 12
        y = cy - 70 - round(12 * math.sin(now / 150 - i * 1.2))
        pygame.draw.rect(loading_surface, (141, 93, 62), (x, y, 24, 24))
        pygame.draw.rect(loading_surface, (110, 220, 130), (x, y, 24, 8))
    if progress is not None:
        pygame.draw.rect(loading_surface, (45, 62, 82), (cx - 140, cy + 48, 280, 6))
        pygame.draw.rect(loading_surface, (110, 220, 130), (cx - 140, cy + 48, round(280 * progress), 6))
    render.begin_frame()
    render.draw_surface(loading_surface)
    pygame.display.flip()


draw_loading()
texture.load_all_textures(on_step=draw_loading)

gravity = 25

player = Player()
world = World()
entities = []
render.set_projection(player.camera.fov)
ui = UI(WIDTH, HEIGHT, font_path)

generate_terrain(world, radius=48, seed=WORLD_SEED, on_progress=lambda p: draw_loading(0.2 * p))
player.spawn(world, keep_inventory=True)

# 플레이어 앞 세 칸에 있는 지표 블록의 윗면에 발을 맞춘다.
fx = round(player.x + 3 * math.sin(player.camera.yaw))
fz = round(player.z + 3 * math.cos(player.camera.yaw))
fy = terrain_height(fx, fz, WORLD_SEED) + 0.5
mobs = [Mob.Follower(fx, fy, fz)]

render.prepare_spawn(world, world.get_visible_chunks(player.pos),
                     lambda p: draw_loading(0.2 + 0.8 * p))
del loading_surface, label, loading_font
pygame.mouse.set_pos((WIDTH // 2, HEIGHT // 2))
clock = pygame.time.Clock()
while 1:
    dt = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()
            if event.key == pygame.K_RETURN:
                print(player.x, player.y, player.z)
        # 마우스 클릭 이벤트
        if event.type == pygame.MOUSEBUTTONDOWN:
            # 레이캐스트 발사! (최대 거리 10칸 설정)
            hit, place = raycast.raycast(player.cx, player.cy, player.cz, player.camera.yaw, player.camera.pitch, world, max_dist=10.0)

            if hit is not None:
                if event.button == 1:  # 마우스 왼쪽 클릭: 파괴
                    entities.append(Entity.Block(hit[0], hit[1], hit[2], 0, 0, 0, world.get_kind(hit)))
                    world.remove(hit)

                elif event.button == 3:  # 마우스 오른쪽 클릭: 아이템 사용
                    player.use_item(world, hit, place, mobs)

    key = pygame.key.get_pressed()

    player.move(key, screen)
    player.update(world, dt, gravity)

    for entity in entities:
        entity.update(world, dt, gravity)
        if (entity.x-player.x)**2+(entity.y-player.y)**2+(entity.z-player.z)**2 < 1:
            has = player.has_item(entity.kind)
            ntt_kill = player.get_item(entity.kind, has)
            if ntt_kill:
                entities.remove(entity)

            continue
        if entity.y  <-50:
            entities.remove(entity)
            continue

    for mob in mobs:
        mob.move(player)
        mob.update(world, dt, gravity)
        if mob.rect.y  <-50:
            mobs.remove(mob)
            continue

    if player.y < -50:
        player.spawn(world, keep_inventory=True)

    # 지금 보고 있는 블록을 매 프레임 찾아서 테두리(와이어프레임)로 표시합니다.
    hover_hit, _ = raycast.raycast(player.cx, player.cy, player.cz, player.camera.yaw, player.camera.pitch, world, max_dist=10.0)

    render.begin_frame()
    render.painters_algorithm(player.cx, player.cy, player.cz, player.camera.yaw, player.camera.pitch, world, world.get_visible_chunks(player.pos), entities, mobs)

    egg_ready = None
    if hover_hit is not None:
        color = (0, 0, 0)
        if player.now_block == FOLLOWER_EGG:
            egg_ready = Mob.Follower.spawn_position(world, hover_hit, player, mobs) is not None
            color = (70, 255, 175) if egg_ready else (255, 75, 70)
        render.draw_block_wireframe(player.cx, player.cy, player.cz, player.camera.yaw, player.camera.pitch, hover_hit, color)

    ui.update()
    render.draw_surface(ui.draw(player.inventory, player.inventory_idx, player.hp, egg_ready))

    pygame.display.flip()
