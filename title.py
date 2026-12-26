"""월드를 만들기 전에 표시하는 타이틀과 조작법 화면."""
import math

import pygame

from texture import resource_path


GAME_TITLE = "CUBERTY"
INK = (19, 35, 60)
WHITE = (251, 253, 255)
GOLD = (255, 212, 79)
MENU = ("게임 시작", "조작법", "종료")
CONTROLS = (
    ("이동", "W  A  S  D"),
    ("시점 조절", "마우스 이동"),
    ("점프", "Space"),
    ("블록 채굴", "마우스 왼쪽 버튼 길게 누르기"),
    ("블록 설치 / 아이템 사용", "오른쪽 클릭"),
    ("핫바 선택", "1 ~ 9 / 마우스 휠"),
    ("인벤토리 열기 / 닫기", "E"),
    ("아이템 1개 버리기", "Q"),
    ("Follower 소환", "소환 알 선택 후 오른쪽 클릭"),
    ("게임 종료", "Esc"),
)

# 각 행은 7칸짜리 픽셀 글자다. 바깥쪽 테두리와 입체 그림자는 한 번만 그린다.
LETTERS = {
    "C": (
        ".######",
        "#######",
        "##.....",
        "##.....",
        "##.....",
        "##.....",
        "##.....",
        "#######",
        ".######"
    ),
    "U": (
        "##...##",
        "##...##",
        "##...##",
        "##...##",
        "##...##",
        "##...##",
        "##...##",
        "#######",
        ".#####."
    ),
    "B": (
        "######.",
        "#######",
        "##...##",
        "##...##",
        "######.",
        "##...##",
        "##...##",
        "#######",
        "######."),
    "E": (
        "#######",
        "#######",
        "##.....",
        "##.....",
        "######.",
        "##.....",
        "##.....",
        "#######",
        "#######"),
    "R": (
        "######.",
        "#######",
        "##...##",
        "##...##",
        "######.",
        "#####..",
        "##.###.",
        "##..###",
        "##...##"
    ),
    "T": (
        "#######",
        "#######",
        "..###..",
        "..###..",
        "..###..",
        "..###..",
        "..###..",
        "..###..",
        "..###.."
    ),
    "Y": (
        "##...##",
        "##...##",
        "##...##",
        ".##.##.",
        ".#####.",
        "..###..",
        "..###..",
        "..###..",
        "..###.."
    ),
}


def make_logo():
    logo = pygame.Surface((112 * len(GAME_TITLE), 158), pygame.SRCALPHA)
    cells = []
    for index, letter in enumerate(GAME_TITLE):
        x = 7 + index * 112
        rows = LETTERS[letter]
        for row, line in enumerate(rows):
            for col, pixel in enumerate(line):
                if pixel == "#":
                    rect = pygame.Rect(x + 14 * col, 7 + 14 * row, 14, 14)
                    top = row == 0 or rows[row - 1][col] == "."
                    cells.append((rect, index >= 4, top))
    for rect, _, _ in cells:
        logo.fill(INK, (rect.x - 7, rect.y - 7, 28, 44))
    for rect, gold, _ in cells:
        logo.fill((187, 88, 28) if gold else (64, 99, 139), rect.move(0, 14))
    for rect, gold, top in cells:
        face = ((255, 219, 74), (255, 175, 45)) if gold else (WHITE, (200, 230, 252))
        logo.fill(face[rect.y >= 77], rect)
        if top:
            logo.fill((255, 249, 185) if gold else WHITE, (rect.x, rect.y, 14, 5))
    return logo


