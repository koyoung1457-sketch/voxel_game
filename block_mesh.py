"""청크와 선택 윤곽선이 함께 사용하는 블록 표면. 한 블록의 한 변은 1이다."""
from functools import lru_cache
from itertools import product
from math import cos, hypot, pi, sin, tan

import numpy as np

from blocks import BLOCKS


# 블록 한 변을 기준으로 한 반지름. 0은 각진 블록으로 표시한다.
ROUND_RADIUS = 0.5
'''
if not 0 <= ROUND_RADIUS < 0.5:
    raise ValueError("ROUND_RADIUS는 0 이상 0.5 미만이어야 합니다.")
'''

# ±1, ±2, ±3은 각각 X, Y, Z축의 양쪽 면이다.
OFFSETS = {
    1: (1, 0, 0), -1: (-1, 0, 0),
    2: (0, 1, 0), -2: (0, -1, 0),
    3: (0, 0, 1), -3: (0, 0, -1),
}
# 기존 텍스처의 U, V 방향을 유지한다. 값은 좌표의 인덱스다.
UV_AXES = {1: (2, 1), 2: (0, 2), 3: (0, 1)}

# 맞닿는 두 블록이 모서리에서 같은 정점을 갖도록 모든 면에서 같은 간격을 쓴다.
_INNER = 0.5 - ROUND_RADIUS
_MID = _INNER + ROUND_RADIUS * tan(pi / 8)
_GRID = (-0.5, -_MID, -_INNER, _INNER, _MID, 0.5) if ROUND_RADIUS else (-0.5, 0.5)
_N = len(_GRID)
_indices = np.arange(_N * _N, dtype=np.uint32).reshape(_N, _N)


def _quads(grid):
    return np.stack((grid[:-1, :-1], grid[:-1, 1:],
                     grid[1:, 1:], grid[1:, :-1]), axis=-1).reshape(-1, 4)


QUADS = _quads(_indices).ravel()
PERIMETER = np.concatenate((_indices[0, :-1], _indices[:-1, -1],
                            _indices[-1, :0:-1], _indices[:0:-1, 0]))
# 곡선의 다섯 점과 원래 직각의 다섯 점 사이를 잇는 네 조각.
CAP_QUADS = np.array([(i, i + 1, i + 3, i + 2) for i in range(0, 8, 2)], dtype=np.uint32).ravel()

# ㄱ자 안쪽은 평면 한 줄과 90도 원호 다섯 줄로 두 팔의 곡면을 잇는다.
_ARC = tuple((sin(i * pi / 8), cos(i * pi / 8)) for i in range(5))
_TURN = np.arange((len(_ARC) + 1) * len(_ARC), dtype=np.uint32).reshape(-1, len(_ARC))
_TURN_OUTLINE = np.concatenate((_TURN[2:, 0], _TURN[-2:1:-1, -1]))


def _offset(pos, face):
    x, y, z = pos
    dx, dy, dz = OFFSETS[face]
    return x + dx, y + dy, z + dz


@lru_cache(maxsize=192)
def _turn_candidates(face, visible):
    u, v = UV_AXES[abs(face)]
    return tuple((a, b) for a, b in product((-1, 1), repeat=2)
                 if (u + 1) * a not in visible and (v + 1) * b not in visible)


def inner_corners(world, pos, face, visible):
    """한 평면의 2×2 중 세 칸이 차 있고 세 면 모두 드러난 꺾임을 찾는다."""
    if not ROUND_RADIUS:
        return ()
    u, v = UV_AXES[abs(face)]
    turns = []
    for a, b in _turn_candidates(face, visible):
        along_u = _offset(pos, (u + 1) * a)
        along_v = _offset(pos, (v + 1) * b)
        if (not world.has(_offset(along_u, (v + 1) * b))
                and not world.has(_offset(along_u, face))
                and not world.has(_offset(along_v, face))):
            turns.append((a, b))
    return tuple(turns)


@lru_cache(maxsize=64)
def _end_checks(visible):
    """두 면이 열리고 한 면이 막힌 꼭짓점에서, 옆 블록의 노출 상태를 확인할 위치."""
    checks = []
    for corner in product((1, -1), (2, -2), (3, -3)):
        closed = [face for face in corner if face not in visible]
        if len(closed) == 1:
            end = closed[0]
            u, v = UV_AXES[abs(end)]
            checks.append((end, corner[u], corner[v]))
    return checks


def visible_faces(world, pos, kind):
    x, y, z = pos
    visible = set()
    for face, (dx, dy, dz) in OFFSETS.items():
        other = world.get_kind((x + dx, y + dy, z + dz))
        if other is None or (other != kind and BLOCKS[other].transparent):
            visible.add(face)
    return frozenset(visible)


def edge_caps(world, pos, visible):
    """모서리가 끊기는 곳에서만 이웃의 가려진 면 중 곡선 밖의 작은 부분을 노출한다."""
    if not ROUND_RADIUS:
        return
    for end, u, v in _end_checks(visible):
        neighbor = _offset(pos, end)
        along_u = _offset(neighbor, u)
        solid_u = world.has(along_u)
        solid_v = world.has(_offset(neighbor, v))
        if not (solid_u or solid_v):
            continue
        # 한 방향만 막히고 다른 팔의 면까지 열리면 가운데 블록이 곡면을 맡는다.
        if solid_u != solid_v and not world.has(_offset(along_u, v)):
            continue
        yield neighbor, -end, u, v


