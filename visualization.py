import pygame
import math
import sys
import time
from pathfinders import run_pathfinder


# ─────────────────────────────────────────────────────────────────
#  COLOUR PALETTE  (dark cyberpunk theme)
# ─────────────────────────────────────────────────────────────────
BG_COLOR          = (10, 10, 14)
GRID_LINE_COLOR   = (22, 22, 28)
OBSTACLE_COLOR    = (36, 38, 46)
OBSTACLE_BORDER   = (58, 60, 72)
START_COLOR       = (50, 235, 120)
GOAL_COLOR        = (255, 180, 0)
PANEL_BG          = (16, 16, 22)
PANEL_BORDER      = (34, 34, 48)
TEXT_COLOR        = (230, 230, 240)
TEXT_MUTED        = (110, 115, 130)

# Per-algorithm accent colours
ALGO_COLORS = {
    "A* Search":   (0,   220, 255),   # Neon Cyan  – best path
    "Dijkstra":    (180, 100, 255),   # Purple
    "Greedy BFS":  (255, 90,  90),    # Red
}

STORM_COLORS = [(230, 95, 45), (145, 75, 225)]


# ─────────────────────────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────────────────────────
def get_pixel_pos(row, col, cell_size):
    return col * cell_size + cell_size // 2, row * cell_size + cell_size // 2


