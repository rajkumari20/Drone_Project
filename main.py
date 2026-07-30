"""
============================================================
  main.py  –  Application Entry Point
  Autonomous UAV Path Planning & Obstacle Avoidance Simulation
  MCA Major Project
============================================================

Run this file to launch the complete UAV simulator:

    python main.py

What happens:
  1. Creates the UAVEnvironment (20×20 grid with obstacles & storms)
  2. Runs A*, Dijkstra, and Greedy BFS for a quick console report
  3. Launches the interactive Pygame visualizer

Controls (in the simulator window):
    SPACE  –  Restart drone animation
    W      –  Toggle weather / storm zones
    R      –  Recalculate all paths
    ESC    –  Exit simulator

    Click on grid with modes:
      SET GOAL     – click to reposition the goal
      SET START    – click to reposition the start
      OBSTACLES    – click & drag to draw/erase walls
    Buttons:
      CLEAR MAP    – erase all obstacles
      GEN MAZE     – generate a random obstacle field
      STORMS: ON/OFF – toggle weather visually
"""

import sys
import numpy as np

from environment import UAVEnvironment
from pathfinders  import run_pathfinder
from astar        import astar as simple_astar
from visualization import visualize


# ──────────────────────────────────────────────────────────────────
#  ANSI colour helpers for terminal output
# ──────────────────────────────────────────────────────────────────
CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
PURPLE = "\033[95m"
RESET  = "\033[0m"
BOLD   = "\033[1m"


def _bar(width: int, fill_char: str = "█") -> str:
    """Create a simple progress-bar string of given width."""
    return fill_char * width


def print_header():
    """Print project title banner."""
    print()
    print(CYAN + "=" * 65 + RESET)
    print(BOLD + CYAN +
          "  Autonomous UAV Path Planning & Obstacle Avoidance Simulation" +
          RESET)
    print(BOLD + "  MCA Major Project  |  AI Search Algorithms" + RESET)
    print(CYAN + "=" * 65 + RESET)
    print()


def print_environment_info(env: UAVEnvironment):
    """Display grid environment summary."""
    print(GREEN + "  [ENVIRONMENT]" + RESET)
    print(f"    {env.summary()}")
    print()


def print_algorithm_report(metrics: dict):
    """
    Print a formatted comparison table of all three algorithm results
    to the terminal, highlighting the best performer per metric.
    """
    ALGO_NAMES = ["A* Search", "Dijkstra", "Greedy BFS"]
    COL_COLORS = [CYAN, PURPLE, RED]

    print(GREEN + "  [PATH PLANNING RESULTS]" + RESET)
    print()

    # Header
    print(f"  {'METRIC':<24}", end="")
    for name, col in zip(ALGO_NAMES, COL_COLORS):
        print(col + f"  {name:<18}" + RESET, end="")
    print()
    print("  " + "-" * 66)

    def best_row(label, values, fmt_str, lower=True):
        """Print one row, bolding the best value."""
        row_vals = []
        for v in values:
            try:
                row_vals.append(float(str(v).replace("N/A", "999999")))
            except Exception:
                row_vals.append(float("inf"))
        best_i = row_vals.index(min(row_vals) if lower else max(row_vals))
        print(f"  {label:<24}", end="")
        for i, (v, col) in enumerate(zip(values, COL_COLORS)):
            star = " ✦" if i == best_i else ""
            print(col + f"  {fmt_str.format(v)}{star:<17}" + RESET, end="")
        print()

    def get_len(m):
        return len(m["path"]) if m["path"] else "N/A"

    def get_cost(m):
        return f"{m['cost']:.1f}" if m["path"] else "N/A"

    def get_nodes(m):
        return m["explored"]

    def get_time(m):
        t = m["time_us"]
        return f"{t / 1000:.3f} ms" if t >= 1000 else f"{t:.1f} µs"

    best_row("Path Length (steps)",
             [get_len(metrics[n])   for n in ALGO_NAMES],   "{}", lower=True)
    best_row("Total Weighted Cost",
             [get_cost(metrics[n])  for n in ALGO_NAMES],   "{}", lower=True)
    best_row("Nodes Explored",
             [get_nodes(metrics[n]) for n in ALGO_NAMES],   "{}", lower=True)
    best_row("Execution Time",
             [get_time(metrics[n])  for n in ALGO_NAMES],   "{}", lower=True)

    print()

    # Insight summary
    print(YELLOW + "  [ANALYSIS INSIGHTS]" + RESET)
    print(f"  A*  balances cost + direction → optimal path, fewest expansions.")
    print(f"  Dijkstra explores 360° → optimal but expands far more nodes than A*.")
    print(f"  Greedy BFS is fast but may pick suboptimal / storm-heavy paths.")
    print()


def main():
    """Application entry point."""

    print_header()

    # ── 1. Build the environment ──────────────────────────────────
    env = UAVEnvironment(rows=20, cols=20)
    env.weather_active = True
    env.compute_weights()

    start = env.start    # (0, 0)
    goal  = env.goal     # (18, 18)

    print_environment_info(env)

    # ── 2. Quick A* sanity check (simple reference implementation) ─
    print(GREEN + "  [SIMPLE A* REFERENCE CHECK]" + RESET)
    simple_path = simple_astar(env.grid, start, goal)
    if simple_path:
        print(f"    Path found: {len(simple_path)} steps  "
              f"| First 5 nodes: {simple_path[:5]}")
    else:
        print(RED + "    No path found by simple A*!" + RESET)
    print()

    # ── 3. Run all three optimised algorithms ─────────────────────
    ALGO_NAMES = ["A* Search", "Dijkstra", "Greedy BFS"]
    metrics = {}
    for name in ALGO_NAMES:
        metrics[name] = run_pathfinder(
            name, env.grid, env.weights, start, goal
        )

    print_algorithm_report(metrics)

    # ── 4. Launch the interactive Pygame visualiser ───────────────
    print(CYAN + "  [LAUNCHING SIMULATOR]" + RESET)
    print("  Close the window or press ESC to exit.\n")

    visualize(env.grid, simple_path, start, goal)


if __name__ == "__main__":
    main()
