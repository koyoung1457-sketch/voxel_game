"""창 없이 블록의 둥근 모서리와 청크 경계를 검사한다."""
from collections import Counter
from itertools import product
import unittest

import numpy as np

from block_mesh import (CAP_QUADS, OFFSETS, ROUND_RADIUS, UV_AXES, cap_mesh,
                        edge_caps, face_mesh, face_outline, face_quads, inner_corners,
                        visible_faces)
from world import World


class BlockMeshTests(unittest.TestCase):
    def test_isolated_block_curves_and_shared_faces_stay_flush(self):
        world = World()
        pos = (0, 0, 0)
        world.add(pos, "grass")
        exposed = visible_faces(world, pos, "grass")
        self.assertEqual(exposed, OFFSETS.keys())
        top = face_mesh(2, exposed)
        self.assertTrue(np.all(np.abs(top[:, 5:]) <= 0.5))
        if ROUND_RADIUS:
            self.assertLess(top[0, 6], 0.5)
            self.assertAlmostEqual(top[:, 6].max(), 0.5)
        for x in (-1, 1):
            world.add((x, 0, 0), "stone")
        for z in (-1, 1):
            world.add((0, 0, z), "dirt")
        visible = visible_faces(world, pos, "grass")
        self.assertEqual(visible, {2, -2})
        self.assertTrue(np.all(face_mesh(2, visible)[:, 6] == 0.5))
        self.assertTrue(world.is_solid(pos))

    @unittest.skipUnless(ROUND_RADIUS, "직각 모드")
    def test_inner_corner_replaces_the_sharp_tip_in_all_orientations(self):
        pos = (0, 0, 0)
        for face, (a, b) in product(OFFSETS, product((-1, 1), repeat=2)):
            with self.subTest(face=face, corner=(a, b)):
                world = World()
                u, v = UV_AXES[abs(face)]
                arm_u, arm_v = OFFSETS[(u + 1) * a], OFFSETS[(v + 1) * b]
                for cell in (pos, arm_u, arm_v):
                    world.add(cell, "grass")
                visible = visible_faces(world, pos, "grass")
                turns = inner_corners(world, pos, face, visible)
                self.assertEqual(turns, ((a, b),))
                mesh = face_mesh(face, visible, turns=turns)
                tip = (np.array(OFFSETS[face]) + arm_u + arm_v) / 2
                for indices in (face_quads(turns), face_outline(turns)):
                    distances = np.linalg.norm(mesh[indices, 5:] - tip, axis=1)
                    self.assertGreater(distances.min(), ROUND_RADIUS * 0.35)
                # 대각선 칸이 차면 평면으로 복귀한다.
                diagonal = tuple(x + y for x, y in zip(arm_u, arm_v))
                world.add(diagonal, "stone")
                self.assertEqual(inner_corners(world, pos, face, visible), ())
                world.remove(diagonal)
                self.assertEqual(inner_corners(world, pos, face, visible), turns)

    @unittest.skipUnless(ROUND_RADIUS, "직각 모드")
    def test_four_inner_corners_on_one_face(self):
        world = World()
        pos = (0, 0, 0)
        for cell in (pos, OFFSETS[1], OFFSETS[-1], OFFSETS[3], OFFSETS[-3]):
            world.add(cell, "grass")
        visible = visible_faces(world, pos, "grass")
        turns = inner_corners(world, pos, 2, visible)
        self.assertEqual(len(turns), 4)
        mesh = face_mesh(2, visible, turns=turns)
        outline = mesh[face_outline(turns), 5:]
        self.assertTrue(np.allclose(outline.min(axis=0), (-0.5, 0.5 - ROUND_RADIUS, -0.5)))
        self.assertTrue(np.allclose(outline.max(axis=0), (0.5, 0.5, 0.5)))
        self.assertTrue(set(face_outline(turns)) <= set(face_quads(turns)))

    def test_diagonal_edit_updates_edge_across_chunks(self):
        world = World()
        pos = (15, 0, 15)
        world.add(pos, "stone")
        world.add((16, 0, 15), "stone")
        visible = visible_faces(world, pos, "stone")
        self.assertFalse(list(edge_caps(world, pos, visible)))
        world.dirty_chunks.clear()
        world.add((16, 0, 16), "grass")
        self.assertIn((0, 0, 0), world.dirty_chunks)
        self.assertFalse(list(edge_caps(world, pos, visible)))
        world.dirty_chunks.clear()
        world.add((16, -1, 16), "stone")
        self.assertIn((0, 0, 0), world.dirty_chunks)
        if ROUND_RADIUS:
            self.assertTrue(list(edge_caps(world, pos, visible)))
        world.dirty_chunks.clear()
        world.remove((16, -1, 16))
        self.assertIn((0, 0, 0), world.dirty_chunks)
        self.assertFalse(list(edge_caps(world, pos, visible)))

    def test_all_corner_arrangements_have_closed_surfaces(self):
        # 한 꼭짓점을 공유하는 여덟 칸의 모든 배치에서 각 경계 선분은 두 번 등장해야 한다.
        cells = list(product((-1, 0), repeat=3))
        for mask in range(1, 256):
            world = World()
            for i, pos in enumerate(cells):
                if mask & (1 << i):
                    world.add(pos, "stone")

            edges = Counter()

            def add_loop(pos, mesh, loop):
                points = [tuple(p) for p in (mesh[loop, 5:] + pos).round(6)]
                for a, b in zip(points, points[1:] + points[:1]):
                    if a != b:
                        edges[tuple(sorted((a, b)))] += 1

            for pos in world.blocks:
                visible = visible_faces(world, pos, "stone")
                for face in visible:
                    turns = inner_corners(world, pos, face, visible)
                    mesh = face_mesh(face, visible, turns=turns)
                    if turns:
                        for quad in face_quads(turns).reshape(-1, 4):
                            add_loop(pos, mesh, quad)
                    else:
                        add_loop(pos, mesh, face_outline())
                for neighbor, face, u, v in edge_caps(world, pos, visible):
                    cap = cap_mesh(face, u, v)
                    for quad in CAP_QUADS.reshape(-1, 4):
                        add_loop(neighbor, cap, quad)
            self.assertEqual(set(edges.values()), {2}, f"배치 {mask:08b}")