def draw_drone(screen, x, y, color, propeller_angle, size=14):
    """Draw a small quadcopter centred at (x, y) in the given accent color."""
    arm_dirs = [(-1, -1), (1, -1), (-1, 1), (1, 1)]
    for dx, dy in arm_dirs:
        ax = x + dx * size
        ay = y + dy * size
        pygame.draw.line(screen, (140, 140, 150), (x, y), (ax, ay), 3)
        pygame.draw.circle(screen, (60, 62, 72), (int(ax), int(ay)), 3)
        r = size // 2
        bx1 = ax + math.cos(propeller_angle) * r
        by1 = ay + math.sin(propeller_angle) * r
        bx2 = ax - math.cos(propeller_angle) * r
        by2 = ay - math.sin(propeller_angle) * r
        pygame.draw.circle(screen, color, (int(ax), int(ay)), r, 1)
        pygame.draw.line(screen, (220, 220, 230), (bx1, by1), (bx2, by2), 2)
    pygame.draw.circle(screen, (30, 32, 42), (int(x), int(y)), size // 2 + 2)
    pygame.draw.circle(screen, color, (int(x), int(y)), size // 2)
    pygame.draw.circle(screen, (10, 10, 16), (int(x), int(y)), size // 4)


def draw_path_line(screen, pixel_path, color, idx):
    """Draw remaining path from drone's current progress index."""
    if len(pixel_path) >= 2 and idx < len(pixel_path):
        pts = pixel_path[idx:]
        if len(pts) >= 2:
            pygame.draw.lines(screen, color, False, pts, 2)
        for pt in pts[:-1]:
            pygame.draw.circle(screen, color, (int(pt[0]), int(pt[1])), 2)


# ─────────────────────────────────────────────────────────────────
#  MAIN VISUALISE FUNCTION
# ─────────────────────────────────────────────────────────────────
def visualize(initial_grid, _ignored_path, start, goal):
    """
    Show all three pathfinding algorithms simultaneously:
      • Each gets its own animated drone.
      • Bottom panel compares metrics and explains why A* wins.
    """
    import numpy as np
    pygame.init()
    pygame.display.set_caption("UAV Path Planning – Multi-Algorithm Comparison")

    ROWS, COLS = initial_grid.shape
    CELL_SIZE  = 34
    GRID_W     = COLS * CELL_SIZE
    GRID_H     = ROWS * CELL_SIZE
    PANEL_H    = 230          # bottom comparison panel
    WIN_W      = GRID_W
    WIN_H      = GRID_H + PANEL_H

    screen = pygame.display.set_mode((WIN_W, WIN_H))
    clock  = pygame.time.Clock()

    # ── Fonts ────────────────────────────────────────────────────
    try:
        fL  = pygame.font.SysFont("Arial", 18, bold=True)
        fM  = pygame.font.SysFont("Arial", 13, bold=True)
        fS  = pygame.font.SysFont("Arial", 11)
        fXS = pygame.font.SysFont("Arial", 10)
        fMono = pygame.font.SysFont("Courier New", 11, bold=True)
    except Exception:
        fL  = pygame.font.Font(None, 22)
        fM  = pygame.font.Font(None, 16)
        fS  = pygame.font.Font(None, 14)
        fXS = pygame.font.Font(None, 12)
        fMono = pygame.font.Font(None, 14)

    grid = initial_grid.copy()

    # ── Storm / weight config ────────────────────────────────────
    storms_config = [
        {"center": (5.0, 13.0), "radius": 3.2, "color": STORM_COLORS[0]},
        {"center": (13.5, 6.0), "radius": 3.0, "color": STORM_COLORS[1]},
    ]

    def calculate_weights(weather_on):
        w = np.ones((ROWS, COLS), dtype=float)
        if weather_on:
            for r in range(ROWS):
                for c in range(COLS):
                    for storm in storms_config:
                        sr, sc = storm["center"]
                        if math.hypot(r - sr, c - sc) <= storm["radius"]:
                            w[r, c] = 5.0
                            break
        return w

    weather_active = True
    cell_weights   = calculate_weights(weather_active)

    ALGO_NAMES = ["A* Search", "Dijkstra", "Greedy BFS"]
    DRONE_SPEED = 2.5   # pixels per frame

    # ── Run all three algorithms ─────────────────────────────────
    def run_all():
        results = {}
        for name in ALGO_NAMES:
            res = run_pathfinder(name, grid, cell_weights, start, goal)
            pix = []
            if res["path"]:
                pix = [get_pixel_pos(r, c, CELL_SIZE) for r, c in res["path"]]
            results[name] = {**res, "pixel_path": pix}
        return results

    metrics = run_all()

    # ── Drone state per algorithm ────────────────────────────────
    def make_drones():
        sp = get_pixel_pos(start[0], start[1], CELL_SIZE)
        drones = {}
        for name in ALGO_NAMES:
            drones[name] = {
                "x": float(sp[0]), "y": float(sp[1]),
                "idx": 1,
                "state": "FLYING" if metrics[name]["pixel_path"] else "NO_PATH",
                "prop_angle": 0.0,
                "prop_speed": 0.38 + ALGO_NAMES.index(name) * 0.07,
            }
        return drones

    drones = make_drones()

    # ── Micro-animation timers ───────────────────────────────────
    storm_angle = 0.0
    pulse_timer = 0.0
    start_pixel = get_pixel_pos(start[0], start[1], CELL_SIZE)
    goal_pixel  = get_pixel_pos(goal[0],  goal[1],  CELL_SIZE)

    # ── Build the static "Why A* is Best" text ──────────────────
    WHY_LINES = [
        ("WHY A* IS THE BEST PATH  ──────────────────────────────────────────", (0, 220, 255)),
        ("", None),
        ("A* combines two costs:  f(n) = g(n) + h(n)", TEXT_COLOR),
        ("  g(n) = exact cost from start to current node  (like Dijkstra)", TEXT_MUTED),
        ("  h(n) = heuristic estimate to goal             (like Greedy BFS)", TEXT_MUTED),
        ("", None),
        ("Dijkstra  – explores every direction equally. Finds optimal cost but wastes time", (180, 100, 255)),
        ("            searching nodes far from the goal → HIGH node count.", (180, 100, 255)),
        ("Greedy BFS– only looks at h(n), races toward goal but ignores real costs →", (255, 90, 90)),
        ("            can find a LONGER / more expensive path through storms.", (255, 90, 90)),
        ("A* Search – uses both g + h: fewest nodes explored AND optimal cost path.", (0, 220, 255)),
        ("            It is provably optimal when h(n) never over-estimates (admissible).", (0, 220, 255)),
    ]

    running = True
    while running:
        # ── Events ───────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    drones = make_drones()
                elif event.key == pygame.K_w:
                    weather_active = not weather_active
                    cell_weights   = calculate_weights(weather_active)
                    metrics        = run_all()
                    drones         = make_drones()
                elif event.key == pygame.K_r:
                    metrics = run_all()
                    drones  = make_drones()

        # ── Update micro-anims ───────────────────────────────────
        storm_angle += 0.04
        pulse_timer += 0.07

        # ── Update each drone ────────────────────────────────────
        for name, d in drones.items():
            d["prop_angle"] += d["prop_speed"]
            pix = metrics[name]["pixel_path"]
            if d["state"] == "FLYING" and pix and d["idx"] < len(pix):
                tx, ty = pix[d["idx"]]
                dx = tx - d["x"]; dy = ty - d["y"]
                dist = math.hypot(dx, dy)
                if dist <= DRONE_SPEED:
                    d["x"], d["y"] = tx, ty
                    d["idx"] += 1
                    if d["idx"] >= len(pix):
                        d["state"] = "ARRIVED"
                else:
                    ang = math.atan2(dy, dx)
                    d["x"] += DRONE_SPEED * math.cos(ang)
                    d["y"] += DRONE_SPEED * math.sin(ang)

        # ── RENDER ───────────────────────────────────────────────
        screen.fill(BG_COLOR)

        # A. Grid & Obstacles
        for r in range(ROWS):
            for c in range(COLS):
                rect = pygame.Rect(c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(screen, GRID_LINE_COLOR, rect, 1)
                if grid[r, c] == 1:
                    inner = rect.inflate(-4, -4)
                    pygame.draw.rect(screen, OBSTACLE_COLOR, inner)
                    pygame.draw.rect(screen, OBSTACLE_BORDER, inner, 1)

        # B. Storm zones
        if weather_active:
            for storm in storms_config:
                sr, sc = storm["center"]
                color  = storm["color"]
                cx, cy = get_pixel_pos(sr, sc, CELL_SIZE)
                pr     = int(storm["radius"] * CELL_SIZE)
                for arm in range(3):
                    pts = []
                    for rad in range(8, pr, 4):
                        theta = storm_angle + arm * (2 * math.pi / 3) + rad * 0.04
                        pts.append((cx + rad * math.cos(theta), cy + rad * math.sin(theta)))
                    if len(pts) > 1:
                        pygame.draw.lines(screen, color, False, pts, 2)
                pygame.draw.circle(screen, color, (int(cx), int(cy)), pr, 1)
                pulse_r = pr + math.sin(pulse_timer * 1.5) * 3
                pygame.draw.circle(screen, tuple(v // 3 for v in color), (int(cx), int(cy)), int(pulse_r), 1)

        # C. All three paths (drawn BEFORE drones so drones appear on top)
        for name in ALGO_NAMES:
            d   = drones[name]
            col = ALGO_COLORS[name]
            pix = metrics[name]["pixel_path"]
            if pix and d["idx"] < len(pix):
                remaining = [(d["x"], d["y"])] + list(pix[d["idx"]:])
                if len(remaining) >= 2:
                    pygame.draw.lines(screen, col, False, remaining, 2)
                for pt in remaining[1:-1]:
                    pygame.draw.circle(screen, col, (int(pt[0]), int(pt[1])), 2)
            # Draw full ghost path (dimmed) so user can see the whole route
            if pix and len(pix) >= 2:
                ghost_col = tuple(max(0, v - 150) for v in col)
                pygame.draw.lines(screen, ghost_col, False, pix, 1)

        # D. Start & Goal beacons
        sp_pulse = 8 + (math.sin(pulse_timer) + 1) * 6
        gp_pulse = 10 + (math.cos(pulse_timer) + 1) * 8
        pygame.draw.circle(screen, START_COLOR, start_pixel, int(sp_pulse), 1)
        pygame.draw.circle(screen, START_COLOR, start_pixel, 8)
        pygame.draw.circle(screen, GOAL_COLOR, goal_pixel, int(gp_pulse), 1)
        pygame.draw.circle(screen, GOAL_COLOR, goal_pixel, 11, 2)
        pygame.draw.circle(screen, GOAL_COLOR, goal_pixel, 5)

        # E. Draw labels near start/goal
        s_lbl = fXS.render("START", True, START_COLOR)
        g_lbl = fXS.render("GOAL",  True, GOAL_COLOR)
        screen.blit(s_lbl, (start_pixel[0] - s_lbl.get_width()//2, start_pixel[1] - 20))
        screen.blit(g_lbl, (goal_pixel[0]  - g_lbl.get_width()//2,  goal_pixel[1]  - 22))

        # F. Drones (draw in reverse priority so A* is on top)
        for name in reversed(ALGO_NAMES):
            d   = drones[name]
            col = ALGO_COLORS[name]
            draw_drone(screen, d["x"], d["y"], col, d["prop_angle"])
            # Tiny label above each drone
            lbl = fXS.render(name, True, col)
            screen.blit(lbl, (int(d["x"]) - lbl.get_width()//2, int(d["y"]) - 26))

        # G. ARRIVED overlays per algo
        arr_x = 10
        for name in ALGO_NAMES:
            if drones[name]["state"] == "ARRIVED":
                col  = ALGO_COLORS[name]
                card = fS.render(f"✔ {name} ARRIVED", True, col)
                screen.blit(card, (arr_x, GRID_H - 22))
                arr_x += card.get_width() + 20

        # ── BOTTOM PANEL ─────────────────────────────────────────
        pygame.draw.rect(screen, PANEL_BG, (0, GRID_H, WIN_W, PANEL_H))
        pygame.draw.line(screen, PANEL_BORDER, (0, GRID_H), (WIN_W, GRID_H), 2)

        # ── Metrics comparison table (top part of panel) ─────────
        col_names  = ["METRIC", "A* Search", "Dijkstra", "Greedy BFS"]
        col_colors = [TEXT_MUTED, ALGO_COLORS["A* Search"], ALGO_COLORS["Dijkstra"], ALGO_COLORS["Greedy BFS"]]
        col_xs     = [10, 160, 310, 460]
        row_y      = GRID_H + 10
        row_h      = 17

        # Header row
        for i, (cname, ccol) in enumerate(zip(col_names, col_colors)):
            hdr = fM.render(cname, True, ccol)
            screen.blit(hdr, (col_xs[i], row_y))
        row_y += row_h + 2
        pygame.draw.line(screen, PANEL_BORDER, (0, row_y), (WIN_W, row_y), 1)
        row_y += 4

        # Row builder
        def table_row(label, fn):
            vals = [fn(metrics[n]) for n in ALGO_NAMES]
            # Highlight best (min) value
            try:
                best_idx = vals.index(min(vals))
            except Exception:
                best_idx = -1
            lbl = fS.render(label, True, TEXT_MUTED)
            screen.blit(lbl, (col_xs[0], row_y))
            for i, (v, name) in enumerate(zip(vals, ALGO_NAMES)):
                col = ALGO_COLORS[name]
                if i == best_idx:
                    # Gold highlight for best value
                    badge = fMono.render(str(v) + " ✦", True, (255, 215, 0))
                else:
                    badge = fMono.render(str(v), True, col)
                screen.blit(badge, (col_xs[i + 1], row_y))

        def fmt_time(m):
            t = m["time_us"]
            return f"{t/1000:.2f}ms" if t >= 1000 else f"{t:.0f}µs"

        def fmt_cost(m):
            return f"{m['cost']:.1f}"

        def fmt_nodes(m):
            return str(m["explored"])

        def fmt_len(m):
            return str(len(m["path"])) if m["path"] else "N/A"

        for label, fn in [
            ("Path length (steps)", fmt_len),
            ("Total cost",          fmt_cost),
            ("Nodes explored",      fmt_nodes),
            ("Compute time",        fmt_time),
        ]:
            table_row(label, fn)
            row_y += row_h

        # Divider
        row_y += 4
        pygame.draw.line(screen, PANEL_BORDER, (0, row_y), (WIN_W, row_y), 1)
        row_y += 6

        # ── "Why A*" explanation text ─────────────────────────────
        for text, col in WHY_LINES:
            if text == "":
                row_y += 5
                continue
            surf = fXS.render(text, True, col if col else TEXT_COLOR)
            screen.blit(surf, (10, row_y))
            row_y += 13

        # ── Key legend (bottom-right) ─────────────────────────────
        keys = [
            "SPACE = restart drones",
            "W = toggle storms",
            "R = replan all",
            "ESC = quit",
        ]
        kx = WIN_W - 200
        ky = GRID_H + 12
        for k in keys:
            ks = fXS.render(k, True, TEXT_MUTED)
            screen.blit(ks, (kx, ky))
            ky += 14

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
