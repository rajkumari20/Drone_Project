"""
============================================================
  astar.py  –  Simple A* Reference Implementation
  Autonomous UAV Path Planning & Obstacle Avoidance Simulation
  MCA Major Project
============================================================

This file provides a SIMPLE, beginner-friendly A* implementation
that works directly with the raw grid (no weight map needed).

It is kept separate as a clean teaching reference.
The optimised, weather-aware version is in pathfinders.py.

Usage (from main.py or standalone):
    from astar import astar
    path = astar(grid, start=(0,0), goal=(19,19))
"""

import heapq


# ──────────────────────────────────────────────────────────────────
#  Manhattan distance heuristic
# ──────────────────────────────────────────────────────────────────

def heuristic(a: tuple, b: tuple) -> int:
    """
    Manhattan distance between cells a and b.

    For a 4-connected grid this is admissible (never over-estimates),
    which guarantees A* returns the optimal shortest path.

      Manhattan distance = |row_a - row_b| + |col_a - col_b|

    Example:
        heuristic((0, 0), (3, 4)) → 7
    """
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ──────────────────────────────────────────────────────────────────
#  A* Algorithm
# ──────────────────────────────────────────────────────────────────

def astar(grid, start: tuple, goal: tuple):
    """
    A* Search  –  find the shortest path on a binary obstacle grid.

    How it works
    ============
    1. Maintain an OPEN SET (min-heap) of nodes to explore,
       ordered by f(n) = g(n) + h(n).
    2. Always expand the node with the LOWEST f value first.
    3. When the goal is popped, trace back via came_from to get path.

    Parameters
    ----------
    grid  : 2-D NumPy array  (0 = free, 1 = obstacle)
    start : (row, col) tuple  –  start position
    goal  : (row, col) tuple  –  destination

    Returns
    -------
    path  : list of (row, col) tuples from start to goal (inclusive),
            or None if no path exists.
    """
    rows, cols = grid.shape

    # Priority queue: entries are (f_score, node)
    # We use a counter to break ties and avoid comparing tuples
    open_set = []
    counter  = 0
    heapq.heappush(open_set, (heuristic(start, goal), counter, start))

    # came_from[n] = the node that leads to n on the best path
    came_from: dict = {}

    # g_score[n] = cheapest cost found so far from start to n
    g_score: dict = {start: 0}

    # 4-directional movement: up, down, left, right
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

    while open_set:
        # Get node with lowest f = g + h
        _, _, current = heapq.heappop(open_set)

        # ── Goal check ────────────────────────────────────────────
        if current == goal:
            # Reconstruct path by tracing came_from back to start
            path    = []
            node    = current
            while node in came_from:
                path.append(node)
                node = came_from[node]
            path.append(start)
            path.reverse()           # Reverse to get start → goal order
            return path

        # ── Explore neighbours ────────────────────────────────────
        cr, cc = current
        for dr, dc in directions:
            nr, nc    = cr + dr, cc + dc
            neighbour = (nr, nc)

            # Check grid bounds
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue

            # Skip obstacles (blocked cells)
            if grid[nr, nc] == 1:
                continue

            # Each step costs 1 (uniform step cost on simple grid)
            tentative_g = g_score[current] + 1

            # If this is a cheaper way to reach neighbour → update
            if tentative_g < g_score.get(neighbour, float('inf')):
                came_from[neighbour] = current
                g_score[neighbour]   = tentative_g
                f_score              = tentative_g + heuristic(neighbour, goal)
                counter += 1
                heapq.heappush(open_set, (f_score, counter, neighbour))

    # ── No path found ─────────────────────────────────────────────
    return None
