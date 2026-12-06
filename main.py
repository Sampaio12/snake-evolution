"""Snake Evolution - entry point.

Usage:
    python3 main.py               # tkinter GUI (default)
    python3 main.py --terminal    # curses terminal version
    python3 main.py --test        # run the unit tests
"""

import argparse
import sys


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Snake Evolution")
    parser.add_argument("--terminal", action="store_true",
                        help="play in the terminal (curses) instead of tkinter")
    parser.add_argument("--test", action="store_true",
                        help="run the unit tests and exit")
    args = parser.parse_args(argv)

    if args.test:
        import os
        import unittest
        here = os.path.dirname(os.path.abspath(__file__))
        suite = unittest.defaultTestLoader.discover(os.path.join(here, "tests"))
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if result.wasSuccessful() else 1
    if args.terminal:
        from snake_terminal import main as terminal_main
        terminal_main()
    else:
        from snake_game import main as gui_main
        gui_main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
