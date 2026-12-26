"""월드 생성과 블록 연동을 검사한다. python -m unittest discover -s test"""
import unittest
from collections import Counter
from pathlib import Path

from blocks import BLOCKS
from items import ITEMS
from terrain import ORES, terrain_height
from trees import SPAWN_RADIUS
from world import World


class TerrainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = World.create()
        cls.heights = {(x, z): terrain_height(x, z) for x in range(-48, 49) for z in range(-48, 49)}

    def test_seed_and_progress(self):
        progress = []
        world = World.create(seed=1457, radius=24, on_progress=progress.append)
        same = World.create(seed=1457, radius=24)
        different = World.create(seed=2, radius=24)
        def contents(w):
            return {pos: c.blocks2 for pos, c in w.chunks.items()}
        self.assertEqual(contents(world), contents(same))
        self.assertNotEqual(contents(world), contents(different))
        self.assertEqual(progress[-1], 1.0)
        self.assertEqual(progress, sorted(progress))

    def test_default_world_resources(self):
        generated = {kind for c in self.world.chunks.values() for kind in c.blocks2.values()}
        ores = {ore for ore, *_ in ORES}
        self.assertTrue(ores | {"sand", "gravel", "sandstone", "clay", "basalt", "granite"} <= generated)
        self.assertTrue(generated <= ITEMS.keys())
        root = Path(__file__).resolve().parents[1]
        for kind, data in BLOCKS.items():
            for path in data.texture.values():
                self.assertTrue((root / path).is_file(), (kind, path))

    def test_tree_roots_and_spawn_clearance(self):
        trees = Counter()
        for (x, z), y in self.heights.items():
            kind = self.world.get_kind((x, y + 1, z))
            if kind is None or not kind.endswith("_log"):
                continue
            trees[kind] += 1
            self.assertEqual(self.world.get_kind((x, y, z)), "grass")
            self.assertGreaterEqual(x*x + z*z, SPAWN_RADIUS**2)
            while self.world.get_kind((x, y + 1, z)) == kind:
                y += 1
            self.assertEqual(self.world.get_kind((x, y + 1, z)), kind.replace("_log", "_leaves"))
        self.assertEqual(set(trees), {"oak_log", "birch_log", "pine_log"})
        for z in range(4):
            y = self.heights[0, z]
            for dy in (1, 2):
                self.assertFalse(self.world.has((0, y + dy, z)))

    def test_ore_depth_and_bounds(self):
        depths = {kind: depth for kind, depth, *_ in ORES}
        for (cx, cy, cz), chunk in self.world.chunks.items():
            for (dx, dy, dz), kind in chunk.blocks2.items():
                x, y, z = cx*16 + dx, cy*16 + dy, cz*16 + dz
                self.assertIn((x, z), self.heights)
                self.assertGreaterEqual(y, 0)
                if kind in depths:
                    self.assertGreaterEqual(self.heights[x, z] - y, depths[kind])
                if kind.endswith(("_leaves", "_log")):
                    self.assertGreater(y, self.heights[x, z])

    def test_canopy_removal_crosses_chunk_boundary(self):
        w = World()
        w.add((0, 13, 0), "grass")
        w.add((0, 19, 0), "oak_leaves")
        self.assertTrue(w.under_canopy(0, 13, 0))
        w.dirty_chunks.clear()
        w.remove((0, 19, 0))
        self.assertFalse(w.under_canopy(0, 13, 0))
        self.assertIn((0, 0, 0), w.dirty_chunks)

    def test_small_world(self):
        w = World.create(radius=3)
        self.assertTrue(all(max(abs(x), abs(z)) <= 3 for x, y, z in w.blocks))
        self.assertEqual(len(w.mobs), 1)


if __name__ == "__main__":
    unittest.main()
