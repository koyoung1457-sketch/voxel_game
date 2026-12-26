"""블록 하나당 한 번만 등록한다. 블록 아이템은 items.py에서 자동 생성한다."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True)
class BlockData:
    name: str
    texture: Mapping[str, str]
    icon_face: str = "side"
    max_stack: int = 64
    drop: str | None = None  # 생략하면 자기 자신을 드롭한다.
    hardness: float = 1.0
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
        if self.hardness < 0 or not 0 <= self.light <= 15:
            raise ValueError(f"{self.name} 블록의 강도 또는 밝기를 확인하세요.")
        object.__setattr__(self, "texture", MappingProxyType(dict(faces)))

    @property
    def icon(self) -> str:
        return self.texture[self.icon_face] if self.icon_face in self.texture else self.texture["all"]


DIRT = "textures/dirt.png"
OAK_LOG_TOP = "textures/oak_log_top.png"

BLOCKS = {
    "dirt": BlockData("흙", {"all": DIRT}, hardness=0.5, tool="shovel"),
    "grass": BlockData(
        "잔디 블록",
        {"top": "textures/grass_top.png", "side": "textures/grass_side.png", "bottom": DIRT},
        hardness=0.6, tool="shovel",
    ),
    "stone": BlockData("돌", {"all": "textures/stone.png"}, hardness=1.5, tool="pickaxe"),
    "oak_log": BlockData(
        "참나무 원목",
        {"top": OAK_LOG_TOP, "side": "textures/oak_log.png", "bottom": OAK_LOG_TOP},
        icon_face="top", hardness=2.0, tool="axe",
    ),
}
