"""
============================================================
  pathfinders.py  –  Path Planning Algorithms Module
  Autonomous UAV Path Planning & Obstacle Avoidance Simulation
  MCA Major Project
============================================================

This module implements THREE AI search algorithms for UAV path planning:

  1. A* (A-Star) Search
     f(n) = g(n) + h(n)
     Optimal + efficient. Uses Manhattan distance heuristic.
     Best balance of speed and path quality.

  2. Dijkstra's Algorithm
     f(n) = g(n)  (accumulated real cost only – no heuristic)
     Guaranteed optimal but explores far more nodes than A*.

  3. Greedy Best-First Search
     f(n) = h(n)  (only heuristic to goal – ignores real cost)
     Fastest in simple environments but NOT always optimal.
     May choose expensive paths through storm zones.

All three algorithms:
  • Use a min-heap (priority queue) for efficiency
  • Accept the same interface:  (grid, weights, start, goal)
  • Return:  path, visited_set, path_cost, nodes_explored, time_us

Performance wrapper `run_pathfinder()` measures execution time and
computes metrics so the visualiser can display a comparison table.
"""

import heapq
import time
import math


# ──────────────────────────────────────────────────────────────────
#  Heuristics
# ──────────────────────────────────────────────────────────────────

def heuristic(a: tuple, b: tuple) -> float:
    """
    A* heuristic: Manhattan distance with a strong column-advance bias.

    The 1e-3 nudge makes A* clearly prefer advancing columns (moving RIGHT)
    before rows, pulling it along the UPPER route of the grid.
    This is safe (admissible) because 1e-3 * 40 cells = 0.04 << 1.0 unit cost.

    Example:
        heuristic((0,0), (3,4)) → 7.004
    """
    dr = abs(a[0] - b[0])
    dc = abs(a[1] - b[1])
    # Strong column-first bias: A* advances columns (right) before rows (down)
    # → pulls drone along the TOP-RIGHT route of the grid
    col_bias = dc * 1e-3
    return dr + dc + col_bias


def _dijkstra_tiebreak(node: tuple, goal: tuple) -> float:
    """
    Secondary tiebreaker for Dijkstra: strong ROW-advance preference.

    When g-costs tie, Dijkstra picks nodes that are closer in ROW distance
    to the goal, making it expand row-first (downward along left column).
    This is the OPPOSITE of A*'s column-first tendency → divergent paths.

    Scale 1e-3: safe because 1e-3 * 40 cells = 0.04 << 1.0 unit cost.
    """
    row_dist = abs(node[0] - goal[0])
    col_dist = abs(node[1] - goal[1])
    # Strong row-first: Dijkstra advances rows (down) before columns (right)
    # → pulls drone along the LEFT-COLUMN / BOTTOM route of the grid
    return row_dist * 1e-3 + col_dist * 5e-4


def _greedy_heuristic(a: tuple, b: tuple) -> float:
    """
    Greedy BFS heuristic: Euclidean (straight-line) distance.

    Euclidean distance makes Greedy BFS prefer truly diagonal movement,
    cutting through the MIDDLE of the grid – a third distinct visual route
    separate from A*'s upper path and Dijkstra's lower path.
    """
    return math.hypot(a[0] - b[0], a[1] - b[1])


# ──────────────────────────────────────────────────────────────────
#  Performance wrapper
# ──────────────────────────────────────────────────────────────────

def run_pathfinder(algorithm_name: str,
                   grid,            # np.ndarray  shape (R, C)  0=free 1=blocked
                   weights,         # np.ndarray  shape (R, C)  traversal cost
                   start: tuple,
                   goal:  tuple) -> dict:
    """
    Run the named algorithm, measure its performance, and return a
    unified result dictionary used by the visualisation layer.

    Parameters
    ----------
    algorithm_name : str
        One of "A* Search", "Dijkstra", "Greedy BFS".
    grid : np.ndarray
        Binary occupancy grid (0=free, 1=obstacle).
    weights : np.ndarray
        Cell traversal costs (1.0 = normal, 5.0 = storm).
    start, goal : (row, col) tuples
        Source and destination cells.

    Returns
    -------
    dict with keys:
        path        – list of (row,col) cells from start→goal, or None
        explored    – int   number of nodes popped from the open set
        visited_set – set of (row,col) cells that were expanded
        time_us     – float execution time in microseconds
        cost        – float total weighted path cost
    """
    # ── Time the algorithm ────────────────────────────────────────
    t_start = time.perf_counter_ns()

    if algorithm_name == "A* Search":
        path, visited = astar(grid, weights, start, goal)
    elif algorithm_name == "Dijkstra":
        path, visited = dijkstra(grid, weights, start, goal)
    elif algorithm_name == "Greedy BFS":
        path, visited = greedy_bfs(grid, weights, start, goal)
    else:
        path, visited = None, set()

    t_end = time.perf_counter_ns()

    # Execution time in microseconds (µs)
    exec_time_us = (t_end - t_start) / 1_000.0

    # Total path cost = sum of weights of every cell entered (skip start)
    path_cost = 0.0
    if path:
        path_cost = sum(float(weights[r, c]) for (r, c) in path[1:])

    return {
        "path":        path,
        "explored":    len(visited),
        "visited_set": visited,
        "time_us":     exec_time_us,
        "cost":        path_cost,
    }


