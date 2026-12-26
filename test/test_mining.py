"""마우스 입력부터 채굴 완료와 드롭까지 실제 시간 대기 없이 검사한다."""
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

import pygame

from blocks import BLOCKS
from gameplay import Gameplay
from world import World


class MiningTests(unittest.TestCase):
    def setUp(self):
        self.play = Gameplay(Mock(), None, Mock(), None)
        self.world = self.play.world = World()
        self.hit = (0, 1, 3)
        self.world.add(self.hit, "stone")

    def event(self, event_type, **data):
        event = pygame.event.Event(event_type, **data)
        with patch("pygame.event.get", return_value=[event]):
            self.assertTrue(self.play.handle_events())

    def test_each_block_uses_its_own_duration_and_drop(self):
        self.event(pygame.MOUSEBUTTONDOWN, button=1)
        for kind, block in BLOCKS.items():
            with self.subTest(kind=kind):
                self.world.add(self.hit, kind)
                self.world.entities.clear()
                if block.hardness > 0:
                    self.play._update_mining(block.hardness * 0.75)
                    self.assertTrue(self.world.has(self.hit))
                    name, progress = self.play._mining_status(self.hit)
                    self.assertEqual(name, block.name)
                    self.assertAlmostEqual(progress, 0.75)
                    self.assertFalse(self.world.entities)
                self.play._update_mining(block.hardness * 0.25)
                self.assertFalse(self.world.has(self.hit))
                self.assertIsNone(self.play._mining_status(self.hit))
                self.play._update_mining(10)
                self.assertEqual([item.kind for item in self.world.entities], [block.drop or kind])

    def test_same_duration_at_different_frame_rates(self):
        with patch.dict(BLOCKS, stone=replace(BLOCKS["stone"], hardness=1.5)):
            for fps in (20, 60, 144):
                self.world.add(self.hit, "stone")
                self.play._click(1)
                for _ in range(int(1.5 * fps) - 1):
                    self.play._update_mining(1 / fps)
                self.assertTrue(self.world.has(self.hit))
                self.play._update_mining(1 / fps)
                self.assertFalse(self.world.has(self.hit))

    def test_release_focus_loss_and_inventory_cancel_progress(self):
        for event_type, data in [
            (pygame.MOUSEBUTTONUP, {"button": 1}),
            (pygame.WINDOWFOCUSLOST, {}),
            (pygame.KEYDOWN, {"key": pygame.K_e}),
        ]:
            with self.subTest(event_type=event_type):
                self.play._click(1)
                self.play._update_mining(BLOCKS["stone"].hardness / 2)
                with patch("pygame.event.set_grab"), patch("pygame.mouse.set_visible"):
                    self.event(event_type, **data)
                self.assertIsNone(self.play.mining_target)
                self.assertFalse(self.play.mining_held)
                self.play._update_mining(20)
                self.assertTrue(self.world.has(self.hit))

    def test_change_target_type_or_distance_discards_progress(self):
        self.play._click(1)
        self.play._update_mining(0.25)
        self.world.add(self.hit, "dirt")
        self.play._update_mining(0.05)
        self.assertAlmostEqual(self.play.mining_elapsed, 0.05)
        front = (0, 1, 2)
        self.world.add(front, "dirt")
        self.play._update_mining(0.05)
        self.assertEqual(self.play.mining_target, (front, "dirt"))
        self.assertAlmostEqual(self.play.mining_elapsed, 0.05)
        self.world.player.rect.z = -9
        self.play._update_mining(1.0)
        self.assertIsNone(self.play.mining_target)
        self.assertTrue(self.world.has(front))
        self.world.player.rect.z = 0
        self.play._update_mining(BLOCKS["dirt"].hardness)
        self.assertFalse(self.world.has(front))
        self.assertTrue(self.world.has(self.hit))

    def test_instant_and_invalid_hardness(self):
        for value in (-1, float("inf"), float("nan"), True, "2"):
            with self.assertRaises(ValueError):
                replace(BLOCKS["stone"], hardness=value)
        with patch.dict(BLOCKS, stone=replace(BLOCKS["stone"], hardness=0)):
            self.play._click(1)
            self.play._update_mining(0)
            self.assertFalse(self.world.has(self.hit))
            self.assertIsNone(self.play._mining_status(self.hit))


if __name__ == "__main__":
    unittest.main()
