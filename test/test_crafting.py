"""2×2 제작법, 재료 소비와 보관 한도를 창 없이 검사한다."""
import unittest
from pathlib import Path
from unittest.mock import patch

from blocks import BLOCKS
from inventory import Inventory, PLAYER_SLOTS
from items import ITEMS, ItemStack, ItemType
from recipes import IngredientGroup, PLANKS, RECIPES, RecipeData, validate_recipes
from world import World


class CraftingTests(unittest.TestCase):
    def setUp(self):
        self.inv = Inventory(PLAYER_SLOTS)
        self.grid = self.inv.crafting

    def test_all_logs_in_any_single_slot(self):
        for wood in ("oak", "birch", "pine"):
            for index in range(4):
                with self.subTest(wood=wood, index=index):
                    self.grid.slots[index] = ItemStack(wood + "_log", 1)
                    expected = ItemStack(wood + "_planks", 4)
                    self.assertEqual(self.grid.result, expected)
                    self.assertEqual(self.grid.slots[index].count, 1)
                    self.assertEqual(self.grid.craft_into(self.inv), 1)
                    self.assertIsNone(self.grid.result)
                    self.assertEqual(self.grid.craft_into(self.inv), 0)
            self.assertEqual(self.inv.count(wood + "_planks"), 16)

    def test_vertical_mixed_pair_in_either_column(self):
        for col in (0, 1):
            self.grid.slots[col] = ItemStack("birch_planks", 3)
            self.grid.slots[col + 2] = ItemStack("pine_planks", 2)
            self.assertEqual(self.grid.result, ItemStack("stick", 4))
            self.assertEqual(self.grid.craft_into(self.inv, bulk=True), 2)
            self.assertEqual(self.grid.slots[col], ItemStack("birch_planks", 1))
            self.assertEqual(self.grid.slots[col + 2], ItemStack())
            self.inv.return_materials()
        self.assertEqual(self.inv.count("stick"), 16)
        self.assertEqual(self.inv.count("birch_planks"), 2)

    @patch.dict(RECIPES, {"stick": RECIPES["stick"], "oak_planks": RECIPES["oak_planks"]}, clear=True)
    def test_invalid_layouts_consume_nothing(self):
        plank = "oak_planks"
        for layout in [
            (None, None, None, None), (plank, None, None, None),
            (plank, plank, None, None), (None, plank, plank, None),
            ("oak_log", "oak_log", None, None), (plank, None, plank, "stone"),
            ("stick", None, "stick", None), ("dirt", None, None, None),
        ]:
            with self.subTest(layout=layout):
                self.grid.slots = [ItemStack(kind, 2) if kind else ItemStack() for kind in layout]
                self.assertIsNone(self.grid.result)
                self.assertEqual(self.grid.craft_into(self.inv, bulk=True), 0)
                self.assertEqual(tuple(s.kind for s in self.grid.slots), layout)
                self.assertTrue(all(s.count == 2 for s in self.grid.slots if s.kind))
        self.assertTrue(all(s.kind is None for s in self.inv))

    def test_bulk_respects_partial_stack_and_whole_batches(self):
        inv = Inventory(2)
        inv.add("pine_planks", 62)
        inv.crafting.slots[2] = ItemStack("pine_log", 20)
        self.assertEqual(inv.crafting.craft_into(inv, bulk=True), 16)
        self.assertEqual([s.count for s in inv], [64, 62])
        self.assertEqual(inv.crafting.craft_into(inv), 0)
        self.assertEqual(inv.crafting.slots[2], ItemStack("pine_log", 4))
        self.assertEqual(inv.count("pine_log"), 0)
        inv.return_materials()
        self.assertEqual(inv.crafting.slots[2].count, 4)
        inv.clear()
        self.assertIsNone(inv.crafting.result)

    def test_return_only_fits_available_space(self):
        inv = Inventory(1)
        inv.add("oak_log", 63)
        inv.crafting.slots[0] = ItemStack("oak_log", 4)
        inv.return_materials()
        self.assertEqual(inv.count("oak_log"), 64)
        self.assertEqual(inv.crafting.slots[0], ItemStack("oak_log", 3))
        self.assertFalse(inv.add("oak_log"))
        self.assertTrue(all(s.kind is None for s in self.grid.slots))

    def test_place_boards_and_keep_sticks_as_materials(self):
        world = World()
        hit, place = (0, 0, 3), (0, 1, 3)
        world.add(hit, "stone")
        player = world.player
        for kind in ("birch_planks", "pine_planks"):
            player.inventory.clear()
            player.inventory.add(kind)
            self.assertTrue(player.use_item(world, hit, place, world.mobs))
            self.assertEqual(world.get_kind(place), kind)
            world.remove(place)
        player.inventory.add("stick")
        self.assertEqual(ITEMS["stick"].category, ItemType.MATERIAL)
        self.assertTrue((Path(__file__).resolve().parents[1] / ITEMS["stick"].icon).is_file())
        self.assertNotIn("stick", BLOCKS)
        self.assertFalse(player.use_item(world, hit, place, world.mobs))
        self.assertEqual(player.inventory.count("stick"), 1)


