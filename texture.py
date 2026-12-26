import os
import sys

import pygame
from OpenGL.GL import (
    glGenTextures, glBindTexture, glTexParameteri, glTexImage2D,
    GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_NEAREST, GL_REPEAT,
    GL_RGBA, GL_UNSIGNED_BYTE,
)

from blocks import BLOCKS
from items import ITEMS
from mob import MOB_TEXTURES


def resource_path(path):
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base_path, path)


# 텍스처 파일이 없는 블록/면에 대신 씌울 "누락 텍스처" 이미지 경로.
# 이 경로에 파일을 직접 만들어 두면 그 이미지가 쓰이고,
# 없으면 아래 _generate_missing_surface()가 자동으로 체크무늬를 그려서 대신 씁니다.
DEFAULT_TEXTURE_PATH = "textures/missing.png"

# (kind, face) -> OpenGL 텍스처 id
# face는 "top" / "bottom" / "side" / "all" 중 하나입니다.
_texture_block_cache = {}
_texture_mob_cache = {}
_item_cache = {}
_default_icon = None

# 누락 텍스처(위 DEFAULT_TEXTURE_PATH 또는 자동 생성 체크무늬)의 텍스처 id.
# load_all_textures()가 호출되기 전까지는 None입니다.
_default_texture_id = None


def _generate_missing_surface(size=16):
    """missing.png가 없을 때 자동으로 만드는 보라/검정 체크무늬 (흔히 쓰는 '텍스처 없음' 표시)."""
    surface = pygame.Surface((size, size))
    half = size // 2
    surface.fill((0, 0, 0))
    pygame.draw.rect(surface, (255, 0, 255), (0, 0, half, half))
    pygame.draw.rect(surface, (255, 0, 255), (half, half, half, half))
    return surface.convert_alpha()


def _surface_to_gl_texture(surface):
    """pygame Surface 하나를 OpenGL 텍스처로 등록하고 텍스처 id를 돌려줍니다."""
    # OpenGL 텍스처 좌표는 아래에서 위로 증가하는데 pygame 이미지는 위에서 아래로
    # 저장되어 있어서, 세로로 한 번 뒤집어줘야 텍스처가 거꾸로 나오지 않습니다.
    surface = pygame.transform.flip(surface, False, True)

    width, height = surface.get_size()
    # 위에서 이미 뒤집었으므로 tobytes는 flipped=False(기본값)로 둡니다.
    image_data = pygame.image.tobytes(surface, "RGBA")

    tex_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexImage2D(
        GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0,
        GL_RGBA, GL_UNSIGNED_BYTE, image_data,
    )

    return tex_id


def load_all_textures(on_step=None):
    """OpenGL 창 생성 후 한 번 호출한다. 같은 파일은 한 번만 읽고 GPU에 올린다."""
    global _default_texture_id, _default_icon
    _texture_block_cache.clear()
    _texture_mob_cache.clear()
    _item_cache.clear()

    if os.path.isfile(resource_path(DEFAULT_TEXTURE_PATH)):
        fallback = pygame.image.load(resource_path(DEFAULT_TEXTURE_PATH)).convert_alpha()
    else:
        fallback = _generate_missing_surface()
    _default_texture_id = _surface_to_gl_texture(fallback)
    _default_icon = pygame.transform.scale(fallback, (80, 80))

    images = {}
    texture_ids = {}

    def load(path):
        if path not in images:
            if on_step is not None:
                on_step()
            full_path = resource_path(path)
            if os.path.isfile(full_path):
                image = pygame.image.load(full_path).convert_alpha()
                images[path] = image
                texture_ids[path] = _surface_to_gl_texture(image)
            else:
                print(f"[texture] 대체 텍스처를 사용합니다. {path}")
                images[path] = fallback
                texture_ids[path] = _default_texture_id
        return texture_ids[path]

    for kind, block in BLOCKS.items():
        for face, path in block.texture.items():
            _texture_block_cache[kind, face] = load(path)
    for kind, faces in MOB_TEXTURES.items():
        for face, path in faces.items():
            _texture_mob_cache[kind, face] = load(path)
    for kind, item in ITEMS.items():
        icon_id = load(item.icon)
        _item_cache[kind] = pygame.transform.scale(images[item.icon], (80, 80))
        # 일반 재료가 바닥에 떨어지면 모든 면에 아이콘을 표시한다.
        if kind not in BLOCKS:
            _texture_block_cache[kind, "all"] = icon_id


def get_texture(kind, face, *, mob=False):
    """드롭된 블록은 지형과 동일한 면별 텍스처를 공유한다."""
    cache = _texture_mob_cache if mob else _texture_block_cache
    if (kind, face) in cache:
        return cache[kind, face]
    return cache.get((kind, "all"), _default_texture_id)


def get_item_texture(kind):
    return _item_cache.get(kind, _default_icon)
