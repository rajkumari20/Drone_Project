#!/usr/bin/env python3
"""
============================================================
  launch_pygame.py  –  Standalone Pygame Launcher
  Launches the UAV Pygame visualizer with a saved environment
  state passed via a temporary JSON file.
============================================================
Usage:
    python launch_pygame.py <path_to_state_json>
"""
import sys
import json
import numpy as np
from visualization import visualize


def main():
    if len(sys.argv) < 2:
        print("Usage: launch_pygame.py <state_file.json>")
        sys.exit(1)

    state_path = sys.argv[1]
    with open(state_path, 'r') as f:
        state = json.load(f)

    grid = np.array(state['grid'], dtype=np.int8)
    start = tuple(state['start'])
    goal = tuple(state['goal'])
    weather_active = state.get('weather_active', True)
    storms = state.get('storms', [])

    # Launch the interactive Pygame visualizer
    print(f"🚁 Launching Pygame Simulator with grid {grid.shape} | Start={start} | Goal={goal} | Weather={'ON' if weather_active else 'OFF'} | Storms={len(storms)}")
    visualize(grid, None, start, goal, storms=storms, weather_active=weather_active)


if __name__ == "__main__":
    main()

