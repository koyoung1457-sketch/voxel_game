"""인벤토리의 수량 보존, 조작과 게임 입력 분리를 확인한다."""
import unittest
from unittest.mock import Mock, patch

import pygame

from gameplay import Gameplay
from inventory import HOTBAR_SIZE, PLAYER_SLOTS, Inventory, InventoryCursor
from inventory_ui import InventoryPanel
from items import FOLLOWER_EGG, ItemStack
from world import World


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.inv = Inventory(PLAYER_SLOTS)
        self.inv.add("stone", 5)
        self.cursor = InventoryCursor(self.inv)

    def test_split_place_one_and_cancel(self):
        self.cursor.pick_up(0, half=True)
        self.assertEqual((self.cursor.amount, self.cursor.visible_count(0)), (3, 2))
        self.cursor.place(9, one=True)
        self.assertEqual(self.cursor.amount, 2)
        self.cursor.cancel()
        self.assertEqual(self.inv[0], ItemStack("stone", 4))
        self.assertEqual(self.inv[9], ItemStack("stone", 1))

    def test_return_one_to_source_then_place_rest(self):
        self.cursor.pick_up(0)
        self.cursor.place(0, one=True)
        self.assertEqual(self.cursor.visible_count(0), 1)
        self.cursor.place(35)
        self.assertEqual(self.inv[0], ItemStack("stone", 1))
        self.assertEqual(self.inv[35], ItemStack("stone", 4))
        self.assertIsNone(self.cursor.source)

    def test_merge_overflow_keeps_remainder(self):
        self.inv.slots[12] = ItemStack("stone", 63)
        self.cursor.pick_up(0)
        self.cursor.place(12)
        self.cursor.place(12, one=True)
        self.assertEqual(self.cursor.amount, 4)
        self.assertEqual(self.inv[12], ItemStack("stone", 64))
        self.cursor.place(9)
        self.assertEqual(self.inv[0], ItemStack())
        self.assertEqual(self.inv[9], ItemStack("stone", 4))
        self.assertEqual(self.inv.count("stone"), 68)

    def test_different_kinds_only_swap_whole_stacks(self):
        self.inv.slots[9] = ItemStack(FOLLOWER_EGG, 2)
        self.cursor.pick_up(0, half=True)
        self.cursor.place(9)
        self.assertEqual(self.cursor.amount, 3)
        self.cursor.cancel()
        self.cursor.pick_up(0)
        self.cursor.place(9, one=True)
        self.assertEqual(self.cursor.amount, 5)
        self.cursor.place(9)
        self.assertEqual(self.inv[9], ItemStack("stone", 5))
        self.assertEqual(self.inv[0], ItemStack(FOLLOWER_EGG, 2))
        self.assertIsNone(self.cursor.source)

    def test_quick_move_merges_before_using_empty_slots(self):
        self.inv.slots[35] = ItemStack("stone", 61)
        self.inv.quick_move(0)
        self.assertEqual(self.inv[35].count, 64)
        self.assertEqual(self.inv[HOTBAR_SIZE], ItemStack("stone", 2))
        self.inv.quick_move(HOTBAR_SIZE)
        self.assertEqual(self.inv[0], ItemStack("stone", 2))
        self.assertEqual(self.inv[HOTBAR_SIZE], ItemStack())

    def test_full_bag_only_accepts_available_space(self):
        self.inv.add("dirt", 64 * (len(self.inv) - 1))
        self.inv.slots[9] = ItemStack("stone", 62)
        self.inv.quick_move(0)
        self.inv.quick_move(0)
        self.assertEqual(self.inv[0], ItemStack("stone", 3))
        self.assertEqual(self.inv[9].count, 64)
        self.cursor.pick_up(9, half=True)
        self.cursor.cancel()
        self.assertEqual(self.inv.count("stone"), 67)
        self.assertEqual(self.inv.count("dirt"), 64 * (len(self.inv) - 2))


