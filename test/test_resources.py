"""광석 채굴, 수정 가공, 작업용 블록과 제련을 검사한다."""
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import pygame

from blocks import BLOCKS, TEXTURE_VARIANTS
from crafting import smelt
from gameplay import Gameplay
from inventory import Inventory
from items import ITEMS, ItemStack, ItemType
from mob import MOB_TEXTURES
from world import World


class TextureSizeTests(unittest.TestCase):
    def test_all_game_textures_are_64px(self):
        root = Path(__file__).resolve().parents[1]
        paths = {path for block in BLOCKS.values() for path in block.texture.values()}
        paths.update(path for variants in TEXTURE_VARIANTS.values() for path, _ in variants)
        paths.update(item.icon for item in ITEMS.values())
        paths.update(path for faces in MOB_TEXTURES.values() for path in faces.values())
        for path in paths:
            with self.subTest(path=path):
                image = pygame.image.load(str(root / path))
                self.assertEqual(image.get_size(), (64, 64))
                self.assertTrue(image.get_bounding_rect())


class ResourceTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.play = Gameplay(Mock(), None, Mock(), None)
        self.play.world = self.world
        self.player = self.world.player
        self.inv = self.player.inventory
        self.inv.clear()
        self.ground = (0, 0, 3)
        self.hit = (0, 1, 3)
        self.world.add(self.ground, "stone")

    def mine_and_collect(self, kind):
        self.world.add(self.hit, kind)
        self.player.rect.pos = (0, 0, 0)
        self.play._click(1)
        self.play._update_mining(BLOCKS[kind].hardness)
        self.play._reset_mining()
        drop, = self.world.entities
        self.player.rect.pos = (0, 0.5, 3)
        with patch.object(self.player, "move"), patch("pygame.key.get_pressed", return_value={}):
            self.play.update(0.01)
        self.assertFalse(self.world.entities)
        return drop.kind

    def test_mine_and_pick_up_materials(self):
        drops = {
            "coal_ore": "coal", "iron_ore": "raw_iron", "copper_ore": "raw_copper",
            "gold_ore": "raw_gold", "crystal_ore": "crystal_shard",
        }
        for ore, expected in drops.items():
            with self.subTest(ore=ore):
                self.assertEqual(self.mine_and_collect(ore), expected)
                self.assertEqual(self.inv.count(expected), 1)
                self.assertEqual(self.inv.count(ore), 0)

    def test_sixteen_shards_become_one_inert_core(self):
        for _ in range(16):
            self.mine_and_collect("crystal_ore")
        for amount, product in [(4, "crystal_chunk"), (1, "life_core")]:
            for i in range(4):
                self.assertEqual(self.inv.move(0, len(self.inv) + i, amount), amount)
            self.assertEqual(self.inv.crafting.result, ItemStack(product, 1))
            self.assertEqual(self.inv.crafting.craft_into(self.inv, bulk=True), amount)
            self.assertEqual(self.inv[0], ItemStack(product, amount))
            self.assertTrue(all(not slot.kind for slot in self.inv.crafting.slots))
        self.assertNotIn("life_core", BLOCKS)
        self.assertFalse(self.player.use_item(self.world, self.ground, self.hit, self.world.mobs))
        self.assertEqual(self.inv[0], ItemStack("life_core", 1))
        self.assertFalse(self.world.has(self.hit))
        self.assertEqual(self.world.get_kind(self.ground), "stone")
        self.assertFalse(self.world.mobs)

    def test_stations_can_be_crafted_placed_and_recovered(self):
        for kind, layout in [
            ("crafting_table", ["oak_planks", "birch_planks", "pine_planks", "oak_planks"]),
            ("furnace", ["stone", "stone", "stone", "coal"]),
        ]:
            with self.subTest(kind=kind):
                self.player.rect.pos = (0, 0, 0)
                self.inv.clear()
                self.inv.crafting.slots = [ItemStack(k, 1) for k in layout]
                self.assertEqual(self.inv.crafting.craft_into(self.inv), 1)
                self.assertTrue(self.player.use_item(self.world, self.ground, self.hit, self.world.mobs))
                self.assertEqual(self.world.get_kind(self.hit), kind)
                self.assertFalse(self.inv[0].kind)
                self.assertEqual(self.mine_and_collect(kind), kind)
                self.assertEqual(self.inv[0], ItemStack(kind, 1))

    def test_empty_hand_opens_table(self):
        self.world.add(self.hit, "crafting_table")
        with patch("pygame.event.set_grab"), patch("pygame.mouse.set_visible"):
            self.play._click(3)
        self.assertTrue(self.play.inventory_open)
        self.play.ui.inventory_panel.open.assert_called_once_with(self.inv)

    def test_furnace_uses_one_selected_ore_and_one_coal(self):
        self.world.add(self.hit, "furnace")
        self.inv.add("coal", 4)
        self.player.inventory_idx = 7
        for metal in ("iron", "copper", "gold"):
            ore = "raw_" + metal
            self.inv.slots[7] = ItemStack(ore, 2)
            self.assertFalse(self.player.use_item(self.world, self.ground, None, []))
            self.assertTrue(self.player.use_item(self.world, self.hit, None, []))
            self.assertEqual(self.inv[7], ItemStack(ore, 1))
            self.assertEqual(self.inv.count(metal + "_ingot"), 1)
        self.assertEqual(self.inv.count("coal"), 1)
        self.assertEqual(self.world.get_kind(self.hit), "furnace")

    def test_smelting_is_atomic_and_can_reuse_a_freed_slot(self):
        inv = Inventory(2)
        inv.add("raw_gold", 2)
        self.assertFalse(smelt(inv, 0))
        inv.add("coal", 2)
        self.assertFalse(smelt(inv, 0))
        self.assertEqual(inv.slots, [ItemStack("raw_gold", 2), ItemStack("coal", 2)])
        inv.remove("coal")
        self.assertTrue(smelt(inv, 0))
        self.assertEqual(inv.slots, [ItemStack("raw_gold", 1), ItemStack("gold_ingot", 1)])

    def test_material_icons_are_loadable(self):
        root = Path(__file__).resolve().parents[1]
        for kind in ("coal", "raw_iron", "raw_copper", "raw_gold", "iron_ingot", "copper_ingot",
                     "gold_ingot", "crystal_shard", "crystal_chunk", "life_core"):
            with self.subTest(kind=kind):
                self.assertEqual(ITEMS[kind].category, ItemType.MATERIAL)
                icon = pygame.image.load(str(root / ITEMS[kind].icon))
                self.assertTrue(icon.get_bounding_rect())


if __name__ == "__main__":
    unittest.main()