def _light(normal, shaded):
    # 평면에서 쓰던 방향별 밝기를 곡면의 법선에 맞춰 보간한다.
    top = 0.70 if shaded else 1.0
    nx, ny, nz = normal
    light = 0.79 * nx**2 + (top if ny > 0 else 0.58) * ny**2 + 0.92 * nz**2
    return light + 0.12 * (1.0 - sum(n**4 for n in normal))


def _round_vertex(point, visible):
    # 노출된 축만 안쪽 상자에서 바깥으로 투영하면 두 면은 원통, 세 면은 구면이 된다.
    corner = tuple(i if p > 0 else -i for i, p in enumerate(point, 1))
    delta = [p - min(_INNER, max(-_INNER, p)) if side in visible else 0.0
             for p, side in zip(point, corner)]
    length = hypot(*delta)
    normal = [d / length for d in delta]
    vertex = tuple(p - d + ROUND_RADIUS * n for p, n, d in zip(point, normal, delta))
    return vertex, normal


@lru_cache(maxsize=16)
def face_quads(turns=()):
    """각 안쪽 모서리의 기존 사각형 네 개를 빼고 연결 곡면을 넣는다."""
    if not turns:
        return QUADS
    cells = QUADS.reshape(-1, 4)
    patches = []
    for i, (a, b) in enumerate(turns):
        center = _indices[-2 if b > 0 else 1, -2 if a > 0 else 1]
        cells = cells[~(cells == center).any(axis=1)]
        patch = _TURN[:, ::-1] if a == b else _TURN
        patches.append(_quads(patch) + _indices.size + i * _TURN.size)
    return np.concatenate([cells, *patches]).ravel()


@lru_cache(maxsize=16)
def face_outline(turns=()):
    """선택 윤곽선도 꺾이는 곳에서 양쪽 블록과 만나는 원호를 따른다."""
    if not turns:
        return PERIMETER
    outline = []
    for side, signs in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        corner = side * (_N - 1)
        if signs in turns:
            start = _indices.size + turns.index(signs) * _TURN.size
            arc = _TURN_OUTLINE if side % 2 == 0 else _TURN_OUTLINE[::-1]
            outline.extend(start + arc)
        else:
            outline.extend(PERIMETER[[corner - 1, corner, corner + 1]])
        outline.extend(PERIMETER[corner + 2:corner + _N - 2])
    return np.asarray(outline)


def _turn_vertices(face, a, b, shaded):
    """바깥 모서리와 같은 단면을 안쪽 모서리 주위로 90도 회전시킨다."""
    u, v = UV_AXES[abs(face)]
    axis = abs(face) - 1
    sign = 1 if face > 0 else -1
    light = _light(OFFSETS[face], shaded)
    for s, t in ((0.5, _INNER), (_MID, _INNER), (_INNER, _INNER), (_INNER, _MID), (_INNER, 0.5)):
        point = [coord * 0.5 for coord in OFFSETS[face]]
        point[u], point[v] = a * s, b * t
        yield (point[u] + 0.5, point[v] + 0.5, light, light, light, *point)

    for step, (slope, height) in enumerate(_ARC):
        radius = ROUND_RADIUS * (1.0 - slope)
        uv_radius = ROUND_RADIUS * (1.0 - step / (len(_ARC) - 1))
        for du, dv in _ARC:
            point = [0.0] * 3
            point[axis] = sign * (_INNER + ROUND_RADIUS * height)
            point[u], point[v] = a * (0.5 - radius * du), b * (0.5 - radius * dv)
            normal = [0.0] * 3
            normal[axis], normal[u], normal[v] = sign * height, a * du * slope, b * dv * slope
            light = _light(normal, shaded)
            yield (0.5 + a * (0.5 - uv_radius * du), 0.5 + b * (0.5 - uv_radius * dv),
                   light, light, light, *point)


@lru_cache(maxsize=2048)
def face_mesh(face, visible, shaded=False, turns=()):
    """월드 위치와 무관한 UV, 색상, 정점을 OpenGL의 T2F_C3F_V3F 순서로 돌려준다."""
    u_axis, v_axis = UV_AXES[abs(face)]
    vertices = []
    for v, u in product(_GRID, repeat=2):
        point = [coord * 0.5 for coord in OFFSETS[face]]
        point[u_axis], point[v_axis] = u, v
        vertex, normal = _round_vertex(point, visible) if ROUND_RADIUS else (point, OFFSETS[face])
        light = _light(normal, shaded)
        vertices.append((u + 0.5, v + 0.5, light, light, light, *vertex))
    for a, b in turns:
        vertices.extend(_turn_vertices(face, a, b, shaded))
    mesh = np.array(vertices, dtype=np.float32)
    mesh.flags.writeable = False
    return mesh


@lru_cache(maxsize=48)
def cap_mesh(face, u, v, shaded=False):
    """받치는 면과 같은 UV로 모서리의 둥근 단면과 직각 사이를 채운다."""
    u_axis, v_axis = UV_AXES[abs(face)]
    light = _light(OFFSETS[face], shaded)
    vertices = []
    for a, b in ((0.5, _INNER), (0.5, _MID), (0.5, 0.5), (_MID, 0.5), (_INNER, 0.5)):
        point = [coord * 0.5 for coord in OFFSETS[face]]
        point[u_axis] = a if u > 0 else -a
        point[v_axis] = b if v > 0 else -b
        curved, _ = _round_vertex(point, (u, v))
        for vertex in (point, curved):
            vertices.append((vertex[u_axis] + 0.5, vertex[v_axis] + 0.5,
                             light, light, light, *vertex))
    mesh = np.array(vertices, dtype=np.float32)
    mesh.flags.writeable = False
    return mesh
