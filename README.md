# 🚁 Autonomous UAV Path Planning & Obstacle Avoidance Simulation

**MCA Major Project — Artificial Intelligence Search Algorithms**

A fully interactive 2D grid-based UAV simulator demonstrating three AI search algorithms side-by-side in real-time.

---

## 📌 Project Overview

This system simulates an autonomous drone navigating a 2D grid environment. The UAV travels from a start location to a destination while avoiding obstacles and selecting the safest, most optimised path. Three algorithms compete simultaneously so their performance can be visually compared.

| Feature | Details |
|---|---|
| Grid Size | 20 × 20 cells (configurable) |
| Algorithms | A\*, Dijkstra, Greedy Best-First Search |
| Obstacles | Static walls + random maze generator |
| Weather | Dynamic storm zones with cost penalties |
| Visualization | Pygame real-time animated simulator |
| Controls | Keyboard + mouse interactive |

---

## 🗂️ Project Structure

```
uav-path-planning/
│
├── main.py            ← Application entry point
├── environment.py     ← Grid creation, obstacles, weather zones, cost map
├── astar.py           ← Simple A* reference implementation (beginner-friendly)
├── pathfinders.py     ← All three optimised algorithms (A*, Dijkstra, Greedy BFS)
├── visualization.py   ← Pygame simulator UI, animations, control panel
├── requirements.txt   ← Python dependencies
└── README.md          ← This file
```

---

## 🧠 Algorithms Implemented

### 1. A\* Search — `f(n) = g(n) + h(n)`

The best general-purpose pathfinding algorithm.

| Component | Description |
|---|---|
| `g(n)` | Exact accumulated cost from start to node `n` |
| `h(n)` | Manhattan distance heuristic to goal |
| `f(n)` | Total estimated path cost |

- Uses a **min-heap priority queue** ordered by `f(n)`
- Heuristic is **admissible** → never over-estimates → guarantees optimal path
- Fewest nodes explored among the three algorithms
- Avoids storm zones intelligently

### 2. Dijkstra's Algorithm — `f(n) = g(n)`

Uniform-cost search — blind to the goal direction.

- Explores in concentric cost-shells from the start
- **Guaranteed optimal** path cost
- Explores many more nodes than A\* (no heuristic guidance)
- Slower in directed environments

### 3. Greedy Best-First Search — `f(n) = h(n)`

The fastest but least reliable algorithm.

- Only uses heuristic — completely ignores accumulated cost
- **Not guaranteed optimal** — may pass through storm zones
- Best node count in open terrain
- Fastest execution time

---

## 📊 Performance Comparison

| Metric | A\* | Dijkstra | Greedy BFS |
|---|---|---|---|
| Optimal Path? | ✅ Yes | ✅ Yes | ❌ Not always |
| Nodes Explored | 🥇 Fewest | 🥉 Most | 🥈 Moderate |
| Execution Time | 🥇 Fast | 🥉 Slowest | 🥈 Fastest |
| Storm Avoidance | ✅ Yes | ✅ Yes | ❌ May ignore |

**Conclusion:** A\* is the best algorithm because it uses both real cost and goal direction to minimise wasted exploration while guaranteeing an optimal path.

---

## 🗺️ Grid Cell Types

| Cell Value | Meaning | Display | Cost |
|---|---|---|---|
| `0` | Free space | Dark cell | 1.0 |
| `1` | Obstacle | Grey block | Blocked |
| Storm zone | Weather danger area | Animated spiral | 5.0 |

---

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.9 or later
- pip

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run the Simulator

```bash
python main.py
```

---

## 🎮 Controls

### Keyboard

| Key | Action |
|---|---|
| `SPACE` | Restart drone animation from start |
| `W` | Toggle weather/storm zones on/off |
| `R` | Recalculate all paths |
| `ESC` | Exit simulator |

### Mouse / Buttons

| Button / Mode | Action |
|---|---|
| **SET GOAL** | Click any free grid cell to move the goal |
| **SET START** | Click any free grid cell to move the start |
| **OBSTACLES** | Click & drag to draw or erase obstacle walls |
| **CLEAR MAP** | Remove all obstacles from the grid |
| **GEN MAZE** | Generate a random 25% density obstacle field |
| **STORMS: ON/OFF** | Toggle weather cost zones |

---

## 🔬 Visual Legend

| Colour | Meaning |
|---|---|
| 🟢 Green circle | Start position (pulsing beacon) |
| 🟡 Gold circle | Goal position (pulsing beacon) |
| 🔵 Cyan drone + path | A\* Search |
| 🟣 Purple drone + path | Dijkstra's Algorithm |
| 🔴 Red drone + path | Greedy Best-First Search |
| Small cyan dot (•) | Cell explored by A\* |
| Small purple dot (•) | Cell explored by Dijkstra |
| Small red dot (•) | Cell explored by Greedy BFS |
| Orange spiral zone | Storm Alpha (cost ×5) |
| Violet spiral zone | Storm Beta (cost ×5) |
| Grey block | Obstacle (impassable) |

---

## 🔮 Future Enhancement Scope

This codebase is designed to be extended:

| Enhancement | Description |
|---|---|
| 3D Navigation | Extend grid to 3D voxel space for altitude-aware routing |
| Moving Obstacles | Dynamic obstacles that shift position over time |
| Multiple Drones | Swarm coordination with collision avoidance |
| Real UAV Integration | Replace simulation with MAVLink / ROS interface |
| Reinforcement Learning | Train a DQN agent to learn optimal policies |
| Genetic Algorithms | Evolutionary path optimisation |
| Bi-directional A\* | Meet-in-the-middle search for large grids |

---

## 📚 Algorithm Complexity

| Algorithm | Time Complexity | Space Complexity |
|---|---|---|
| A\* Search | O(E log V) | O(V) |
| Dijkstra | O(E log V) | O(V) |
| Greedy BFS | O(E log V) worst | O(V) |

Where V = number of free cells, E = edges (up to 4 per cell).

In practice A\* visits far fewer nodes than Dijkstra because the heuristic prunes the search space directionally.

---

## 👩‍💻 Developer Information

| Field | Details |
|---|---|
| Project Type | MCA Final Year Major Project |
| Domain | Artificial Intelligence / Autonomous Systems |
| Language | Python 3 |
| Libraries | NumPy, Pygame |
| Platform | Cross-platform (Windows / macOS / Linux) |

---

## 📖 References

1. Hart, P.E., Nilsson, N.J., Raphael, B. (1968). *A Formal Basis for the Heuristic Determination of Minimum Cost Paths.* IEEE Transactions on Systems Science and Cybernetics.
2. Dijkstra, E.W. (1959). *A note on two problems in connexion with graphs.* Numerische Mathematik.
3. Russell, S., Norvig, P. (2020). *Artificial Intelligence: A Modern Approach* (4th ed.). Pearson.
4. Pygame Documentation: https://www.pygame.org/docs/
5. NumPy Documentation: https://numpy.org/doc/
