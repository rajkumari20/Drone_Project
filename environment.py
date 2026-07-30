"""
============================================================
  environment.py  –  UAV Grid Environment Module
  Autonomous UAV Path Planning & Obstacle Avoidance Simulation
  MCA Major Project
============================================================

This module is responsible for:
  1. Creating and managing the 2D grid world.
  2. Placing static obstacles (walls/buildings).
  3. Generating random obstacle mazes.
  4. Defining storm/weather zones and their cost penalties.
  5. Producing a weighted cost map used by the path planners.

Grid cell values:
  0 = free space  (drone can traverse)
  1 = obstacle    (blocked – drone cannot enter)

Cost map values:
  1.0 = normal free cell
  5.0 = storm / high-wind zone (drone avoids when possible)
  0.0 = obstacle cell (never traversed)
"""

import numpy as np
import random
import math

# ──────────────────────────────────────────────────────────────────
#  Global constants
# ──────────────────────────────────────────────────────────────────
GRID_SIZE       = 20          # Default grid is 20 × 20 cells
NORMAL_COST     = 1.0         # Traversal cost for a clear cell
STORM_COST      = 5.0         # Traversal cost inside a storm zone
OBSTACLE_COST   = 0.0         # Placeholder – obstacles are blocked by grid flag


# ──────────────────────────────────────────────────────────────────
#  Default obstacle layout  (hand-crafted for visual variety)
# ──────────────────────────────────────────────────────────────────
DEFAULT_OBSTACLES = [
    # Vertical wall segment near top-left
    (3, 4), (4, 4), (5, 4), (6, 4),
    # Horizontal wall segment in the middle
    (7, 8), (7, 9), (7, 10), (7, 11),
    # L-shaped barrier bottom-left area
    (12, 3), (13, 3), (14, 3), (14, 4), (14, 5),
    # Wider cluster near top-right
    (2, 15), (3, 15), (3, 16), (4, 16), (5, 16),
    # Small block in centre-right
    (10, 13), (11, 13), (10, 14),
    # Additional centre obstacles
    (8, 7), (9, 7), (9, 8), (10, 8),
    # Scattered singles
    (16, 9), (16, 10), (17, 7),
    # Bottom wall section
    (18, 14), (18, 15), (18, 16), (17, 16),
    # Extra lower-left obstacles
    (15, 2), (16, 2), (17, 2),
    # Additional right-side blockers
    (12, 17), (13, 17), (14, 17),
]


# ──────────────────────────────────────────────────────────────────
#  Default storm zone definitions
# ──────────────────────────────────────────────────────────────────
DEFAULT_STORMS = [
    # Each storm: dict with centre (row, col), radius (cells), label
    {"center": (5.0,  13.0), "radius": 3.2,  "label": "Storm Alpha"},
    {"center": (13.5,  6.0), "radius": 3.0,  "label": "Storm Beta"},
]


