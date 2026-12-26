"""창을 열지 않고 실행한다. python -m unittest discover -s test"""
import unittest
from dataclasses import replace
from unittest.mock import patch

from blocks import BLOCKS, BlockData
from entity import DroppedItem
from gameplay import Gameplay
from inventory import Inventory
from items import FOLLOWER_EGG, ITEMS, ItemData, ItemStack, ItemType
from mob import MOB_TYPES
from world import World


class RegistryTests(unittest.TestCase):
    def test_blocks_have_matching_items(self):
        for kind, block in BLOCKS.items():
            with self.subTest(kind=kind):
                item = ITEMS[kind]
                self.assertEqual(item.category, ItemType.BLOCK)
                self.assertEqual(item.icon, block.icon)
                self.assertEqual(item.max_stack, block.max_stack)
                self.assertIn(block.drop or kind, ITEMS)
        self.assertEqual(ITEMS["oak_log"].icon, "textures/oak_log_top.png")
        self.assertEqual(ITEMS["grass"].icon, "textures/grass_side.png")

    def test_egg_is_not_a_block(self):
        self.assertIn(ITEMS[FOLLOWER_EGG].mob, MOB_TYPES)
        with self.assertRaises(ValueError):
            World().add((0, 0, 0), FOLLOWER_EGG)

    def test_invalid_definitions_and_stacks(self):
        with self.assertRaises(ValueError):
            BlockData("돌", {"top": "a.png"})
        with self.assertRaises(ValueError):
            ItemData("도구", "b.png", ItemType.TOOL, max_stack=0)
        for kind, count in [(None, 1), ("dirt", 0), ("dirt", 65), ("dirt", 1.5), ("unknown", 1)]:
            with self.subTest(kind=kind, count=count), self.assertRaises(ValueError):
                ItemStack(kind, count)


class InventoryTests(unittest.TestCase):
    def test_fill_partial_before_empty_and_remove_across_slots(self):
        inv = Inventory(3)
        self.assertTrue(inv.add("stone", 65))
        self.assertEqual([s.count for s in inv], [64, 1, 0])
        self.assertTrue(inv.remove("stone", 64))
        self.assertTrue(inv.add("stone", 64))
        self.assertEqual([s.count for s in inv], [1, 64, 0])
        self.assertTrue(inv.remove("stone", 65))
        self.assertTrue(all(slot == ItemStack() for slot in inv))

    def test_failure_is_atomic(self):
        inv = Inventory(2)
        self.assertTrue(inv.add("stone", 60))
        self.assertTrue(inv.add("grass", 1))
        self.assertFalse(inv.add("stone", 5))
        self.assertFalse(inv.remove("stone", 61))
        for count in (-1, 0, 1.5):
            self.assertFalse(inv.add("stone", count))
            self.assertFalse(inv.remove("stone", count))
        self.assertEqual(inv.count("stone"), 60)
        self.assertEqual(inv.count("grass"), 1)

    def test_tool_with_limit_one(self):
        tool = ItemData("곡괭이", "pick.png", ItemType.TOOL, max_stack=1)
        with patch.dict(ITEMS, pick=tool):
            inv = Inventory(2)
            self.assertTrue(inv.add("pick", 2))
            self.assertEqual([s.count for s in inv], [1, 1])
            self.assertFalse(inv.add("pick"))

    def test_reset_slots_are_independent(self):
        inv = Inventory()
        inv.clear()
        inv.add("stone", 1)
        self.assertEqual(inv.count("stone"), 1)
        self.assertIsNone(inv[1].kind)


class GameplayTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.world.add((0, 0, 0), "dirt")
        self.player = self.world.player
        self.player.rect.pos = (0, 0.5, 0)
        self.play = Gameplay(None, None, None, None)
        self.play.world = self.world

    def test_egg_only_consumed_on_success(self):
        p = self.player
        p.inventory_idx = 4
        target = (0, 0, 3)
        self.world.add(target, "grass")
        for expected in [True, False]:
            self.assertEqual(p.use_item(self.world, target, (0, 1, 3), self.world.mobs), expected)
        self.assertEqual(p.selected_stack.count, 4)
        self.assertEqual(len(self.world.mobs), 1)

    def test_full_hotbar_does_not_destroy_drop(self):
        inv = self.player.inventory
        inv.clear()
        inv.add("stone", 64 * len(inv))
        item = DroppedItem(0, 0.8, 0, 0, 0, 0, "stone")
        self.world.entities.append(item)
        with patch.object(self.player, "move"), patch("gameplay.pygame.key.get_pressed", return_value={}):
            self.play.update(0.01)
            self.assertEqual(self.world.entities, [item])
            inv.remove("stone")
            self.play.update(0.01)
            self.assertEqual(self.world.entities, [])
            self.assertEqual(inv.count("stone"), len(inv) * 64)

    def test_custom_drop_cannot_be_placed_as_a_block(self):
        material = ItemData("원석", "ore.png", ItemType.MATERIAL)
        stone = replace(BLOCKS["stone"], drop="ore")
        hit = (0, 1, 2)
        with patch.dict(ITEMS, ore=material), patch.dict(BLOCKS, stone=stone):
            self.world.add(hit, "stone")
            with patch.object(self.play, "_target", return_value=(hit, None)):
                self.play._click(1)
                self.assertTrue(self.world.has(hit))
                self.play._update_mining(stone.hardness)
            self.assertFalse(self.world.has(hit))
            self.assertEqual(self.world.entities[0].kind, "ore")
            self.player.inventory.clear()
            self.player.inventory.add("ore")
            self.assertFalse(self.player.use_item(self.world, (0, 0, 0), hit, []))
            self.assertTrue(self.player.inventory.has("ore"))


if __name__ == "__main__":
    unittest.main()
