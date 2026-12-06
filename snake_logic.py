"""Pure game logic for Snake Evolution (stdlib only, no UI imports).

This module has no tkinter / curses dependency so it can be unit-tested
headlessly and reused by both the tkinter GUI (snake_game.py) and the
curses terminal version (snake_terminal.py). The HTML5 version
(index.html) mirrors this logic in JavaScript.

Evolution chain (by total food eaten) — a new animal every 5 foods:
    worm (0) -> caterpillar (5) -> lizard (10) -> serpent (15) -> dragon (20)

Abilities:
    worm:        none (learn the ropes)
    caterpillar: golden bonus food appears (worth 50 points)
    lizard:      Wall Shield - survives one wall hit per life (bounces back)
    serpent:     Dash (Space) - double speed for a short burst, cooldown
    dragon:      Fire Breath (F) - destroys the obstacle directly ahead,
                 plus keeps the lizard shield and the serpent dash.
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Evolution stages
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Stage:
    """One evolution stage."""

    key: str
    name: str
    min_foods: int
    speed_ms: int  # milliseconds per step (lower = faster)
    points_per_food: int
    color: str
    head_color: str
    ability: str
    description: str


STAGES = (
    Stage("worm", "Worm", 0, 160, 10, "#8bc34a", "#558b2f",
          "None",
          "A humble worm. Slow, but hungry."),
    Stage("caterpillar", "Caterpillar", 5, 140, 10, "#4caf50", "#1b5e20",
          "Golden Food",
          "Golden bonus food appears, worth 50 points."),
    Stage("lizard", "Lizard", 10, 120, 15, "#26a69a", "#004d40",
          "Wall Shield",
          "Survives one wall hit per life - bounces back instead of dying."),
    Stage("serpent", "Serpent", 15, 100, 20, "#ab47bc", "#4a148c",
          "Dash (Space)",
          "Press Space to dash at double speed. Short cooldown."),
    Stage("dragon", "Dragon", 20, 85, 30, "#ef6c00", "#bf360c",
          "Fire Breath (F)",
          "Press F to burn the obstacle ahead. Keeps Shield + Dash."),
)

# Ability timing, measured in game steps.
DASH_DURATION_STEPS = 12
DASH_COOLDOWN_STEPS = 40
FIRE_COOLDOWN_STEPS = 30
FIRE_BONUS_POINTS = 5
BONUS_POINTS = 50
BONUS_LIFETIME_STEPS = 60
BONUS_SPAWN_CHANCE = 0.25
FOODS_PER_LEVEL = 10
OBSTACLES_PER_LEVEL = 3
MAX_OBSTACLES = 24
START_LIVES = 3
START_LENGTH = 3


# ---------------------------------------------------------------------------
# Game
# ---------------------------------------------------------------------------


@dataclass
class Game:
    """The full game state. All rules live here; UIs only render it."""

    cols: int = 20
    rows: int = 20
    seed: int | None = None
    lives: int = START_LIVES

    # --- state (init in __post_init__ / reset) ---
    snake: deque = field(init=False)
    direction: tuple[int, int] = field(init=False)
    _pending_direction: tuple[int, int] = field(init=False)
    food: tuple[int, int] | None = field(init=False, default=None)
    bonus_food: tuple[int, int] | None = field(init=False, default=None)
    _bonus_expires_step: int = field(init=False, default=0)
    obstacles: set = field(init=False, default_factory=set)
    foods_eaten: int = field(init=False, default=0)
    score: int = field(init=False, default=0)
    level: int = field(init=False, default=1)
    steps: int = field(init=False, default=0)
    status: str = field(init=False, default="playing")  # playing|paused|game_over
    stage_index: int = field(init=False, default=0)
    shield_available: bool = field(init=False, default=False)
    _dash_until_step: int = field(init=False, default=0)
    _dash_ready_step: int = field(init=False, default=0)
    _fire_ready_step: int = field(init=False, default=0)
    deaths: int = field(init=False, default=0)
    _rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
        self._rng = random.Random(self.seed)
        self.reset()

    # -- derived state ------------------------------------------------------
    @property
    def stage(self) -> Stage:
        return STAGES[self.stage_index]

    @property
    def speed_ms(self) -> int:
        """Current step interval; dashing halves it (double speed)."""
        base = self.stage.speed_ms
        # Slight speed-up per level, never below 55 ms.
        base = max(55, base - (self.level - 1) * 4)
        return base // 2 if self.is_dashing() else base

    @property
    def head(self) -> tuple[int, int]:
        return self.snake[0]

    def is_dashing(self) -> bool:
        return self.steps < self._dash_until_step

    def dash_ready(self) -> bool:
        return self.stage_index >= 3 and self.steps >= self._dash_ready_step

    def fire_ready(self) -> bool:
        return self.stage_index >= 4 and self.steps >= self._fire_ready_step

    # -- setup --------------------------------------------------------------
    def reset(self) -> None:
        """Start (or restart) a fresh game, keeping the same RNG stream."""
        cx, cy = self.cols // 2, self.rows // 2
        self.snake = deque([(cx, cy), (cx - 1, cy), (cx - 2, cy)])
        self.direction = (1, 0)
        self._pending_direction = (1, 0)
        self.obstacles = set()
        self.foods_eaten = 0
        self.score = 0
        self.level = 1
        self.steps = 0
        self.status = "playing"
        self.stage_index = 0
        self.shield_available = False
        self._dash_until_step = 0
        self._dash_ready_step = 0
        self._fire_ready_step = 0
        self.deaths = 0
        self.lives = START_LIVES
        self.bonus_food = None
        self._bonus_expires_step = 0
        self.food = None
        self.spawn_food()

    # -- helpers ------------------------------------------------------------
    def _empty_cells(self) -> list[tuple[int, int]]:
        occupied = set(self.snake) | self.obstacles
        if self.food is not None:
            occupied.add(self.food)
        if self.bonus_food is not None:
            occupied.add(self.bonus_food)
        return [(x, y) for y in range(self.rows) for x in range(self.cols)
                if (x, y) not in occupied]

    def _random_empty_cell(self) -> tuple[int, int] | None:
        cells = self._empty_cells()
        return self._rng.choice(cells) if cells else None

    def spawn_food(self) -> bool:
        """Place normal food on a random empty cell. False if board is full."""
        cell = self._random_empty_cell()
        if cell is None:
            return False
        self.food = cell
        return True

    def spawn_bonus(self) -> bool:
        cell = self._random_empty_cell()
        if cell is None:
            return False
        self.bonus_food = cell
        self._bonus_expires_step = self.steps + BONUS_LIFETIME_STEPS
        return True

    def spawn_obstacles(self, count: int) -> int:
        """Add up to `count` obstacles, never near the spawn centre."""
        added = 0
        cx, cy = self.cols // 2, self.rows // 2
        safe = {(x, y) for x in range(cx - 2, cx + 3)
                for y in range(cy - 2, cy + 3)}
        for _ in range(count):
            if len(self.obstacles) >= MAX_OBSTACLES:
                break
            cells = [c for c in self._empty_cells() if c not in safe]
            if not cells:
                break
            self.obstacles.add(self._rng.choice(cells))
            added += 1
        return added

    # -- input --------------------------------------------------------------
    def set_direction(self, dx: int, dy: int) -> bool:
        """Queue a turn. Reversing into yourself is ignored. False if ignored."""
        if (dx, dy) == (0, 0):
            return False
        if (dx, dy) == (-self.direction[0], -self.direction[1]):
            return False  # no 180-degree turns
        if (dx, dy) == self.direction:
            return False
        self._pending_direction = (dx, dy)
        return True

    def toggle_pause(self) -> str:
        if self.status == "playing":
            self.status = "paused"
        elif self.status == "paused":
            self.status = "playing"
        return self.status

    def dash(self) -> bool:
        """Start a dash burst. Only the serpent (and dragon) can dash."""
        if not self.dash_ready() or self.status != "playing":
            return False
        self._dash_until_step = self.steps + DASH_DURATION_STEPS
        self._dash_ready_step = self.steps + DASH_COOLDOWN_STEPS
        return True

    def fire(self) -> bool:
        """Dragon fire breath: destroy the obstacle directly ahead."""
        if not self.fire_ready() or self.status != "playing":
            return False
        hx, hy = self.head
        dx, dy = self.direction
        target = (hx + dx, hy + dy)
        if target not in self.obstacles:
            return False  # nothing to burn; no cooldown spent
        self.obstacles.discard(target)
        self.score += FIRE_BONUS_POINTS
        self._fire_ready_step = self.steps + FIRE_COOLDOWN_STEPS
        return True

    # -- main step ----------------------------------------------------------
    def step(self) -> dict:
        """Advance one tick. Returns an events dict (empty if not playing)."""
        events: dict = {}
        if self.status != "playing":
            return events

        self.steps += 1
        self.direction = self._pending_direction

        # Bonus food expires.
        if self.bonus_food is not None and self.steps > self._bonus_expires_step:
            self.bonus_food = None
            events["bonus_expired"] = True

        hx, hy = self.head
        dx, dy = self.direction
        nx, ny = hx + dx, hy + dy

        # --- wall collision (lizard shield bounces instead of dying) ---
        if not (0 <= nx < self.cols and 0 <= ny < self.rows):
            if self.stage_index >= 2 and self.shield_available:
                self.shield_available = False
                self.direction = (-dx, -dy)
                self._pending_direction = (-dx, -dy)
                events["shield_used"] = True
                return events  # no movement this step
            self._die(events, reason="wall")
            return events

        new_head = (nx, ny)
        ate_food = new_head == self.food
        ate_bonus = new_head == self.bonus_food

        # --- self / obstacle collision ---
        # The tail cell vacates this step unless we are growing, so moving
        # into it is legal.
        body = set(self.snake)
        if not (ate_food or ate_bonus):
            body.discard(self.snake[-1])
        if new_head in body:
            self._die(events, reason="self")
            return events
        if new_head in self.obstacles:
            self._die(events, reason="obstacle")
            return events

        # --- move ---
        self.snake.appendleft(new_head)
        if ate_food or ate_bonus:
            self._eat(events, bonus=ate_bonus)
        else:
            self.snake.pop()
        return events

    def _eat(self, events: dict, bonus: bool) -> None:
        self.foods_eaten += 1
        if bonus:
            self.score += BONUS_POINTS
            self.bonus_food = None
            events["ate_bonus"] = True
            events["ate"] = True
        else:
            self.score += self.stage.points_per_food
            events["ate"] = True
            # Golden food only appears from the caterpillar stage on.
            if self.stage_index >= 1 and self.bonus_food is None:
                if self._rng.random() < BONUS_SPAWN_CHANCE:
                    self.spawn_bonus()
                    events["bonus_spawned"] = True
        if not self.spawn_food():
            # Board completely full: nothing left to eat.
            self.status = "game_over"
            events["board_full"] = True
            return
        self._check_evolution(events)
        self._check_level(events)

    def _check_evolution(self, events: dict) -> None:
        new_index = self.stage_index
        for i, stage in enumerate(STAGES):
            if self.foods_eaten >= stage.min_foods:
                new_index = i
        if new_index != self.stage_index:
            self.stage_index = new_index
            events["evolved"] = self.stage.name
            if self.stage_index >= 2:
                self.shield_available = True  # shield recharges on evolution

    def _check_level(self, events: dict) -> None:
        new_level = 1 + self.foods_eaten // FOODS_PER_LEVEL
        if new_level != self.level:
            self.level = new_level
            self.spawn_obstacles(OBSTACLES_PER_LEVEL)
            if self.stage_index >= 2:
                self.shield_available = True  # shield recharges on level-up
            events["level_up"] = new_level

    def _die(self, events: dict, reason: str) -> None:
        self.lives -= 1
        self.deaths += 1
        events["died"] = reason
        events["lives"] = self.lives
        if self.lives <= 0:
            self.status = "game_over"
            return
        # Respawn at the centre, short snake, same stage/score/level.
        cx, cy = self.cols // 2, self.rows // 2
        self.snake = deque([(cx, cy), (cx - 1, cy), (cx - 2, cy)])
        self.direction = (1, 0)
        self._pending_direction = (1, 0)
        self._dash_until_step = 0
        if self.stage_index >= 2:
            self.shield_available = True
        # If the respawn cell is somehow blocked (obstacle on centre),
        # clear obstacles touching the fresh snake.
        self.obstacles -= set(self.snake)