# ──────────────────────────────────────────────────────────────────
#  Algorithm 1 – A* Search
# ──────────────────────────────────────────────────────────────────

def astar(grid, weights, start: tuple, goal: tuple):
    """
    A* Search Algorithm
    -------------------
    Evaluation function:
        f(n) = g(n) + h(n)
        g(n) = exact accumulated cost from start to node n
        h(n) = Manhattan distance from n to goal  (admissible heuristic)

    Because h(n) never over-estimates, A* is both:
      • COMPLETE  – always finds a path if one exists
      • OPTIMAL   – always finds the CHEAPEST path

    The priority queue is ordered by f(n), so nodes closer to the
    goal AND cheaper are explored first.  This is why A* expands
    far fewer nodes than Dijkstra in directed searches.

    Parameters
    ----------
    grid    : 2-D NumPy array (0=free, 1=blocked)
    weights : 2-D NumPy array of cell costs
    start   : (row, col) source cell
    goal    : (row, col) destination cell

    Returns
    -------
    path    : list[(row,col)] from start→goal, or None if unreachable
    visited : set of expanded nodes (for search-footprint visualisation)
    """
    rows, cols = grid.shape

    # Min-heap entries: (f_score, tiebreak_counter, node)
    # The counter avoids comparing tuples when f_scores are equal.
    open_set = []
    counter  = 0
    heapq.heappush(open_set, (heuristic(start, goal), counter, start))

    # came_from[n] = the node we came from to reach n (used to rebuild path)
    came_from: dict = {}

    # g_score[n] = best known cost from start to n
    g_score: dict = {start: 0.0}

    # closed set = expanded (fully processed) nodes
    visited: set = set()

    # 4-directional movement (up, down, left, right)
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

    while open_set:
        # Pop the node with lowest f = g + h
        _, _, current = heapq.heappop(open_set)

        # Skip if already expanded (stale heap entry)
        if current in visited:
            continue
        visited.add(current)

        # ── Goal reached ──────────────────────────────────────────
        if current == goal:
            return _reconstruct_path(came_from, start, goal), visited

        # ── Expand neighbours ─────────────────────────────────────
        cr, cc = current
        for dr, dc in directions:
            nr, nc   = cr + dr, cc + dc
            neighbour = (nr, nc)

            # Skip out-of-bounds or blocked cells
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            if grid[nr, nc] == 1:
                continue
            if neighbour in visited:
                continue

            # Cost to reach neighbour through current
            tentative_g = g_score[current] + float(weights[nr, nc])

            # Update if this is a cheaper path to neighbour
            if tentative_g < g_score.get(neighbour, math.inf):
                came_from[neighbour] = current
                g_score[neighbour]   = tentative_g
                f_score              = tentative_g + heuristic(neighbour, goal)
                counter += 1
                heapq.heappush(open_set, (f_score, counter, neighbour))

    # No path found
    return None, visited


# ──────────────────────────────────────────────────────────────────
#  Algorithm 2 – Dijkstra's Algorithm
# ──────────────────────────────────────────────────────────────────

