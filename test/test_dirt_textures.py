"""OpenGL 창 없이 월드의 흙 무늬 선택 규칙을 검사한다."""
import unittest
from collections import Counter
from unittest.mock import patch

import pygame

import texture
from blocks import BLOCKS, DIRT, GRASS_SIDE, SOIL_PATTERNS
from items import ITEMS


class DirtTextureTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(texture._texture_block_cache))
        self.enterContext(patch.dict(texture._texture_variants))
        # GPU ID 대신 이미지 경로를 사용해 선택 결과를 확인한다.
        texture._load_block_textures(lambda path: path)

    def test_images_and_weights(self):
        expected = {DIRT: 60, "textures/dirt_pebbles.png": 25, "textures/dirt_roots.png": 15}
        self.assertEqual(Counter(texture._texture_variants["dirt", "all"]), expected)
        for path in expected:
            image = pygame.image.load(texture.resource_path(path))
            self.assertEqual(image.get_size(), (64, 64))
        self.assertEqual(ITEMS["dirt"].icon, DIRT)
        self.assertEqual(texture.get_texture("dirt", "side"), DIRT)

    def test_same_seed_and_position_across_faces(self):
        positions = [(x, -2, 16) for x in range(-32, 32)]

        def row(kind, face, seed=1457):
            return [texture.get_texture(kind, face, pos=p, seed=seed) for p in positions]

        choices = row("dirt", "side")
        self.assertEqual(len(set(choices)), 3)
        self.assertNotEqual(choices, row("dirt", "side", seed=0))
        self.assertEqual(choices, row("dirt", "top"))
        self.assertEqual(choices, row("dirt", "bottom"))
        self.assertEqual(choices, row("grass", "bottom"))
        self.assertEqual(set(row("grass", "top")), {BLOCKS["grass"].texture["top"]})
        sides = {soil: side for soil, side, _ in SOIL_PATTERNS}
        self.assertEqual(row("grass", "side"), [sides[soil] for soil in choices])
        self.assertEqual(texture.get_texture("grass", "side"), GRASS_SIDE)

    def test_grass_sides_keep_the_soil_below_the_roots(self):
        lower = pygame.Rect(0, 24, 64, 40)
        for soil, side, _ in SOIL_PATTERNS:
            with self.subTest(side=side):
                dirt = pygame.image.load(texture.resource_path(soil))
                grass = pygame.image.load(texture.resource_path(side))
                self.assertEqual(pygame.image.tobytes(dirt.subsurface(lower), "RGBA"),
                                 pygame.image.tobytes(grass.subsurface(lower), "RGBA"))
                self.assertNotEqual(pygame.image.tobytes(dirt, "RGBA"),
                                    pygame.image.tobytes(grass, "RGBA"))

    def test_missing_alternatives_fall_back_to_base(self):
        texture._load_block_textures(lambda path: DIRT if path == DIRT else texture._default_texture_id)
        for x in range(32):
            self.assertEqual(texture.get_texture("dirt", "top", pos=(x, 0, 0)), DIRT)