# ──────────────────────────────────────────────────────────────────
#  Environment class
# ──────────────────────────────────────────────────────────────────
class UAVEnvironment:
    """
    Represents the 2D grid world in which the UAV operates.

    Attributes
    ----------
    rows, cols : int
        Dimensions of the grid.
    grid : np.ndarray  shape (rows, cols)
        Binary occupancy map: 0 = free, 1 = obstacle.
    weights : np.ndarray  shape (rows, cols)
        Cost map: each cell stores the traversal cost for pathfinders.
    storms : list[dict]
        Active storm zone definitions.
    weather_active : bool
        Whether storms currently influence the cost map.
    start : tuple(int, int)
        Default start position for the drone.
    goal : tuple(int, int)
        Default goal position for the drone.
    """

    def __init__(self, rows: int = GRID_SIZE, cols: int = GRID_SIZE):
        self.rows = rows
        self.cols = cols

        # Binary obstacle grid
        self.grid = np.zeros((rows, cols), dtype=np.int8)

        # Cost / weight map (computed fresh whenever weather changes)
        self.weights = np.ones((rows, cols), dtype=float)

        # Storm zone list (each element is a dict)
        self.storms: list = list(DEFAULT_STORMS)   # shallow copy – safe

        # Weather toggle flag
        self.weather_active: bool = True

        # Default start / goal positions (corners with safe margins)
        self.start = (0, 0)
        self.goal  = (rows - 2, cols - 2)

        # Place default obstacles and compute initial weights
        self._place_default_obstacles()
        self.compute_weights()

    # ── Obstacle management ──────────────────────────────────────

    def _place_default_obstacles(self):
        """Place the hand-crafted default obstacle set onto the grid."""
        for (r, c) in DEFAULT_OBSTACLES:
            if self._in_bounds(r, c) and (r, c) != self.start and (r, c) != self.goal:
                self.grid[r, c] = 1

    def add_obstacle(self, r: int, c: int):
        """Mark a single cell as an obstacle (if it is not start/goal)."""
        if self._in_bounds(r, c) and (r, c) != self.start and (r, c) != self.goal:
            self.grid[r, c] = 1

    def remove_obstacle(self, r: int, c: int):
        """Clear obstacle flag from a single cell."""
        if self._in_bounds(r, c):
            self.grid[r, c] = 0

    def clear_obstacles(self):
        """Remove all obstacles from the grid."""
        self.grid.fill(0)

    def generate_random_obstacles(self, density: float = 0.25):
        """
        Fill the grid with random obstacles at the given density ratio.
        Start and goal cells are always kept free.

        Parameters
        ----------
        density : float
            Fraction of cells to block (default 0.25 → 25 %).
        """
        self.grid.fill(0)
        for r in range(self.rows):
            for c in range(self.cols):
                if (r, c) == self.start or (r, c) == self.goal:
                    continue
                if random.random() < density:
                    self.grid[r, c] = 1

    # ── Weather / storm management ───────────────────────────────

    def toggle_weather(self):
        """Enable or disable storm-zone cost penalties."""
        self.weather_active = not self.weather_active
        self.compute_weights()

    def compute_weights(self):
        """
        Rebuild the traversal-cost map.

        Rules:
          • Obstacle cell      → cost 0  (will never be visited, but mark clearly)
          • Normal free cell   → cost 1.0
          • Storm-zone cell    → cost 5.0  (only when weather_active is True)

        Returns the weights array so callers can grab it directly.
        """
        w = np.ones((self.rows, self.cols), dtype=float)

        if self.weather_active:
            for r in range(self.rows):
                for c in range(self.cols):
                    for storm in self.storms:
                        sr, sc = storm["center"]
                        dist   = math.hypot(r - sr, c - sc)
                        if dist <= storm["radius"]:
                            w[r, c] = STORM_COST
                            break   # a cell belongs to at most one storm

        # Obstacle cells get 0 cost  (pathfinders skip them via grid check)
        w[self.grid == 1] = 0.0

        self.weights = w
        return self.weights

    # ── Utility helpers ──────────────────────────────────────────

    def _in_bounds(self, r: int, c: int) -> bool:
        """Return True if (r, c) is inside the grid."""
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_free(self, r: int, c: int) -> bool:
        """Return True if a cell is within bounds AND not blocked."""
        return self._in_bounds(r, c) and self.grid[r, c] == 0

    def cell_cost(self, r: int, c: int) -> float:
        """Return the traversal cost for a cell (from the weight map)."""
        return float(self.weights[r, c])

    def set_start(self, r: int, c: int):
        """Update the start position (must be a free cell)."""
        if self.is_free(r, c) and (r, c) != self.goal:
            self.start = (r, c)

    def set_goal(self, r: int, c: int):
        """Update the goal position (must be a free cell)."""
        if self.is_free(r, c) and (r, c) != self.start:
            self.goal = (r, c)

    def get_neighbours(self, r: int, c: int):
        """
        Return 4-connected neighbours of cell (r, c) that are free.

        Returns
        -------
        list of (row, col) tuples
        """
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        neighbours = []
        for dr, dc in directions:
            nr, nc = r + dr, c + dc
            if self.is_free(nr, nc):
                neighbours.append((nr, nc))
        return neighbours

    def summary(self) -> str:
        """Return a human-readable summary string of the environment."""
        total_cells  = self.rows * self.cols
        obstacle_cnt = int(np.sum(self.grid))
        storm_cnt    = len(self.storms)
        return (
            f"Grid: {self.rows}×{self.cols}  |  "
            f"Obstacles: {obstacle_cnt}/{total_cells}  |  "
            f"Storm zones: {storm_cnt}  |  "
            f"Weather: {'ON' if self.weather_active else 'OFF'}  |  "
            f"Start: {self.start}  Goal: {self.goal}"
        )


# ──────────────────────────────────────────────────────────────────
#  Convenience factory function  (keeps old API intact for main.py)
# ──────────────────────────────────────────────────────────────────
def create_environment(rows: int = GRID_SIZE, cols: int = GRID_SIZE) -> np.ndarray:
    """
    Quick factory – creates a UAVEnvironment and returns the raw grid array.
    Used by main.py for backward-compatibility.

    Returns
    -------
    np.ndarray  shape (rows, cols)  –  binary occupancy grid
    """
    env = UAVEnvironment(rows, cols)
    return env.grid
