"""블록 하나당 한 번만 등록한다. 블록 아이템은 items.py에서 자동 생성한다."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True)
class BlockData:
    name: str
    texture: Mapping[str, str]
    icon_face: str = "side"
    max_stack: int = 64
    drop: str | None = None  # 생략하면 자기 자신을 드롭한다.
    hardness: float = 1.0  # 같은 블록을 연속으로 채굴하는 데 필요한 초
    tool: str | None = None
    solid: bool = True
    transparent: bool = False
    light: int = 0

    def __post_init__(self):
        faces = self.texture
        if "all" not in faces and not {"top", "side", "bottom"}.issubset(faces):
            raise ValueError(f"{self.name} 블록의 면 텍스처가 부족합니다.")
        if any(not path for path in faces.values()):
            raise ValueError(f"{self.name} 블록의 텍스처 경로가 비어 있습니다.")
        if self.icon_face not in faces and "all" not in faces:
            raise ValueError(f"{self.name} 블록의 아이콘 면을 찾을 수 없습니다.")
        if type(self.hardness) not in (int, float) or not isfinite(self.hardness) or self.hardness < 0:
            raise ValueError(f"{self.name}의 hardness는 0 이상의 유한한 초 단위 숫자여야 합니다.")
        if not 0 <= self.light <= 15:
            raise ValueError(f"{self.name} 블록의 밝기를 확인하세요.")
        object.__setattr__(self, "texture", MappingProxyType(dict(faces)))

    @property
    def icon(self) -> str:
        return self.texture[self.icon_face] if self.icon_face in self.texture else self.texture["all"]


DIRT = "textures/dirt.png"
GRASS_SIDE = "textures/grass_side.png"
OAK_LOG_TOP = "textures/oak_log_top.png"

# 잔디 옆면과 아랫면이 같은 흙 무늬를 쓰도록 두 이미지의 순서와 가중치를 맞춘다.
SOIL_PATTERNS = (
    (DIRT, GRASS_SIDE, 60),
    ("textures/dirt_pebbles.png", "textures/grass_side_pebbles.png", 25),
    ("textures/dirt_roots.png", "textures/grass_side_roots.png", 15),
)

# 기본 이미지 경로별로 월드에 표시할 (이미지, 가중치)를 등록한다.
TEXTURE_VARIANTS = {
    DIRT: tuple((soil, weight) for soil, _, weight in SOIL_PATTERNS),
    GRASS_SIDE: tuple((side, weight) for _, side, weight in SOIL_PATTERNS),
}

BLOCKS = {
    "dirt": BlockData("흙", {"all": DIRT}, hardness=0.5, tool="shovel"),
    "grass": BlockData(
        "잔디 블록",
        {"top": "textures/grass_top.png", "side": GRASS_SIDE, "bottom": DIRT},
        hardness=0.6, tool="shovel",
    ),
    "stone": BlockData("돌", {"all": "textures/stone.png"}, hardness=1.5, tool="pickaxe"),
    "oak_log": BlockData(
        "참나무 원목",
        {"top": OAK_LOG_TOP, "side": "textures/oak_log.png", "bottom": OAK_LOG_TOP},
        icon_face="top", hardness=2.0, tool="axe",
    ),
    "oak_planks": BlockData(
        "참나무 판자",
        {"all": "textures/oak_planks.png"},
        hardness=1.5,
        tool="axe",
    ),
    "oak_leaves": BlockData("참나무 잎", {"all": "textures/oak_leaves.png"}, hardness=0.2),
    "birch_log": BlockData(
        "자작나무 원목",
        {"all": "textures/birch_log_top.png", "side": "textures/birch_log.png"},
        icon_face="top", hardness=2.0, tool="axe",
    ),
    "birch_planks": BlockData(
        "자작나무 판자", {"all": "textures/birch_planks.png"}, hardness=1.5, tool="axe",
    ),
    "birch_leaves": BlockData("자작나무 잎", {"all": "textures/birch_leaves.png"}, hardness=0.2),
    "pine_log": BlockData(
        "소나무 원목",
        {"all": "textures/pine_log_top.png", "side": "textures/pine_log.png"},
        icon_face="top", hardness=2.0, tool="axe",
    ),
    "pine_planks": BlockData(
        "소나무 판자", {"all": "textures/pine_planks.png"}, hardness=1.5, tool="axe",
    ),
    "pine_leaves": BlockData("솔잎", {"all": "textures/pine_leaves.png"}, hardness=0.2),

    # 표토와 암석
    "sand": BlockData("모래", {"all": "textures/sand.png"}, hardness=0.5, tool="shovel"),
    "sandstone": BlockData("사암", {"all": "textures/sandstone.png"}, hardness=1.0, tool="pickaxe"),
    "gravel": BlockData("자갈", {"all": "textures/gravel.png"}, hardness=0.7, tool="shovel"),
    "clay": BlockData("점토", {"all": "textures/clay.png"}, hardness=0.6, tool="shovel"),
    "granite": BlockData("화강암", {"all": "textures/granite.png"}, hardness=1.8, tool="pickaxe"),
    "basalt": BlockData("현무암", {"all": "textures/basalt.png"}, hardness=2.0, tool="pickaxe"),

    # 광석을 채굴하면 광물 아이템이 하나씩 떨어진다.
    "coal_ore": BlockData("석탄 광석", {"all": "textures/coal_ore.png"},
                          hardness=2.0, tool="pickaxe", drop="coal"),
    "copper_ore": BlockData("구리 광석", {"all": "textures/copper_ore.png"},
                            hardness=2.3, tool="pickaxe", drop="raw_copper"),
    "iron_ore": BlockData("철 광석", {"all": "textures/iron_ore.png"},
                          hardness=2.5, tool="pickaxe", drop="raw_iron"),
    "gold_ore": BlockData("금 광석", {"all": "textures/gold_ore.png"},
                          hardness=3.0, tool="pickaxe", drop="raw_gold"),
    "crystal_ore": BlockData("수정 광석", {"all": "textures/crystal_ore.png"},
                             hardness=3.5, tool="pickaxe", drop="crystal_shard"),

    # 작업용 블록
    "crafting_table": BlockData(
        "제작대",
        {"top": "textures/crafting_table_top.png", "side": "textures/crafting_table_side.png",
         "bottom": "textures/oak_planks.png"},
        hardness=2.0, tool="axe",
    ),
    "furnace": BlockData(
        "화로",
        {"top": "textures/furnace_top.png", "side": "textures/furnace_side.png",
         "bottom": "textures/basalt.png"},
        hardness=3.0, tool="pickaxe",
    ),
}
