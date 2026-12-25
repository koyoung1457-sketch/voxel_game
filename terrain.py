"""Deterministic height-map terrain generation for the voxel world."""

import math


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


def generate_terrain(world, radius=48, seed=0, on_progress=None):
    """Fill a square area centered on the origin with grass, dirt, and stone."""
    for x in range(-radius, radius + 1):
        for z in range(-radius, radius + 1):
            surface = terrain_height(x, z, seed)
            for y in range(surface + 1):
                if y == surface:
                    kind = "grass"
                elif y >= surface - 3:
                    kind = "dirt"
                else:
                    kind = "stone"
                world.add((x, y, z), kind)
        if on_progress is not None:
            on_progress((x + radius + 1) / (2 * radius + 1))
