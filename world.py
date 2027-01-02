import math
from itertools import combinations

from blocks import BLOCKS
from mob import Follower
from player import Player
from terrain import generate_terrain, terrain_height


SHADE_HEIGHT = 12  # 나무 꼭대기까지 확인하되 바로 위 청크까지만 참조한다.


class World:
    def __init__(self, seed=0, radius=48):
        self.seed = seed
        self.radius = radius
        self.chunks = {}
        self.render_distance = 5
        self.dirty_chunks = set()
        self.player = Player()
        self.entities = []
        self.mobs = []

    @classmethod
    def create(cls, seed=0, radius=48, on_progress=None):
        """새 월드에서만 지형을 만들고 플레이어와 첫 Follower를 배치한다."""
        world = cls(seed, radius)
        generate_terrain(world, radius=radius, seed=seed, on_progress=on_progress)
        player = world.player
        player.spawn_pos = (0, terrain_height(0, 0, seed) + 0.5, 0)
        player.spawn(world, keep_inventory=True)

        x = round(player.x + 3 * math.sin(player.camera.yaw))
        z = round(player.z + 3 * math.cos(player.camera.yaw))
        y = terrain_height(x, z, seed)
        if world.has((x, y, z)):
            world.mobs.append(Follower(x, y + 0.5, z))
        return world

    def add(self, pos, kind):
        if kind not in BLOCKS:
            raise ValueError(f"등록되지 않은 블록입니다. {kind}")
        cpos, bpos = self.get_chunk(pos)
        if not self.has_chunk(cpos):
            self.chunks[cpos] = Chunk(cpos)
        self.chunks[cpos].add(bpos, kind)
        self._mark_chunk_and_edges_dirty(cpos, bpos)

    def remove(self, pos):
        cpos, bpos = self.get_chunk(pos)
        if self.has_chunk(cpos):
            self.chunks[cpos].remove(bpos)
            self._mark_chunk_and_edges_dirty(cpos, bpos)

    def _mark_chunk_and_edges_dirty(self, cpos, bpos):
        self.dirty_chunks.add(cpos)
        # 잎을 설치하거나 캐면 경계 아래에 있는 지면의 그늘도 다시 계산한다.
        if bpos[1] < SHADE_HEIGHT:
            below = (cpos[0], cpos[1] - 1, cpos[2])
            if below in self.chunks:
                self.dirty_chunks.add(below)
        # ㄱ자 안쪽 곡면과 양쪽 끝은 꼭짓점 하나를 공유하는 청크까지 참조한다.
        edges = [i for i, coord in enumerate(bpos) if coord in (0, 15)]
        for size in range(1, len(edges) + 1):
            for axes in combinations(edges, size):
                neighbor = list(cpos)
                for axis in axes:
                    neighbor[axis] += -1 if bpos[axis] == 0 else 1
                neighbor = tuple(neighbor)
                if neighbor in self.chunks:
                    self.dirty_chunks.add(neighbor)

    def has(self, pos):
        cpos, bpos = self.get_chunk(pos)
        return self.has_chunk(cpos) and self.chunks[cpos].has(bpos)

    def is_solid(self, pos):
        kind = self.get_kind(pos)
        return kind is not None and BLOCKS[kind].solid

    def under_canopy(self, x, y, z):
        for dy in range(1, SHADE_HEIGHT + 1):
            kind = self.get_kind((x, y + dy, z))
            if kind is not None:
                return kind.endswith("_leaves")
        return False

    def has_chunk(self, pos):
        return pos in self.chunks

    def get_kind(self, pos):
        cpos, bpos = self.get_chunk(pos)
        if not self.has_chunk(cpos):
            return None
        return self.chunks[cpos].get_kind(bpos)
    def get_chunk(self, pos):
        return (pos[0] // 16, pos[1] // 16, pos[2] // 16), (pos[0] % 16, pos[1] % 16, pos[2] % 16)

    @property
    def blocks(self):
        blocks = set()
        for cpos, chunk in self.chunks.items():
            for bpos in chunk.blocks:
                blocks.add((cpos[0] * 16 + bpos[0],
                            cpos[1] * 16 + bpos[1],
                            cpos[2] * 16 + bpos[2]))
        return blocks

    def get_visible_chunks(self, player_pos):
        cpos, _ = self.get_chunk(player_pos)

        visible = []

        for x in range(-self.render_distance, self.render_distance + 1):
            for y in range(-self.render_distance, self.render_distance + 1):
                for z in range(-self.render_distance, self.render_distance + 1):
                    if x*x+z*z+y*y <= self.render_distance**2:
                        pos = (cpos[0] + x, cpos[1] + y, cpos[2] + z)

                        if self.has_chunk(pos):
                            visible.append(self.chunks[pos])

        return visible

class Chunk:
    def __init__(self, pos):
        self.pos = pos
        self.blocks = set()
        self.blocks2 = {}

    def add(self, pos, kind):
        self.blocks.add(pos)
        self.blocks2[pos] = kind

    def remove(self, pos):
        self.blocks.discard(pos)
        self.blocks2.pop(pos, None)

    def has(self, pos):
        return pos in self.blocks

    def get_kind(self, pos):
        if self.has(pos):
            return self.blocks2[pos]
        return None
