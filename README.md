# CUBERTY · 3D Voxel Game

A 3D voxel game inspired by Minecraft, developed using Python, Pygame-CE, and OpenGL.

[블록·아이템·제작법 추가하기](#content-guide) · [실행 방법](#installation) · [인벤토리 조작](ITEMS.md)

[![Download](https://img.shields.io/badge/Download-Windows%2064bit-2ea44f?style=for-the-badge&logo=windows)](https://github.com/koyoung1457-sketch/voxel_game/releases/latest/download/CUBERTY-Setup-x64.exe)

This project was created purely for learning and experimentation. It is a personal project and is not intended for commercial distribution.

## Screenshots

| 채굴 진행률 | 인벤토리와 제작법 |
| --- | --- |
| ![참나무 원목을 채굴하는 화면](images/mining.png) | ![소나무 판자 제작 화면](images/recipes.png) |

The current world generates terrain, ores and forests from a seed. [See the original hand-built map](images/readme_top.png).

## Features

- **3D Voxel Rendering** - Render textured voxel blocks using OpenGL.
- **Block Interaction** - Hold to mine blocks at different speeds, then collect and place them.
- **Crafting** - Move, split and combine stacks in the inventory and craft from a 2×2 grid.
- **Block Entities** - Broken blocks turn into small falling cube entities affected by gravity.
- **Player Movement** - First-person movement with jumping and gravity.
- **Collision Detection** - Collision detection between the player, blocks, and entities.
- **Raycasting** - DDA-based raycasting to detect blocks in the player's line of sight.
- **Texture System** - Different textures for different block types and faces.
- **Block Selection** - Highlight the block currently being targeted.

## Technologies Used

- Python
- Pygame-CE
- PyOpenGL
- OpenGL

## Controls

| Input | Action |
|:---|:---|
| W | Move forward |
| A | Move left |
| S | Move backward |
| D | Move right |
| Mouse | Look around |
| Space | Jump |
| Hold Left Mouse Button | Mine the targeted block until the progress bar fills |
| Right Mouse Button | Place a block, use a crafting table with an empty hand, or smelt raw metal at a furnace |
| 1–9 / Mouse wheel | Select a hotbar slot |
| E | Open or close the inventory |
| Left click / Drag in inventory | Move, merge or swap stacks |
| Right click in inventory | Pick up half or place one item |
| Shift + Left click in inventory | Transfer between bag and hotbar |
| Left click the crafting result | Craft once and store the result |
| Shift + Left click the crafting result | Craft as many batches as fit |
| Arrows beside 제작법 | Browse registered recipes |
| Q | Drop one item from the selected or hovered slot |
| Esc | Close inventory or exit the game when closed |

### 2×2 crafting

Press **E** and place one oak, birch or pine log in any crafting slot to make four matching planks.
Place one plank above another in either column to make four sticks. Different wood types can be combined.
Leave the other slots empty. Click the result to finish crafting.

Unused ingredients return to storage when you close the inventory. If storage is full, any leftovers stay in the crafting grid.

### 광물과 작업 블록

| 채굴한 광석 | 획득 아이템 | 사용처 |
| --- | --- | --- |
| 석탄 광석 | 석탄 1개 | 화로 제작과 제련 연료 |
| 철 광석 | 철 원석 1개 | 철 주괴 제련 |
| 구리 광석 | 구리 원석 1개 | 구리 주괴 제련 |
| 금 광석 | 금 원석 1개 | 금 주괴 제련 |
| 수정 광석 | 수정 조각 1개 | 수정 덩어리와 생명 코어 제작 |

- **제작대**는 2×2 네 칸에 판자를 하나씩 놓아 만든다. 다른 종류의 판자도 섞어 쓸 수 있다. 설치한 뒤 빈 핫바 칸을 선택하고 우클릭하면 기존 2×2 제작 화면이 열린다.
- **화로**는 오른쪽 아래 칸에 석탄을 놓고 나머지 세 칸에 돌을 놓아 만든다. 인벤토리에 석탄이 있는 상태에서 원석을 손에 들고 설치한 화로를 우클릭한다. 원석 1개와 석탄 1개를 써서 해당 금속의 주괴 1개를 즉시 얻는다.
- **생명 코어**는 수정 조각 16개로 만든다. 조각을 네 칸에 4개씩 놓고 결과를 Shift + 좌클릭하면 수정 덩어리 4개가 나온다. 덩어리를 한 칸에 1개씩 놓고 다시 제작한다. 코어는 보관할 수 있는 아이템이며 현재 우클릭해도 소모되거나 블록을 변화시키지 않는다.

| 제작대와 화로 | 생명 코어 제작 |
| --- | --- |
| ![작업 블록과 광물 아이템 예시](images/stations.png) | ![수정 덩어리 4개를 놓은 2×2 제작 칸](images/life_core.png) |

<a id="content-guide"></a>

## 블록·아이템·제작법 추가하기

아래 예제는 **돌 4개로 돌벽돌 4개를 만들고, 돌벽돌을 채굴하면 돌 조각 1개가 떨어지는 과정**을 구현한다.
기존 텍스처를 사용하므로 새 그림 없이 시험할 수 있다. 세 파일의 딕셔너리 안에 해당 항목을 추가하고 게임을 다시 실행한다.

| 추가할 내용 | 수정할 곳 | 예제 ID |
| --- | --- | --- |
| 월드에 설치할 블록 | [blocks.py](blocks.py)의 `BLOCKS` | `stone_bricks` |
| 재료, 도구, 소환 알 | [items.py](items.py)의 `EXTRA_ITEMS` | `stone_chip` |
| 재료 배치와 제작 결과 | [recipes.py](recipes.py)의 `RECIPES` | `stone_bricks_from_stone` |
| 화로에서 제련할 원석과 주괴 | [recipes.py](recipes.py)의 `SMELTING` | `"raw_iron": "iron_ingot"` |

표시 이름은 한글을 써도 된다. 코드에서는 고유한 ID를 사용한다. 같은 딕셔너리에 같은 키를 두 번 쓰면 Python이 마지막 값만 남기므로 기존 키부터 확인한다.

### 1. 블록과 채굴 시간

`blocks.py`의 `BLOCKS = { ... }` 안에 넣는다. 설치용 아이템과 아이콘은 같은 ID로 자동 등록된다.

```python
"stone_bricks": BlockData(
    "돌벽돌",
    {"all": "textures/stone.png"},
    hardness=1.8,
    tool="pickaxe",
    drop="stone_chip",
),
```

`drop="stone_chip"`을 사용하면 아래 2단계의 아이템도 등록해야 한다. 블록 자체가 떨어지게 하려면 `drop` 줄을 생략한다.

**채굴 시간은 `hardness` 값과 같은 초 단위다.** 마우스 왼쪽 버튼을 누른 채 같은 블록을 조준하면 진행률이 오른다.
버튼을 놓거나, 다른 블록을 조준하거나, 사거리 밖으로 이동하거나, 인벤토리를 열면 진행률이 초기화된다.
계속 누르고 있으면 다음 블록을 처음부터 채굴한다.

| 예시 | 잎 | 흙 | 돌 | 원목 | 수정 광석 |
| --- | --- | --- | --- | --- | --- |
| `hardness` | 0.2 | 0.5 | 1.5 | 2.0 | 3.5 |
| 채굴 시간 | 0.2초 | 0.5초 | 1.5초 | 2초 | 3.5초 |

| `BlockData` 옵션 | 설정 방법 |
| --- | --- |
| `hardness` | 기본값은 1.0이다. 0은 첫 채굴 갱신에서 즉시 파괴된다. 음수와 무한대는 허용하지 않는다. |
| `texture`, `icon_face` | 한 장이면 `{"all": "textures/stone.png"}`를 쓴다. 면별로 다르면 `top`, `side`, `bottom`을 지정한다. `icon_face="top"`으로 윗면을 아이콘에 쓸 수 있다. |
| `max_stack`, `drop` | 한 칸의 최대 수량은 기본 64개다. `drop`에는 등록된 아이템 ID를 쓴다. |
| `solid`, `transparent` | 각각 충돌 여부와 인접한 블록의 면을 가릴지 결정한다. 반투명 효과는 별도 렌더링이 필요하다. |
| `tool`, `light` | 권장 도구와 밝기 정보를 기록한다. 현재 도구별 속도 보정과 발광 효과는 적용되지 않는다. |

블록 각 면, 아이템 아이콘, 몹 각 면은 **64×64 픽셀 PNG**로 만든다. 아이템의 배경은 투명하게 둔다.
파일은 `textures/` 아래에 저장하고 프로젝트 루트 기준 경로를 쓴다. 전체 화면에 표시하는 타이틀 배경은 원본 해상도를 유지한다.
블록을 등록하면 설치할 수 있고, 제작하려면 3단계에서 제작법을 연결한다.
자연 생성은 [terrain.py](terrain.py)의 `_column()`이나 `ORES`, 나무는 [trees.py](trees.py)에서 따로 지정한다.

**한 블록에 여러 무늬를 쓰려면** [blocks.py](blocks.py)의 `TEXTURE_VARIANTS`에 기본 이미지 경로를 키로 두고 `(이미지 경로, 가중치)`를 나열한다.
월드 시드와 블록 좌표로 무늬를 정하므로 같은 자리에 다시 설치해도 무늬가 같다. 아이콘과 떨어진 블록은 기본 그림을 쓴다.

흙과 잔디는 `SOIL_PATTERNS`에 `(흙 그림, 잔디 옆면 그림, 가중치)`를 한 쌍으로 등록한다.
기본 흙 60%, 잔자갈 25%, 실뿌리 15%이며, 잔디 옆면과 아랫면은 같은 종류의 흙을 쓴다.
새 잔디 옆면은 해당 흙 그림의 위쪽 24픽셀에 풀잎과 뿌리를 겹치고, 아래 40픽셀은 흙과 동일하게 유지하면 밑의 흙 블록과 자연스럽게 이어진다.

**블록 모서리의 둥근 정도**는 [block_mesh.py](block_mesh.py)의 `ROUND_RADIUS`로 조절한다.
기본 반지름은 한 변의 18%인 `0.18`이다. `0`으로 설정하고 게임을 다시 실행하면 직각으로 돌아간다.
두 면이 드러난 바깥 모서리를 둥글게 그린다. 한 평면에서 블록 세 개가 ㄱ자로 놓이고 세 블록의 면이 모두 드러나면 안쪽 모서리도 곡면으로 잇는다.
대각선의 빈칸을 채우면 평면으로 돌아간다. 충돌·설치·채굴 판정은 기존 격자를 유지한다.

### 2. 일반 아이템

`items.py`의 `EXTRA_ITEMS = { ... }` 안에 넣는다. 블록 ID와 겹치지 않게 한다.

```python
"stone_chip": ItemData(
    "돌 조각", "textures/gravel.png", ItemType.MATERIAL, max_stack=64,
),
```

- `ItemType.MATERIAL`은 막대기처럼 쌓거나 제작에 쓰는 재료다.
- `ItemType.TOOL`은 도구다. 한 칸에 한 개만 넣으려면 `max_stack=1`을 지정한다. 사용 동작은 [player.py](player.py)의 `use_item()`에 연결한다.
- `ItemType.SPAWN_EGG`는 소환 알이다. `mob="follower"`처럼 [mob.py](mob.py)의 `MOB_TYPES`에 등록된 ID를 지정한다.
- `ItemType.BLOCK`은 `BLOCKS`에서 자동으로 생성되므로 `EXTRA_ITEMS`에는 넣지 않는다.

### 3. 제작법

`recipes.py`의 `RECIPES = { ... }` 안에 넣는다. 등록 순서대로 인벤토리의 **제작법** 목록에 표시된다.
목록 옆 화살표로 페이지를 넘기고, 각 항목에 마우스를 올리면 재료별 위치를 볼 수 있다.

```python
"stone_bricks_from_stone": RecipeData(
    pattern=[
        ["stone", "stone"],
        ["stone", "stone"],
    ],
    output="stone_bricks",
    count=4,
),
```

- `pattern`의 안쪽 리스트 하나가 가로 한 줄이다. 각 행은 같은 길이로 작성하며 가로·세로가 각각 1~2칸이어야 한다.
- 재료 한 칸당 한 번에 1개를 쓴다. 칸에 10개를 쌓으면 그 칸에서 최대 10회분을 쓸 수 있다.
- `output`은 결과 아이템 ID다. `count`는 한 번에 얻는 수량이며 기본값은 1이다. 결과물 한 묶음의 최대 수량까지 지정할 수 있다.
- `None`은 비워 둘 칸이다. 바깥쪽 빈 행과 열은 무시하므로 작은 조합은 어느 위치에 놓아도 된다. 방향, 안쪽 빈칸과 추가 재료는 구분한다.

| 배치 | `pattern` 값 |
| --- | --- |
| 원목 한 개 | `[["oak_log"]]` |
| 판자 두 개를 세로로 배치 | `[[PLANKS], [PLANKS]]` |
| 돌 두 개를 가로로 배치 | `[["stone", "stone"]]` |
| 왼쪽 위에 돌, 오른쪽 아래에 막대기 | `[["stone", None], [None, "stick"]]` |

**여러 종류를 허용하는 재료**는 `RECIPES` 위에서 `IngredientGroup`으로 묶는다. 아래는 이미 등록된 판자 그룹과 막대기 제작법이다.

```python
PLANKS = IngredientGroup("판자", ("oak_planks", "birch_planks", "pine_planks"))

# RECIPES 안의 기존 항목과 같은 제작법
RecipeData([[PLANKS], [PLANKS]], "stick", 4)
```

`PLANKS`는 따옴표 없이 쓴다. 각 칸은 그룹 안에서 독립적으로 선택하므로 서로 다른 나무의 판자를 섞어도 된다.
새 판자를 막대기 재료로 허용하려면 그 ID를 그룹에 추가한다.
동일한 배치로 두 제작법이 성립하면 시작 시 충돌한 두 제작법 ID를 알려준다. 미등록 ID, 잘못된 수량과 빈 조합도 검사한다.

**화로 제련**은 같은 파일의 `SMELTING`에 `"원석 ID": "주괴 ID"` 한 쌍을 등록한다.
두 아이템을 먼저 `EXTRA_ITEMS`에 재료로 등록한다. 제련은 선택한 핫바에서 원석을, 가방이나 핫바에서 석탄을 가져온다. 석탄이 부족하거나 제련 후 주괴를 넣을 칸이 없으면 둘 다 소모하지 않는다.

### 4. 게임에서 확인하기

1. 게임을 재시작하고 **E**를 누른다. 기본 핫바 3번의 돌 5개를 좌클릭으로 든다.
2. 2×2 제작 칸 네 곳에 우클릭으로 돌을 1개씩 놓는다. 결과 칸의 돌벽돌 4개를 좌클릭해서 받는다.
3. 인벤토리를 닫고 돌벽돌을 선택해 우클릭으로 설치한다. 같은 블록을 1.8초 동안 채굴한 뒤 떨어진 돌 조각을 줍는다.
4. 제작법이 보이지 않으면 파일 저장 여부와 실행 중인 프로젝트 경로를 확인한다. 시작할 때 오류가 발생하면 메시지에 나온 ID와 배치를 확인한다.

바로 시험할 아이템은 [player.py](player.py)의 `Player.__init__`에서 기본 아이템 지급 반복문 **아래**에 `self.inventory.add("stone_bricks", 4)`를 한 줄 추가해 받을 수도 있다.
시험 후에는 해당 줄을 지운다. 더 자세한 인벤토리 API는 [ITEMS.md](ITEMS.md)에 있다.

프로젝트 루트에서 다음 명령으로 등록, 채굴 시간, 제작 결과와 인벤토리 동작을 검사한다.

```bash
python -m unittest discover -s test -v
```

## Installation

### Requirements

- Python 3.12 (tested)
- Pygame-CE
- PyOpenGL
- NumPy

### Setup

If you need a local copy, clone the repository first. If you already have a ZIP, extract it and open the folder containing `main.py`.

```bash
git clone https://github.com/koyoung1457-sketch/voxel_game
cd voxel_game
```

Install the dependencies and launch the game from the project directory.

```bash
python -m pip install pygame-ce PyOpenGL numpy
python main.py
```

## Project Structure

```text
.
├── main.py          # Entry point
├── game.py          # Title, loading and world creation
├── gameplay.py      # Controls, mining and frame updates
├── player.py        # Player movement, physics, and inventory
├── camera.py        # Camera settings
├── world.py         # World and block management
├── terrain.py       # Terrain and ore generation
├── trees.py         # Tree generation
├── block.py         # Block class
├── blocks.py        # Block types and texture definitions
├── items.py         # Item definitions and stacks
├── recipes.py       # Recipe definitions and ingredient groups
├── crafting.py      # Pattern matching and crafting
├── inventory.py     # Storage and item transfers
├── inventory_ui.py  # Inventory and recipe browser
├── UI.py            # Hotbar and mining progress
├── entity.py        # Block entity physics and collision
├── raycast.py       # DDA-based raycasting
├── rendering.py     # OpenGL rendering
├── block_mesh.py    # Rounded edges, inner corners and block outlines
├── texture.py       # Texture loading and management
├── rect3.py         # 3D collision rectangles
├── math3.py         # 3D mathematical operations
├── textures/        # Block textures
└── images/          # README images
```

## Development Status

This project is currently under development.

More features and improvements may be added in the future.