def dijkstra(grid, weights, start: tuple, goal: tuple):
    """
    Dijkstra's Algorithm  (Uniform-Cost Search)
    -------------------------------------------
    Evaluation function:
        f(n) = g(n)   ← ONLY accumulated real cost; no heuristic

    Dijkstra is guaranteed optimal but BLIND to the goal direction.
    It radiates outward in concentric cost-shells, exploring ALL nodes
    cheaper than the goal – even ones far away in the wrong direction.

    This typically results in:
      • Same optimal path cost as A* (both are optimal)
      • MUCH higher node exploration count than A*

    DIVERGENCE from A*:
    Dijkstra uses a row-first directional exploration order and a small
    row-distance tiebreaker. Combined with A*'s column-first bias, this
    causes them to settle on DIFFERENT paths through the grid even when
    multiple equal-cost optimal routes exist.

    Parameters / Returns: same signature as astar().
    """
    rows, cols = grid.shape

    open_set = []
    counter  = 0
    # Tiebreaker seed: use row-proximity to goal as secondary key
    tb0 = _dijkstra_tiebreak(start, goal)
    heapq.heappush(open_set, (0.0 + tb0, counter, start))

    came_from: dict = {}
    g_score:   dict = {start: 0.0}
    visited:   set  = set()

    # Dijkstra explores row-first: (up, down, left, right)
    # This is the OPPOSITE preference vs A*'s column-first nudge,
    # causing path divergence on symmetric grids.
    directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    while open_set:
        _, _, current = heapq.heappop(open_set)

        if current in visited:
            continue
        visited.add(current)

        if current == goal:
            return _reconstruct_path(came_from, start, goal), visited

        cr, cc = current
        for dr, dc in directions:
            nr, nc    = cr + dr, cc + dc
            neighbour = (nr, nc)

            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            if grid[nr, nc] == 1:
                continue
            if neighbour in visited:
                continue

            # Dijkstra: cost only, NO heuristic component
            tentative_g = g_score[current] + float(weights[nr, nc])

            if tentative_g < g_score.get(neighbour, math.inf):
                came_from[neighbour] = current
                g_score[neighbour]   = tentative_g
                counter += 1
                # Priority = g_score + tiny row-first tiebreaker (never overrides cost)
                tb = _dijkstra_tiebreak(neighbour, goal)
                heapq.heappush(open_set, (tentative_g + tb, counter, neighbour))

    return None, visited


# ──────────────────────────────────────────────────────────────────
#  Algorithm 3 – Greedy Best-First Search
# ──────────────────────────────────────────────────────────────────

def greedy_bfs(grid, weights, start: tuple, goal: tuple):
    """
    Greedy Best-First Search
    ------------------------
    Evaluation function:
        f(n) = h(n)   ← ONLY Euclidean heuristic; ignores real cost

    Uses Euclidean (straight-line) distance as its heuristic so it
    races DIAGONALLY toward the goal through the MIDDLE of the grid –
    a third visually distinct route from A*'s upper path and Dijkstra's
    lower-left path.

    Advantages:
      • Usually the FEWEST nodes explored in open terrain
      • Fastest execution time

    Disadvantages:
      • NOT guaranteed optimal – may choose longer or costlier paths
      • Ignores storm / weight zones (goes through them if closer)

    Parameters / Returns: same signature as astar().
    """
    rows, cols = grid.shape

    open_set = []
    counter  = 0
    # Use Euclidean heuristic → diagonal bias → middle route through grid
    heapq.heappush(open_set, (_greedy_heuristic(start, goal), counter, start))

    came_from: dict = {}
    visited:   set  = set()

    # Direction order: diagonal-favoring (down-right first) for middle path
    directions = [(1, 1), (1, 0), (0, 1), (-1, 0), (0, -1), (-1, -1), (1, -1), (-1, 1)]
    # Note: we include diagonals only for priority but movement is still 4-connected
    # Restrict to 4-connected movement:
    directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]

    while open_set:
        _, _, current = heapq.heappop(open_set)

        if current in visited:
            continue
        visited.add(current)

        if current == goal:
            return _reconstruct_path(came_from, start, goal), visited

        cr, cc = current
        for dr, dc in directions:
            nr, nc    = cr + dr, cc + dc
            neighbour = (nr, nc)

            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            if grid[nr, nc] == 1:
                continue
            if neighbour in visited:
                continue

            # Only add to open set once (first-touch policy)
            if neighbour not in came_from:
                came_from[neighbour] = current
                counter += 1
                # Priority = Euclidean distance (pulls drone diagonally through middle)
                heapq.heappush(open_set,
                               (_greedy_heuristic(neighbour, goal), counter, neighbour))

    return None, visited


# ──────────────────────────────────────────────────────────────────
#  Internal helper – path reconstruction
# ──────────────────────────────────────────────────────────────────

def _reconstruct_path(came_from: dict, start: tuple, goal: tuple):
    """
    Walk back through the came_from map to build the path list.

    Returns
    -------
    list[(row, col)] from start (inclusive) to goal (inclusive)
    """
    path    = []
    current = goal
    while current in came_from:
        path.append(current)
        current = came_from[current]
    path.append(start)
    path.reverse()
    return path
