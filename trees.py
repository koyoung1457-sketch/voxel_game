"""시드와 지형에 따라 숲을 만들고, 나무 한 그루씩 공간을 검사한다."""
import random


CELL = 6            # 한 구역 안에서 후보 위치를 하나 고른다.
SPAWN_RADIUS = 7    # 시작 지점 주변에는 나무를 심지 않는다.


def _tree_blocks(x, y, z, species, rng):
    """지면 y의 바로 위부터 줄기를 놓고, 꼭대기 기준 층별로 잎을 만든다."""
    if species == "pine":
        height = rng.randint(6, 8)
        layers = [(-4, 2), (-3, 1), (-2, 2), (-1, 1), (0, 1), (1, 0), (2, 0)]
    elif species == "birch":
        height = rng.randint(5, 7)
        layers = [(-2, 1), (-1, 2), (0, 1), (1, 1), (2, 0)]
    else:
        height = rng.randint(4, 6)
        layers = [(-1, 2), (0, 2), (1, 1), (2, 1)]

    top = y + height
    blocks = {(x, level, z): species + "_log" for level in range(y + 1, top + 1)}
    for offset, width in layers:
        for dx in range(-width, width + 1):
            for dz in range(-width, width + 1):
                corner = width and abs(dx) == abs(dz) == width
                if corner and (species == "pine" or offset == layers[-1][0] or rng.random() < 0.72):
                    continue
                pos = (x + dx, top + offset, z + dz)
                blocks.setdefault(pos, species + "_leaves")
    return blocks


def generate_trees(world, heights, radius, seed, on_progress=None):
    # 구역마다 별도 난수를 써서 앞쪽 후보가 탈락해도 나머지 위치는 유지한다.
    cells = range(-radius // CELL, radius // CELL + 1)
    for i, gx in enumerate(cells, 1):
        for gz in cells:
            rng = random.Random(f"trees:{seed}:{gx}:{gz}")
            x = gx * CELL + rng.randrange(CELL)
            z = gz * CELL + rng.randrange(CELL)
            if max(abs(x), abs(z)) + 2 > radius or x*x + z*z < SPAWN_RADIUS**2:
                continue
            y = heights[x, z]
            if world.get_kind((x, y, z)) != "grass":
                continue
            if any(abs(heights[x + dx, z + dz] - y) > 1
                   for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                continue
            if rng.random() > 0.65:
                continue
            if y >= 9:
                species = "pine"
            else:
                species = "birch" if rng.random() < 0.36 else "oak"

            tree = _tree_blocks(x, y, z, species, rng)
            # 줄기와 수관이 모두 들어갈 때만 심는다. 먼저 생성된 블록은 덮지 않는다.
            if any(world.has(pos) for pos in tree):
                continue
            for pos, kind in tree.items():
                world.add(pos, kind)
        if on_progress is not None:
            on_progress(i / len(cells))