def draw_button(surface, box, label, active):
    # 선택한 버튼을 살짝 들어 올린다.
    border = box.move(0, -3 if active else 0)
    face = border.inflate(-10, -17).move(0, -4)
    fill, light, shadow = ((GOLD, (255, 242, 148), (199, 115, 35)) if active else
                           ((40, 69, 98), (82, 121, 154), (26, 48, 75)))
    pygame.draw.rect(surface, INK, border, border_radius=9)
    pygame.draw.rect(surface, shadow, face.move(0, 7), border_radius=5)
    pygame.draw.rect(surface, fill, face, border_radius=5)
    surface.fill(light, (face.x + 5, face.y, face.width - 10, 5))
    surface.blit(label, label.get_rect(center=face.center))
    if active:
        for j in range(-3, 4):
            surface.fill(INK, (face.x + 25, face.centery + j * 4 - 2, 4 * (4 - abs(j)), 4))


def controls_panel(font_path, bold_path):
    panel = pygame.Surface((650, 610), pygame.SRCALPHA)
    pygame.draw.rect(panel, (*INK, 246), panel.get_rect(), border_radius=14)
    head = pygame.font.Font(bold_path, 33).render("조작법", True, GOLD)
    panel.blit(head, head.get_rect(center=(325, 50)))
    font = pygame.font.Font(font_path, 22)
    for i, (action, key) in enumerate(CONTROLS):
        y = 109 + i * 40
        panel.fill((50, 76, 98), (40, y - 20, 570, 1))
        left = font.render(action, True, WHITE)
        right = font.render(key, True, (145, 236, 221))
        panel.blit(left, left.get_rect(midleft=(45, y)))
        panel.blit(right, right.get_rect(midright=(605, y)))
    return panel


def show_title(render, font_path):
    """게임 시작은 True, 창 닫기와 종료는 False를 반환한다."""
    pygame.event.set_grab(False)
    pygame.mouse.set_visible(True)
    size = (render.width, render.height)
    background = pygame.image.load(resource_path("textures/title_valley.png")).convert()
    background = pygame.transform.smoothscale(background, size)
    screen = pygame.Surface(size, pygame.SRCALPHA)
    cx, cy = render.width // 2, render.height // 2
    logo = make_logo()
    bold_path = pygame.font.match_font("malgungothic", bold=True) or font_path
    font = pygame.font.Font(bold_path, 28)
    labels = [(font.render(name, True, WHITE), font.render(name, True, INK)) for name in MENU]
    buttons = [pygame.Rect(cx - 175, cy - 105 + 98 * i, 350, 85) for i in range(len(MENU))]
    panel = controls_panel(font_path, bold_path)
    back = pygame.Rect(cx - 135, cy + 200, 270, 81)
    back_label = font.render("돌아가기", True, INK)
    selected = 0
    in_controls = False
    clock = pygame.time.Clock()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            key = event.key if event.type == pygame.KEYDOWN else None
            click = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
            confirm = key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
            if in_controls:
                if key == pygame.K_ESCAPE or confirm or (click and back.move(0, -3).collidepoint(event.pos)):
                    in_controls = False
                continue
            if key == pygame.K_ESCAPE:
                return False
            if key in (pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
                selected = (selected + (-1 if key == pygame.K_UP else 1)) % len(MENU)
            if event.type == pygame.MOUSEMOTION or click:
                target = next((i for i, box in enumerate(buttons)
                               if box.inflate(0, 6).collidepoint(event.pos)), None)
                if target is None:
                    continue
                selected = target
            if click or confirm:
                if selected == 1:
                    in_controls = True
                else:
                    return selected == 0

        screen.blit(background, (0, 0))
        if in_controls:
            screen.blit(panel, panel.get_rect(center=(cx, cy)))
            draw_button(screen, back, back_label, True)
        else:
            bob = round(5 * math.sin(pygame.time.get_ticks() / 650))
            screen.blit(logo, logo.get_rect(center=(cx, cy - 278 + bob)))
            for i, box in enumerate(buttons):
                active = i == selected
                draw_button(screen, box, labels[i][active], active)
        render.begin_frame()
        render.draw_surface(screen)
        pygame.display.flip()
        clock.tick(30)
