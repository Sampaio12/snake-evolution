"""Snake Evolution - curses terminal version (Python stdlib only).

Run:  python3 snake_terminal.py     (or: python3 main.py --terminal)
Keys: Arrows / WASD move - P pause - R restart - Space dash (Serpent+) -
      F fire breath (Dragon) - Q quit.
"""

from __future__ import annotations

import curses
import time

from snake_logic import Game

HEAD_CHARS = {0: "o", 1: "O", 2: "O", 3: "S", 4: "D"}
BODY_CHARS = {0: "o", 1: "o", 2: "l", 3: "s", 4: "d"}


def _put(stdscr, y: int, x: int, text: str) -> None:
    """Draw text, silently skipping anything outside the terminal."""
    try:
        max_y, max_x = stdscr.getmaxyx()
        if 0 <= y < max_y and 0 <= x < max_x:
            stdscr.addstr(y, x, text[: max(0, max_x - x - 1)])
    except curses.error:
        pass


def _putch(stdscr, y: int, x: int, ch: str) -> None:
    try:
        max_y, max_x = stdscr.getmaxyx()
        if 0 <= y < max_y and 0 <= x < max_x:
            stdscr.addch(y, x, ch)
    except curses.error:
        pass


def draw(stdscr, game: Game, flash: str) -> None:
    stdscr.clear()
    stage = game.stage
    _put(stdscr, 0, 0, f"Score {game.score}  Lives {game.lives}  "
                       f"Level {game.level}  {stage.name}  "
                       f"({stage.ability})")
    # Board border.
    for x in range(game.cols + 2):
        _putch(stdscr, 1, x, "#")
        _putch(stdscr, game.rows + 2, x, "#")
    for y in range(game.rows + 2):
        _putch(stdscr, y + 1, 0, "#")
        _putch(stdscr, y + 1, game.cols + 1, "#")
    for ox, oy in game.obstacles:
        _putch(stdscr, oy + 2, ox + 1, "X")
    if game.food is not None:
        _putch(stdscr, game.food[1] + 2, game.food[0] + 1, "*")
    if game.bonus_food is not None:
        _putch(stdscr, game.bonus_food[1] + 2, game.bonus_food[0] + 1, "$")
    for i, (sx, sy) in enumerate(game.snake):
        ch = HEAD_CHARS[game.stage_index] if i == 0 else BODY_CHARS[game.stage_index]
        _putch(stdscr, sy + 2, sx + 1, ch)
    status = {
        "playing": flash,
        "paused": "PAUSED - press P to resume",
        "game_over": f"GAME OVER - Score {game.score} - reached {stage.name}. "
                     "Press R to restart, Q to quit.",
    }[game.status]
    _put(stdscr, game.rows + 3, 0, status)
    _put(stdscr, game.rows + 4, 0,
         "Arrows/WASD move | P pause | R restart | Space dash | F fire | Q quit")
    stdscr.refresh()


def run(stdscr) -> None:
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.timeout(0)
    # Size the board to the real terminal (HUD + board + 2 footer lines).
    max_y, max_x = stdscr.getmaxyx()
    cols = max(10, min(20, max_x - 3))
    rows = max(10, min(20, max_y - 6))
    game = Game(cols=cols, rows=rows)
    flash = ""
    keys = {
        curses.KEY_UP: (0, -1), curses.KEY_DOWN: (0, 1),
        curses.KEY_LEFT: (-1, 0), curses.KEY_RIGHT: (1, 0),
        ord("w"): (0, -1), ord("s"): (0, 1),
        ord("a"): (-1, 0), ord("d"): (1, 0),
        ord("W"): (0, -1), ord("S"): (0, 1),
        ord("A"): (-1, 0), ord("D"): (1, 0),
    }
    while True:
        key = stdscr.getch()
        if key in keys:
            game.set_direction(*keys[key])
        elif key in (ord("p"), ord("P")):
            if game.status != "game_over":
                game.toggle_pause()
        elif key in (ord("r"), ord("R")):
            game.reset()
            flash = ""
        elif key == ord(" "):
            game.dash()
        elif key in (ord("f"), ord("F")):
            game.fire()
        elif key in (ord("q"), ord("Q")):
            return
        events = game.step()
        if events.get("evolved"):
            flash = f"EVOLVED! You are now a {events['evolved']}!"
        elif events.get("level_up"):
            flash = f"LEVEL {events['level_up']}! More obstacles!"
        elif events.get("died"):
            flash = f"Ouch! Hit {events['died']}. {game.lives} lives left."
        elif events.get("ate_bonus"):
            flash = "Golden food! +50!"
        draw(stdscr, game, flash)
        time.sleep(game.speed_ms / 1000.0 if game.status == "playing" else 0.12)


def main() -> None:
    curses.wrapper(run)


if __name__ == "__main__":
    main()