class PanelTests(unittest.TestCase):
    def setUp(self):
        if not pygame.font.get_init():
            pygame.font.init()
            self.addCleanup(pygame.font.quit)
        self.panel = InventoryPanel((1000, 1000), None)
        self.inv = Inventory(PLAYER_SLOTS)
        self.inv.add("stone", 5)
        self.panel.open(self.inv)
        mods = patch("pygame.key.get_mods", return_value=0)
        self.mods = mods.start()
        self.addCleanup(mods.stop)

    def gesture(self, start, end, button=1):
        for event, index in [(pygame.MOUSEBUTTONDOWN, start), (pygame.MOUSEBUTTONUP, end)]:
            pos = self.panel.slots[index].center if index is not None else (0, 0)
            self.panel.mouse_event(pygame.event.Event(event, button=button, pos=pos))

    def test_click_split_and_close_with_items_in_hand(self):
        self.gesture(0, 0, 3)
        self.gesture(35, 35, 3)
        self.assertEqual(self.panel.cursor.amount, 2)
        self.panel.hide()
        self.panel.open(self.inv)
        self.assertIsNone(self.panel.cursor.source)
        self.assertEqual(self.inv[0].count, 4)
        self.assertEqual(self.inv[35].count, 1)

    def test_drag_merge_cancel_and_shift(self):
        self.gesture(0, 9, 3)
        self.assertEqual(self.inv[9].count, 3)
        self.gesture(9, 0)
        self.assertEqual(self.inv[0].count, 5)
        self.gesture(0, None)
        self.assertIsNone(self.panel.cursor.source)
        self.mods.return_value = pygame.KMOD_LSHIFT
        self.gesture(0, 0)
        self.assertEqual(self.inv[9], ItemStack("stone", 5))
        self.assertEqual(self.inv[0], ItemStack())

    def take_result(self):
        for event in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self.panel.mouse_event(pygame.event.Event(event, button=1, pos=self.panel.output.center))

    def test_place_one_craft_and_split_planks(self):
        self.inv.add("oak_log", 5)
        self.gesture(1, 1)
        self.gesture(36, 36, 3)
        self.assertEqual(self.panel.craft_result, ItemStack("oak_planks", 4))
        self.assertIsNone(self.panel.slot_at(self.panel.output.center))
        self.take_result()
        self.take_result()
        self.assertEqual(self.inv[1], ItemStack("oak_log", 4))
        self.assertEqual(self.inv[2], ItemStack("oak_planks", 4))
        self.gesture(2, 37, 3)
        self.gesture(2, 39)
        self.mods.return_value = pygame.KMOD_LSHIFT
        self.take_result()
        self.assertEqual(self.inv[2], ItemStack("stick", 8))
        self.assertIsNone(self.panel.craft_result)

    def test_reserved_input_and_full_inventory_survive_close(self):
        self.inv.add("birch_log", 3)
        self.gesture(1, 38)
        self.gesture(38, 38)
        self.assertIsNone(self.panel.craft_result)
        self.take_result()
        self.inv.add("stone", self.inv.space_for("stone"))
        self.panel.hide()
        self.panel.open(self.inv)
        self.assertEqual(self.panel.craft_result, ItemStack("birch_planks", 4))
        self.take_result()
        self.assertEqual(self.inv.slot(38), ItemStack("birch_log", 3))
        self.inv.remove("stone", 64)
        self.panel.hide()
        self.assertEqual(self.inv.count("birch_log"), 3)
        self.assertEqual(self.inv.slot(38), ItemStack())

    def test_shift_returns_material_to_storage(self):
        self.gesture(0, 37)
        self.mods.return_value = pygame.KMOD_LSHIFT
        self.gesture(37, 37)
        self.assertEqual(self.inv[0], ItemStack("stone", 5))
        self.assertEqual(self.inv.slot(37), ItemStack())


class InventoryGameplayTests(unittest.TestCase):
    def setUp(self):
        self.play = Gameplay(Mock(), None, Mock(), None)
        self.play.world = World()
        self.player = self.play.world.player

    def test_bag_and_hotbar_share_one_inventory(self):
        inv = self.player.inventory
        self.assertEqual(len(inv), 36)
        inv.quick_move(0)
        self.assertIsNone(self.player.selected_stack.kind)
        self.assertEqual(inv[9], ItemStack("dirt", 5))
        inv.quick_move(9)
        self.assertEqual(self.player.selected_stack, ItemStack("dirt", 5))

    @patch("pygame.mouse.set_pos")
    @patch("pygame.mouse.set_visible")
    @patch("pygame.event.set_grab")
    @patch("pygame.event.get")
    def test_open_pause_escape_and_no_world_clicks(self, events, grab, visible, warp):
        open_key = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)
        close_key = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(42, 60), button=3)
        events.side_effect = [[open_key, click], [close_key, click], [close_key]]
        with patch.object(self.play, "_click") as world_click, patch.object(self.player, "move") as move:
            self.assertTrue(self.play.handle_events())
            self.assertTrue(self.play.inventory_open)
            self.play.ui.inventory_panel.mouse_event.assert_called_once_with(click)
            self.play.update(0.1)
            move.assert_not_called()
            self.assertTrue(self.play.handle_events())
            self.assertFalse(self.play.inventory_open)
            warp.assert_called_once()
            world_click.assert_not_called()
            self.assertFalse(self.play.handle_events())

    def test_drop_one_and_pick_up_after_delay(self):
        self.play.world.add((0, 0, 0), "stone")
        self.player.rect.pos = (0, 0.5, 0)
        self.play._drop_one(4)
        self.play._drop_one(8)
        self.assertEqual(self.player.inventory[4].count, 4)
        item, = self.play.world.entities
        self.assertEqual(item.kind, FOLLOWER_EGG)
        # 앞에 벽이 있어 플레이어의 발밑에 떨어진 경우도 즉시 다시 줍지 않는다.
        item.rect.pos = (0, 0.5, 0)
        item.vx = item.vy = item.vz = 0
        with patch.object(self.player, "move"), patch("pygame.key.get_pressed", return_value={}):
            self.play.update(0.01)
            self.assertEqual(self.play.world.entities, [item])
            self.play.update(0.6)
            self.assertFalse(self.play.world.entities)
            self.assertEqual(self.player.inventory[4].count, 5)


if __name__ == "__main__":
    unittest.main()