class RecipeTests(unittest.TestCase):
    def test_new_recipe_matches_shifted_row_and_bulk_uses_all_cells(self):
        recipe = RecipeData([["dirt", "stone"]], "gravel", 3)
        inv = Inventory(PLAYER_SLOTS)
        grid = inv.crafting
        with patch.dict(RECIPES, {"test": recipe}, clear=True):
            grid.slots[2:] = [ItemStack("dirt", 2), ItemStack("stone", 4)]
            self.assertIs(grid.recipe, recipe)
            self.assertEqual(grid.result, ItemStack("gravel", 3))
            self.assertEqual(grid.craft_into(inv, bulk=True), 2)
            self.assertEqual(inv.count("gravel"), 6)
            self.assertEqual(grid.slots[3], ItemStack("stone", 2))

    def test_diagonal_needs_exact_orientation_and_empty_cells(self):
        recipe = RecipeData([["stone", None], [None, PLANKS]], "stick")
        inv = Inventory(PLAYER_SLOTS)
        grid = inv.crafting
        with patch.dict(RECIPES, {"diagonal": recipe}, clear=True):
            grid.slots[0] = ItemStack("stone", 1)
            grid.slots[3] = ItemStack("pine_planks", 1)
            self.assertEqual(grid.result, ItemStack("stick", 1))
            grid.slots.reverse()
            self.assertIsNone(grid.result)
            grid.slots.reverse()
            grid.slots[1] = ItemStack("dirt", 1)
            self.assertIsNone(grid.result)

    def test_new_group_conflicts_and_normalized_patterns(self):
        rocks = IngredientGroup("암석", ("basalt", "stone"))
        recipes = {
            "group": RecipeData([[rocks]], "stick"),
            "specific": RecipeData([[None, None], [None, "stone"]], "gravel"),
        }
        with self.assertRaisesRegex(ValueError, "group.*specific"):
            validate_recipes(recipes)

    def test_invalid_data_is_rejected_on_registration(self):
        for pattern in ([], [[None]], [["unknown"]], ["dirt"], [["stone"], ["dirt", None]],
                        [["stone"] * 3], [["stone"]] * 3):
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                RecipeData(pattern, "stick")
        for count in (0, -1, 1.5, True, ITEMS["stick"].max_stack + 1):
            with self.assertRaises(ValueError):
                RecipeData([["stone"]], "stick", count)
        with self.assertRaises(ValueError):
            RecipeData([["stone"]], "missing")
        with self.assertRaises(ValueError):
            IngredientGroup("알 수 없는 재료", ("missing",))


if __name__ == "__main__":
    unittest.main()
