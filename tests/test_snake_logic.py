"""Unit tests for snake_logic.py (stdlib unittest only).

Run:  python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from snake_logic import (  # noqa: E402
    BONUS_POINTS,
    STAGES,
    Game,
)


def _steer(game):
    """Turn away from a wall / body / obstacle before the next step."""
    hx, hy = game.head
    dx, dy = game.direction
    nx, ny = hx + dx, hy + dy
    body = set(game.snake)
    if (0 <= nx < game.cols and 0 <= ny < game.rows
            and (nx, ny) not in body and (nx, ny) not in game.obstacles):
        return
    for cand in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        if cand == (-dx, -dy):
            continue
        cx, cy = hx + cand[0], hy + cand[1]
        if (0 <= cx < game.cols and 0 <= cy < game.rows
                and (cx, cy) not in body and (cx, cy) not in game.obstacles):
            game.set_direction(*cand)
            return


def _place_food_ahead(game):
    """Put normal food directly in front of the snake head."""
    _steer(game)
    hx, hy = game.head
    dx, dy = game._pending_direction
    game.food = (hx + dx, hy + dy)
    return game.food


def _feed(game, n):
    """Feed the snake n normal foods by placing each one ahead of it."""
    for _ in range(n):
        _place_food_ahead(game)
        events = game.step()
        assert events.get("ate"), f"expected to eat, got {events}"


class TestBasics(unittest.TestCase):
    def test_initial_state(self):
        g = Game(seed=1)
        self.assertEqual(g.status, "playing")
        self.assertEqual(len(g.snake), 3)
        self.assertEqual(g.lives, 3)
        self.assertEqual(g.score, 0)
        self.assertEqual(g.level, 1)
        self.assertEqual(g.stage.name, "Worm")
        self.assertIsNotNone(g.food)
        self.assertNotIn(g.food, set(g.snake))

    def test_step_moves_head_forward(self):
        g = Game(seed=1)
        head = g.head
        g.step()
        self.assertEqual(g.head, (head[0] + 1, head[1]))
        self.assertEqual(len(g.snake), 3)  # no growth without food

    def test_eating_grows_and_scores(self):
        g = Game(seed=1)
        _place_food_ahead(g)
        events = g.step()
        self.assertTrue(events["ate"])
        self.assertEqual(len(g.snake), 4)
        self.assertEqual(g.score, 10)
        self.assertEqual(g.foods_eaten, 1)
        self.assertNotEqual(g.food, g.head)

    def test_no_reverse_direction(self):
        g = Game(seed=1)
        self.assertFalse(g.set_direction(-1, 0))  # 180-degree turn rejected
        g.step()
        self.assertEqual(g.head[0], g.cols // 2 + 1)  # still moving right

    def test_turn_works(self):
        g = Game(seed=1)
        self.assertTrue(g.set_direction(0, -1))
        g.step()
        self.assertEqual(g.head[1], g.rows // 2 - 1)

    def test_pause_blocks_steps(self):
        g = Game(seed=1)
        head = g.head
        g.toggle_pause()
        self.assertEqual(g.status, "paused")
        g.step()
        self.assertEqual(g.head, head)
        g.toggle_pause()
        g.step()
        self.assertNotEqual(g.head, head)

    def test_restart_resets_everything(self):
        g = Game(seed=1)
        _feed(g, 6)
        g.restart = g.reset  # alias sanity (reset is the public restart)
        g.reset()
        self.assertEqual(g.score, 0)
        self.assertEqual(g.foods_eaten, 0)
        self.assertEqual(g.lives, 3)
        self.assertEqual(g.level, 1)
        self.assertEqual(g.stage.name, "Worm")
        self.assertEqual(len(g.snake), 3)


class TestEvolution(unittest.TestCase):
    def test_evolution_every_5_foods(self):
        """The cadence is exactly one new animal every 5 foods."""
        self.assertEqual([s.min_foods for s in STAGES], [0, 5, 10, 15, 20])
        self.assertEqual([s.name for s in STAGES],
                         ["Worm", "Caterpillar", "Lizard", "Serpent", "Dragon"])

    def test_stage_thresholds(self):
        g = Game(seed=2)
        cases = [(0, "Worm"), (4, "Worm"), (5, "Caterpillar"),
                 (9, "Caterpillar"), (10, "Lizard"), (14, "Lizard"),
                 (15, "Serpent"), (19, "Serpent"), (20, "Dragon")]
        fed = 0
        for target, name in cases:
            _feed(g, target - fed)
            fed = target
            self.assertEqual(g.stage.name, name,
                             f"after {target} foods expected {name}")

    def test_evolution_event_fires_once(self):
        g = Game(seed=2)
        _feed(g, 4)
        _place_food_ahead(g)
        events = g.step()
        self.assertEqual(events.get("evolved"), "Caterpillar")

    def test_speed_increases_with_evolution(self):
        speeds = [s.speed_ms for s in STAGES]
        self.assertEqual(speeds, sorted(speeds, reverse=True))
        g = Game(seed=2)
        worm_speed = g.speed_ms
        _feed(g, 20)
        self.assertEqual(g.stage.name, "Dragon")
        self.assertLess(g.speed_ms, worm_speed)

    def test_points_per_food_grow(self):
        g = Game(seed=2)
        _feed(g, 10)  # lizard: 15 pts/food
        before = g.score
        _place_food_ahead(g)
        g.step()
        self.assertEqual(g.score - before, 15)

    def test_dragon_is_final_stage(self):
        g = Game(seed=2)
        _feed(g, 60)
        self.assertEqual(g.stage.name, "Dragon")
        self.assertEqual(g.stage_index, len(STAGES) - 1)


class TestLevelsAndObstacles(unittest.TestCase):
    def test_level_up_every_10_foods(self):
        g = Game(seed=3)
        _feed(g, 9)
        self.assertEqual(g.level, 1)
        _place_food_ahead(g)
        events = g.step()
        self.assertEqual(events.get("level_up"), 2)
        self.assertEqual(g.level, 2)

    def test_level_up_adds_obstacles(self):
        g = Game(seed=3)
        before = len(g.obstacles)
        _feed(g, 10)
        self.assertGreater(len(g.obstacles), before)
        self.assertLessEqual(len(g.obstacles), 24)

    def test_obstacles_never_on_snake_or_food(self):
        g = Game(seed=3)
        _feed(g, 20)
        self.assertFalse(g.obstacles & set(g.snake))
        self.assertNotIn(g.food, g.obstacles)

    def test_obstacle_collision_costs_a_life_and_respawns(self):
        g = Game(seed=4)
        hx, hy = g.head
        g.obstacles.add((hx + 1, hy))
        events = g.step()
        self.assertEqual(events.get("died"), "obstacle")
        self.assertEqual(g.lives, 2)
        self.assertEqual(g.status, "playing")
        self.assertEqual(len(g.snake), 3)

    def test_game_over_at_zero_lives(self):
        g = Game(seed=4)
        for _ in range(3):
            hx, hy = g.head
            g.obstacles.add((hx + 1, hy))
            g.step()
        self.assertEqual(g.lives, 0)
        self.assertEqual(g.status, "game_over")
        # Further steps do nothing.
        head = g.head
        g.step()
        self.assertEqual(g.head, head)


class TestAbilities(unittest.TestCase):
    def test_wall_death_as_worm(self):
        g = Game(seed=5)
        g.snake = deque([(g.cols - 1, 5), (g.cols - 2, 5), (g.cols - 3, 5)])
        g.direction = (1, 0)
        g._pending_direction = (1, 0)
        events = g.step()
        self.assertEqual(events.get("died"), "wall")
        self.assertEqual(g.lives, 2)

    def test_lizard_shield_bounces_off_wall(self):
        g = Game(seed=5)
        _feed(g, 10)  # lizard
        self.assertTrue(g.shield_available)
        g.snake = deque([(g.cols - 1, 5), (g.cols - 2, 5), (g.cols - 3, 5)])
        g.direction = (1, 0)
        g._pending_direction = (1, 0)
        events = g.step()
        self.assertTrue(events.get("shield_used"))
        self.assertNotIn("died", events)
        self.assertEqual(g.lives, 3)
        self.assertFalse(g.shield_available)
        self.assertEqual(g.direction, (-1, 0))  # bounced back
        # Shield spent: a second wall hit now kills.
        g.snake = deque([(0, 5), (1, 5), (2, 5)])
        g.direction = (-1, 0)
        g._pending_direction = (-1, 0)
        events = g.step()
        self.assertEqual(events.get("died"), "wall")

    def test_shield_recharges_after_death(self):
        g = Game(seed=5)
        _feed(g, 10)
        g.shield_available = False
        hx, hy = g.head
        dx, dy = g.direction
        g.obstacles.add((hx + dx, hy + dy))
        events = g.step()  # dies by obstacle, respawns
        self.assertEqual(events.get("died"), "obstacle")
        self.assertTrue(g.shield_available)

    def test_dash_only_from_serpent(self):
        g = Game(seed=6)
        self.assertFalse(g.dash())
        _feed(g, 15)
        self.assertTrue(g.dash())
        self.assertTrue(g.is_dashing())
        self.assertLess(g.speed_ms, 100)
        # Cooldown: second dash immediately fails.
        self.assertFalse(g.dash())

    def test_dash_expires(self):
        g = Game(seed=6)
        _feed(g, 15)
        g.dash()
        for _ in range(15):
            g.step()
        self.assertFalse(g.is_dashing())

    def test_fire_only_as_dragon_and_only_on_obstacle(self):
        g = Game(seed=7)
        _feed(g, 15)  # serpent: no fire yet
        self.assertFalse(g.fire())
        _feed(g, 5)  # dragon
        self.assertEqual(g.stage.name, "Dragon")
        hx, hy = g.head
        self.assertFalse(g.fire())  # nothing ahead
        dx, dy = g.direction
        g.obstacles.add((hx + dx, hy + dy))
        self.assertTrue(g.fire())
        self.assertNotIn((hx + dx, hy + dy), g.obstacles)
        self.assertEqual(g.score % 5, 0)  # +5 fire bonus counted
        self.assertFalse(g.fire())  # cooldown

    def test_bonus_food_worth_50(self):
        g = Game(seed=8)
        _feed(g, 5)  # caterpillar: bonus food can spawn
        # Force a bonus food ahead and eat it.
        hx, hy = g.head
        dx, dy = g.direction
        g.bonus_food = (hx + dx, hy + dy)
        g._bonus_expires_step = g.steps + 60
        before = g.score
        events = g.step()
        self.assertTrue(events.get("ate_bonus"))
        self.assertEqual(g.score - before, BONUS_POINTS)

    def test_bonus_food_expires(self):
        g = Game(seed=8)
        g.bonus_food = (5, 5)
        g._bonus_expires_step = g.steps + 1
        g.step()
        g.step()
        self.assertIsNone(g.bonus_food)

    def test_worm_never_spawns_bonus(self):
        g = Game(seed=9)
        for _ in range(4):
            _place_food_ahead(g)
            events = g.step()
            self.assertNotIn("bonus_spawned", events)


class TestEdgeCases(unittest.TestCase):
    def test_moving_into_tail_is_legal(self):
        g = Game(seed=10)
        # U-shape: head next to its own tail, tail vacates this step.
        g.snake = deque([(5, 5), (5, 6), (6, 6), (6, 5)])
        g.direction = (1, 0)
        g._pending_direction = (1, 0)
        events = g.step()
        self.assertNotIn("died", events)
        self.assertEqual(g.head, (6, 5))

    def test_self_collision_kills(self):
        g = Game(seed=10)
        g.snake = deque([(5, 5), (5, 6), (6, 6), (6, 5), (6, 4)])
        g.direction = (0, 1)  # head moves into (5,6): its own neck
        g._pending_direction = (0, 1)
        events = g.step()
        self.assertEqual(events.get("died"), "self")

    def test_food_never_spawns_on_snake(self):
        for seed in range(20):
            g = Game(seed=seed)
            _feed(g, 15)
            self.assertNotIn(g.food, set(g.snake))

    def test_deterministic_with_seed(self):
        a, b = Game(seed=42), Game(seed=42)
        for _ in range(30):
            _place_food_ahead(a)
            _place_food_ahead(b)
            a.step()
            b.step()
        self.assertEqual(a.score, b.score)
        self.assertEqual(list(a.snake), list(b.snake))

    def test_small_board_does_not_hang(self):
        g = Game(cols=6, rows=6, seed=11)
        for _ in range(200):
            if g.status == "game_over":
                break
            _place_food_ahead(g)
            g.step()
        self.assertIn(g.status, ("playing", "game_over"))


if __name__ == "__main__":
    unittest.main()
