# CUBERTY 블록과 아이템 추가하기

## 블록

`blocks.py`의 `BLOCKS`에 한 항목을 추가하고 게임을 다시 실행한다.
예를 들어 프로젝트에 있는 판자 그림은 다음과 같이 사용할 수 있다.

```python
"oak_planks": BlockData(
    "참나무 판자",
    {"all": "textures/oak_planks.png"},
    hardness=1.5,
    tool="axe",
),
```

같은 ID의 설치용 아이템과 아이콘이 자동으로 등록된다. 등록만으로 지형이나 시작 핫바에 생기지는 않는다.
게임에서 확인하려면 위 항목을 등록한 뒤 `Player.__init__`의 시작 아이템 지급 코드 아래에
`self.inventory.add("oak_planks", 5)`를 추가한다.

- 면마다 그림이 다르면 `all` 대신 `top`, `side`, `bottom`을 모두 지정한다. 아이콘은 기본적으로 옆면이고 `icon_face="top"`으로 윗면을 선택할 수 있다.
- `drop`을 생략하면 파괴한 블록과 같은 아이템이 떨어진다. 다른 아이템을 떨어뜨리려면 등록된 ID를 지정한다.
- `solid`는 충돌 판정에 쓰인다. `transparent`는 인접한 다른 블록의 면을 가릴지 결정한다. 반투명 렌더링은 별도 구현이 필요하다.
- `hardness`, `tool`, `light`는 향후 채굴과 조명에 사용할 값이다. 현재는 클릭 즉시 채굴한다.

## 일반 아이템

`items.py`의 `EXTRA_ITEMS`에는 블록과 겹치지 않는 ID를 쓴다.
아래 예시는 별도로 아이콘을 준비해야 한다. 그림이 없으면 체크무늬로 표시된다.

```python
"stick": ItemData("막대기", "textures/stick.png", ItemType.MATERIAL),
"wooden_pickaxe": ItemData("나무 곡괭이", "textures/wooden_pickaxe.png", ItemType.TOOL, max_stack=1),
```

재료와 도구는 수집할 수 있고, 우클릭해도 블록으로 설치되거나 소모되지 않는다.
소환 알은 `ItemType.SPAWN_EGG`로 등록하고 `mob.py`의 `MOB_TYPES`에 있는 몹 ID를 지정한다.
예를 들어 Follower 소환 알의 설정은 `mob="follower"`다.

## 수량 관리

`ItemData`는 모든 슬롯이 공유하는 정보이고, `ItemStack`은 한 칸에 든 ID와 수량이다.
월드 바닥에는 `entity.DroppedItem`이 놓인다.

```python
inv = world.player.inventory
added = inv.add("stone", 10)
total = inv.count("stone")
enough = inv.has("stone", 3)
removed = inv.remove("stone", 3)
```

`add`와 `remove`는 요청한 수량을 전부 처리할 수 있을 때만 변경하고 성공 여부를 반환한다.
설치나 소환은 선택한 칸에서만 `player.selected_stack.consume()`으로 1개를 차감한다.
빈 슬롯은 `kind=None`, `count=0`이다.

프로젝트 폴더에서 `python -m unittest discover -s test`로 등록과 수량 처리를 검사할 수 있다.
