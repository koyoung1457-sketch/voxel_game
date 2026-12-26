"""Deterministic height-map terrain generation for the voxel world."""

import math
import random

from trees import generate_trees


def _hash_grid(x, z, seed):
    """Return a repeatable pseudo-random value in [-1, 1] for a grid point."""
    value = math.sin(x * 127.1 + z * 311.7 + seed * 74.7) * 43758.5453
    return (value - math.floor(value)) * 2.0 - 1.0


def _smooth(t):
    return t * t * (3.0 - 2.0 * t)


def value_noise(x, z, scale, seed):
    """Bilinearly interpolate smooth random values on a coarse grid."""
    gx, gz = x / scale, z / scale
    x0, z0 = math.floor(gx), math.floor(gz)
    tx, tz = _smooth(gx - x0), _smooth(gz - z0)
    a = _hash_grid(x0, z0, seed) * (1 - tx) + _hash_grid(x0 + 1, z0, seed) * tx
    b = _hash_grid(x0, z0 + 1, seed) * (1 - tx) + _hash_grid(x0 + 1, z0 + 1, seed) * tx
    return a * (1 - tz) + b * tz


def terrain_height(x, z, seed=0):
    """Compute the surface block y coordinate from global x/z coordinates."""
    broad = value_noise(x, z, 36, seed) * 7
    medium = value_noise(x, z, 16, seed + 1) * 3
    detail = value_noise(x, z, 7, seed + 2) * 1.2
    return max(2, int(round(7 + broad + medium + detail)))


def _column(x, z, height, seed):
    """높이와 주변 지형에 따라 지표면, 흙층, 암석층을 정한다."""
    soil = value_noise(x, z, 7, seed + 81)
    rock = value_noise(x, z, 10, seed + 94)
    base = "granite" if rock > 0.42 else "basalt" if rock < -0.42 else "stone"
    if x*x + z*z >= 36:
        if height <= 4 and soil > 0.32:
            return "sand", "sandstone", base
        if height <= 5 and soil < -0.48:
            return "clay", "clay", base
        if height >= 10 and abs(rock) > 0.6:
            return base, base, base
        if abs(soil) > 0.66:
            return "gravel", "gravel", base
    return "grass", "dirt", base


# 광석 ID, 최소 매장 깊이, 광맥 시도당 지표 칸 수, 최대 길이
ORES = (
    ("coal_ore", 2, 28, 7),
    ("copper_ore", 3, 40, 6),
    ("iron_ore", 4, 48, 5),
    ("gold_ore", 6, 80, 4),
    ("crystal_ore", 8, 100, 3),
)
ROCKS = {"stone", "granite", "basalt"}


def _generate_ores(world, heights, radius, seed, on_progress):
    for index, (kind, depth, spacing, size) in enumerate(ORES, 1):
        rng = random.Random(f"{kind}:{seed}")
        for _ in range(len(heights) // spacing):
            x, z = rng.randint(-radius, radius), rng.randint(-radius, radius)
            ceiling = heights[x, z] - depth
            if ceiling < 0:
                continue
            y = rng.randint(0, ceiling)
            for _ in range(rng.randint(2, size)):
                pos = (x, y, z)
                if y < 0 or y + depth > heights.get((x, z), -1):
                    break
                if world.get_kind(pos) not in ROCKS:
                    break
                world.add(pos, kind)
                dx, dy, dz = rng.choice(((1, 0, 0), (-1, 0, 0), (0, 0, 1),
                                         (0, 0, -1), (0, 1, 0), (0, -1, 0)))
                x, y, z = x + dx, y + dy, z + dz
        on_progress(index / len(ORES))


def generate_terrain(world, radius=48, seed=0, on_progress=None):
    """지형, 광맥, 숲 순서로 생성한다. 높이 지도는 생성 중에만 보관한다."""
    def report(progress):
        if on_progress is not None:
            on_progress(progress)

    heights = {}
    for i, x in enumerate(range(-radius, radius + 1), 1):
        for z in range(-radius, radius + 1):
            surface = terrain_height(x, z, seed)
            heights[x, z] = surface
            top, soil, base = _column(x, z, surface, seed)
            for y in range(surface + 1):
                if y == surface:
                    kind = top
                elif y >= surface - 3:
                    kind = soil
                else:
                    kind = base
                world.add((x, y, z), kind)
        report(0.8 * i / (2 * radius + 1))

    _generate_ores(world, heights, radius, seed, lambda p: report(0.8 + 0.1 * p))
    generate_trees(world, heights, radius, seed, lambda p: report(0.9 + 0.1 * p))
