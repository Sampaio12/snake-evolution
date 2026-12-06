# 🐍 Snake Evolution

Eat, evolve, survive — a snake game where you grow through five creatures:
**worm → caterpillar → lizard → serpent → dragon** 🐉

Each evolution changes your speed, points per food, colour and abilities.
A new animal appears **every 5 foods**, and the dragon arrives at 20.
There is no final win: after the dragon, keep climbing levels and chasing
your best score.

**Look:** a forest clearing — grass, dirt patches, stones and flowers —
with a different creature drawn at every stage (ringed worm, spotted
caterpillar with legs, lizard with crest and legs, scaled serpent with a
forked tongue, winged dragon with horns and fire), shiny apples for food,
soft shadows and smooth gliding movement.

Created by **Marcelo Sampaio** · MIT License

## Play it

### Option 1 — in the browser (no install)

Open `index.html` in any modern browser (double-click it, or serve the folder).
Works on desktop and mobile (on-screen D-pad included).

### Option 2 — Python, graphical (tkinter)

```bash
python3 main.py          # or: python3 snake_game.py
```

Requires Python 3.8+ only — standard library, no packages to install.

### Option 3 — Python, in the terminal (curses)

```bash
python3 main.py --terminal    # or: python3 snake_terminal.py
```

The board automatically shrinks to fit small terminals.

## How to play

| | |
|---|---|
| **Goal** | Eat the red food to grow and evolve. Avoid walls, your own body and the grey obstacles. |
| **Lives** | 3 lives. Hitting a wall, an obstacle or yourself costs 1 life. At 0 lives, game over. |
| **Levels** | Every 10 foods you level up and 3 new obstacles appear (max 24). |
| **Golden food** | From the Caterpillar on, golden food appears — worth **50 points**, but it disappears fast. |
| **Best score** | The browser version saves your best score locally (on your device only). |

## Controls

| Key | Action |
|---|---|
| Arrow keys / WASD | Move |
| `P` | Pause / resume |
| `R` | Restart |
| `Space` | Dash (Serpent and Dragon) |
| `F` | Fire breath (Dragon only) |
| `Q` | Quit (terminal version) |

## Evolution stages

| Stage | Foods | Speed | Points / food | Ability |
|---|---|---|---|---|
| 🐛 Worm | 0 | 160 ms | 10 | — |
| 🐛 Caterpillar | 5 | 140 ms | 10 | Golden food appears (+50) |
| 🦎 Lizard | 10 | 120 ms | 15 | **Wall Shield** — survives one wall hit per life, bounces back |
| 🐍 Serpent | 15 | 100 ms | 20 | **Dash (Space)** — double speed for a short burst, with cooldown |
| 🐉 Dragon | 20 | 85 ms | 30 | **Fire Breath (F)** — burns the obstacle ahead (+5 pts). Keeps Shield + Dash |

Speed also increases slightly with each level (never faster than 55 ms/step).

## Project structure

```
snake-evolution/
├── index.html              # HTML5/JS version — single file, playable in a browser
├── snake_logic.py          # Pure game rules (no UI) — shared by both Python versions
├── snake_game.py           # tkinter GUI
├── snake_terminal.py       # curses terminal version
├── main.py                 # Entry point: --terminal for terminal, --test for tests
├── tests/
│   ├── test_snake_logic.py # 32 unit tests (unittest, stdlib only)
│   └── playtest_html.js    # Node playtest of the HTML version (43 checks)
├── README.md               # This file (English)
├── README-pt.md            # Portuguese version
└── LICENSE                 # MIT
```

The Python logic (`snake_logic.py`) and the JavaScript logic in `index.html`
implement the **same rules and numbers**, and both are covered by tests —
so a fix in one version can be checked against the other.

## Tests

```bash
python3 -m unittest discover -s tests -v   # Python: 31 tests
node tests/playtest_html.js                 # HTML/JS: 42 checks, incl. a 500-step simulated playthrough
python3 main.py --test                      # same Python tests via the entry point
```

No third-party packages needed: Python tests use `unittest`, the HTML
playtest uses Node's built-in `assert`.

## License

MIT — see [LICENSE](LICENSE). Free to use, modify and share.
