"""Snake Evolution - tkinter GUI (Python stdlib only).

Run:  python3 snake_game.py     (or: python3 main.py)
Keys: Arrows / WASD move - P pause - R restart - Space dash (Serpent+) -
      F fire breath (Dragon)
"""

from __future__ import annotations

import tkinter as tk

from snake_logic import Game, STAGES

CELL = 30
COLS, ROWS = 20, 20
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL

OBSTACLE_COLOR = "#37474f"
FOOD_COLOR = "#e53935"
BONUS_COLOR = "#ffb300"
GRID_COLOR = "#1b2a1e"
BG_COLOR = "#0d1b0f"


class SnakeGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.game = Game(cols=COLS, rows=ROWS)
        self.root.title("Snake Evolution - by Marcelo Sampaio")
        self.root.resizable(False, False)

        self.hud = tk.Label(root, font=("Consolas", 12, "bold"),
                            bg="#111111", fg="#c8e6c9", anchor="w", padx=8)
        self.hud.pack(fill="x")
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT,
                                bg=BG_COLOR, highlightthickness=0)
        self.canvas.pack()
        self.banner = tk.Label(root, font=("Consolas", 12, "bold"),
                               bg="#111111", fg="#ffd54f", anchor="center")
        self.banner.pack(fill="x")
        self.help = tk.Label(
            root, text="Arrows/WASD move  |  P pause  |  R restart  |  "
                       "Space dash (Serpent+)  |  F fire (Dragon)",
            font=("Consolas", 10), bg="#111111", fg="#90a4ae")
        self.help.pack(fill="x")

        for key, direction in (("<Up>", (0, -1)), ("<Down>", (0, 1)),
                               ("<Left>", (-1, 0)), ("<Right>", (1, 0)),
                               ("w", (0, -1)), ("s", (0, 1)),
                               ("a", (-1, 0)), ("d", (1, 0)),
                               ("W", (0, -1)), ("S", (0, 1)),
                               ("A", (-1, 0)), ("D", (1, 0))):
            self.root.bind(key, lambda e, d=direction: self.game.set_direction(*d))
        self.root.bind("p", lambda e: self._pause())
        self.root.bind("P", lambda e: self._pause())
        self.root.bind("r", lambda e: self._restart())
        self.root.bind("R", lambda e: self._restart())
        self.root.bind("<space>", lambda e: self.game.dash())
        self.root.bind("f", lambda e: self.game.fire())
        self.root.bind("F", lambda e: self.game.fire())

        self._flash = ""
        self._tick()

    # -- actions ------------------------------------------------------------
    def _pause(self) -> None:
        if self.game.status != "game_over":
            self.game.toggle_pause()

    def _restart(self) -> None:
        self.game.reset()
        self._flash = ""

    # -- loop ---------------------------------------------------------------
    def _tick(self) -> None:
        events = self.game.step()
        if events.get("evolved"):
            self._flash = (f"EVOLVED! You are now a {events['evolved']} - "
                           f"{self.game.stage.ability}")
        elif events.get("level_up"):
            self._flash = f"LEVEL {events['level_up']}! More obstacles ahead..."
        elif events.get("died"):
            self._flash = (f"Ouch! Hit {events['died']}. "
                           f"{self.game.lives} {'life' if self.game.lives == 1 else 'lives'} left.")
        elif events.get("ate_bonus"):
            self._flash = "Golden food! +50 points!"
        self._draw()
        delay = self.game.speed_ms if self.game.status == "playing" else 120
        self.root.after(delay, self._tick)

    # -- drawing ------------------------------------------------------------
    def _draw(self) -> None:
        g, c = self.game, self.canvas
        c.delete("all")
        # Grid dots (cheap, subtle).
        for x in range(0, WIDTH, CELL):
            c.create_line(x, 0, x, HEIGHT, fill=GRID_COLOR)
        for y in range(0, HEIGHT, CELL):
            c.create_line(0, y, WIDTH, y, fill=GRID_COLOR)
        # Obstacles.
        for ox, oy in g.obstacles:
            c.create_rectangle(ox * CELL + 2, oy * CELL + 2,
                               (ox + 1) * CELL - 2, (oy + 1) * CELL - 2,
                               fill=OBSTACLE_COLOR, outline="#607d8b")
        # Food.
        if g.food is not None:
            fx, fy = g.food
            c.create_oval(fx * CELL + 6, fy * CELL + 6,
                          (fx + 1) * CELL - 6, (fy + 1) * CELL - 6,
                          fill=FOOD_COLOR, outline="#ff8a80")
        # Bonus food (pulsing gold).
        if g.bonus_food is not None:
            bx, by = g.bonus_food
            r = 7 if (g.steps % 2 == 0) else 10
            c.create_oval(bx * CELL + 15 - r, by * CELL + 15 - r,
                          bx * CELL + 15 + r, by * CELL + 15 + r,
                          fill=BONUS_COLOR, outline="#fff176")
        # Snake: tail to head so the head draws on top.
        stage = g.stage
        for i, (sx, sy) in enumerate(reversed(g.snake)):
            is_head = i == len(g.snake) - 1
            color = stage.head_color if is_head else stage.color
            c.create_rectangle(sx * CELL + 2, sy * CELL + 2,
                               (sx + 1) * CELL - 2, (sy + 1) * CELL - 2,
                               fill=color, outline="")
            if is_head:
                # Eyes point in the moving direction.
                dx, dy = g.direction
                ex, ey = sx * CELL + 15 + dx * 6, sy * CELL + 15 + dy * 6
                perp = (-dy, dx)
                for s in (-1, 1):
                    c.create_oval(ex + perp[0] * 6 * s - 3, ey + perp[1] * 6 * s - 3,
                                  ex + perp[0] * 6 * s + 3, ey + perp[1] * 6 * s + 3,
                                  fill="white", outline="")
        # Dragon gets a little flame on its head.
        if g.stage_index == 4 and g.snake:
            hx, hy = g.head
            dx, dy = g.direction
            c.create_text(hx * CELL + 15 + dx * 14, hy * CELL + 15 + dy * 14,
                          text="\U0001f525", font=("Segoe UI Emoji", 12))

        shield = "🛡 Shield ready" if g.shield_available else ""
        dash = "⚡ Dash ready" if g.dash_ready() else ""
        fire = "🔥 Fire ready" if g.fire_ready() else ""
        abilities = "  ".join(a for a in (shield, dash, fire) if a)
        self.hud.config(
            text=f"Score {g.score}   Lives {'❤' * g.lives}{'♡' * (3 - g.lives)}"
                 f"   Level {g.level}   {g.stage.name}   {abilities}")
        if g.status == "game_over":
            self.banner.config(text=f"GAME OVER - Score {g.score} - "
                                    f"reached {g.stage.name}. Press R to play again!")
            c.create_text(WIDTH // 2, HEIGHT // 2, text="GAME OVER",
                          font=("Consolas", 36, "bold"), fill="#ff5252")
        elif g.status == "paused":
            self.banner.config(text="PAUSED - press P to resume")
        elif self._flash:
            self.banner.config(text=self._flash)
        else:
            self.banner.config(
                text=f"Evolution {g.stage_index + 1}/5 - next: "
                     f"{STAGES[g.stage_index + 1].name if g.stage_index < 4 else 'MAX - Dragon!'}"
                     f" at {STAGES[g.stage_index + 1].min_foods if g.stage_index < 4 else '-'} foods")


def main() -> None:
    root = tk.Tk()
    SnakeGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
