"""
============================================================
  visualization.py  –  Pygame Visualization & UI Module
  Autonomous UAV Path Planning & Obstacle Avoidance Simulation
  MCA Major Project
============================================================

This module handles ALL visual output using Pygame:

  • Professional dark-cyberpunk themed simulator window
  • 2D grid with obstacle, storm, and free-cell rendering
  • Three animated drones (one per algorithm) flying in real-time
  • Explored-node footprints colour-coded per algorithm
  • Pulsing start/goal beacons
  • Interactive bottom panel:
      – Real-time metrics comparison table
      – Highlight of best-performing algorithm (gold star ✦)
      – "Why A* is Best" explanation text
      – Click-to-place: Goal, Start, Obstacles
      – Buttons: CLEAR MAP, GEN MAZE, STORMS ON/OFF
  • Keyboard controls:
      SPACE  = restart drones
      W      = toggle weather/storms
      R      = recalculate all paths
      ESC    = exit simulator
"""

import pygame
import math
import sys
import random
from pathfinders import run_pathfinder
from environment  import UAVEnvironment


# ══════════════════════════════════════════════════════════════════
#  COLOUR PALETTE  –  Dark Cyberpunk / Neon theme
# ══════════════════════════════════════════════════════════════════

BG_COLOR         = (5,  5,   12)       # Deep space
GRID_LINE_COLOR  = (25, 25,  40)       # Faint grid
FREE_CELL_DARK   = (10, 10,  20)       # Space variation
OBSTACLE_COLOR   = (70, 65,  60)       # Asteroid rock
OBSTACLE_BORDER  = (100, 95, 90)       # Asteroid edge
START_COLOR      = (50, 150, 255)      # Earth / Launch pad
GOAL_COLOR       = (255, 220, 100)     # Destination station
PANEL_BG         = (20, 25,  30)       # Spaceship console
PANEL_BORDER     = (50, 60,  75)       # Console divider
TEXT_COLOR       = (200, 230, 255)     # Holographic UI text
TEXT_MUTED       = (100, 130, 160)     # Dim UI text
HIGHLIGHT_GOLD   = (255, 215,  0)      # Best-value highlight colour
STORM_A_COLOR    = (200, 50, 150)      # Plasma Nebula (Pink)
STORM_B_COLOR    = (50, 200, 200)      # Ion Storm (Teal)

# Algorithm accent colours (Laser trails)
ALGO_COLORS = {
    "A* Search":  (0,   255, 255),     # Cyan laser
    "Dijkstra":   (180, 50,  255),     # Violet laser
    "Greedy BFS": (255, 50,  50),      # Red laser
}
STORM_COLORS = [STORM_A_COLOR, STORM_B_COLOR]

# Layout constants
CELL_SIZE  = 34          # Pixels per grid cell
PANEL_H    = 350         # Height of bottom info/control panel
DRONE_SPEED = 2.8        # Pixels moved per frame


# ══════════════════════════════════════════════════════════════════
#  DRAWING HELPERS
# ══════════════════════════════════════════════════════════════════

def grid_to_pixel(row: int, col: int) -> tuple:
    """Convert grid cell (row, col) to pixel centre coordinates."""
    return (col * CELL_SIZE + CELL_SIZE // 2,
            row * CELL_SIZE + CELL_SIZE // 2)


def draw_rounded_rect(surface, color, rect, radius=6, border=0, border_color=None):
    """Draw a rectangle with rounded corners."""
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border and border_color:
        pygame.draw.rect(surface, border_color, rect, border, border_radius=radius)


def draw_drone(surface, x: float, y: float, color: tuple,
               prop_angle: float, size: int = 13):
    """
    Draw a highly detailed 3-D isometric quadcopter drone centred at (x, y).

    Features:
      • Isometric arms with thick 3-D box cross-section (top + side faces)
      • Landing skid legs under each motor hub
      • Multi-layered body: lower plate → upper dome with rim band
      • Large 3-D cylindrical motor housings with detailed top caps
      • 4-blade propellers with motion-blur streaks
      • Radial engine glow + soft drop-shadow
      • Specular highlight & coloured navigation LEDs
    """
    xi, yi = int(x), int(y)

    # ── Palette derived from the drone's accent colour ────────────
    r, g, b       = color
    dark          = (max(0, r-90),  max(0, g-90),  max(0, b-90))
    mid           = (max(0, r-40),  max(0, g-40),  max(0, b-40))
    bright        = (min(255,r+60), min(255,g+60), min(255,b+60))
    body_base     = (28, 32, 48)        # dark fuselage grey
    body_top_col  = (52, 58, 80)        # lighter top face
    rim_col       = (70, 78, 105)       # rim / edge highlight
    arm_top_col   = (90, 95, 120)       # arm top face
    arm_side_col  = (42, 45, 62)        # arm underside
    motor_side    = (30, 33, 50)        # motor cylinder side
    motor_top     = (55, 60, 85)        # motor top cap
    skid_col      = (38, 42, 58)        # landing skid

    # ── Isometric projection parameters ──────────────────────────
    ISO_X = 0.72   # horiz squish
    ISO_Y = 0.36   # vert  squish
    ARM   = size + 7          # arm reach
    ARM_W = 4                 # arm half-width for box cross-section

    # Four arm-tip positions (isometrically projected)
    arm_dirs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    arm_pts = [
        (xi + int(dx * ARM * ISO_X), yi + int(dy * ARM * ISO_Y))
        for dx, dy in arm_dirs
    ]

    # ── 1. Soft drop-shadow ellipse ───────────────────────────────
    sh_w, sh_h = ARM * 5, ARM * 2 + 4
    shadow_surf = pygame.Surface((sh_w, sh_h), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow_surf, (0, 0, 0, 55),
                        (6, 4, sh_w - 12, sh_h - 8))
    surface.blit(shadow_surf, (xi - sh_w // 2, yi + size - sh_h // 2))

    # ── 2. Outer engine-glow halo ─────────────────────────────────
    for radius, alpha in ((ARM + 10, 18), (ARM + 5, 35)):
        halo = pygame.Surface((radius * 2, radius), pygame.SRCALPHA)
        pygame.draw.ellipse(halo, (*color, alpha), halo.get_rect())
        surface.blit(halo, (xi - radius, yi - radius // 2))

    # ── 3. Box-section arms (bottom face then top face) ───────────
    for apt in arm_pts:
        ax, ay = apt
        # Bottom underside edge (2-px offset downward = thickness illusion)
        pts_side = [
            (xi,      yi + ARM_W),
            (xi,      yi + ARM_W + 2),
            (ax,      ay + ARM_W + 2),
            (ax,      ay + ARM_W),
        ]
        pygame.draw.polygon(surface, arm_side_col, pts_side)
        # Top face of arm
        pts_top = [
            (xi - ARM_W, yi),
            (xi + ARM_W, yi),
            (ax + ARM_W, ay),
            (ax - ARM_W, ay),
        ]
        pygame.draw.polygon(surface, arm_top_col, pts_top)
        # Top arm edge line (brightest)
        pygame.draw.line(surface, rim_col,
                         (xi, yi), (ax, ay), 2)

    # ── 4. Landing skids (thin legs under each motor) ─────────────
    for apt in arm_pts:
        ax, ay = apt
        leg_bot = ay + size // 2 + 5
        # Vertical strut
        pygame.draw.line(surface, skid_col,
                         (ax, ay + 3), (ax, leg_bot), 2)
        # Horizontal skid bar
        pygame.draw.line(surface, skid_col,
                         (ax - 5, leg_bot), (ax + 5, leg_bot), 2)

    # ── 5. Motor cylinders (detailed 3-D cans) ────────────────────
    motor_r = max(5, size // 3 + 1)
    motor_h = max(4, size // 4)
    for i, apt in enumerate(arm_pts):
        ax, ay = apt
        # Cylinder body (side face as filled rect for isometric look)
        side_rect = (ax - motor_r, ay, motor_r * 2, motor_h)
        pygame.draw.rect(surface, motor_side, side_rect, border_radius=2)
        # Bottom rim of cylinder
        pygame.draw.ellipse(surface, (22, 24, 36),
                            (ax - motor_r, ay + motor_h - 3,
                             motor_r * 2, motor_h // 2 + 2))
        # Top cap ellipse (lit)
        cap_col = tuple(max(0, v - 30) for v in color)
        pygame.draw.ellipse(surface, motor_top,
                            (ax - motor_r, ay - motor_h // 2,
                             motor_r * 2, motor_h))
        # Top cap accent ring (drone colour)
        pygame.draw.ellipse(surface, cap_col,
                            (ax - motor_r + 2, ay - motor_h // 2 + 1,
                             motor_r * 2 - 4, motor_h - 2))
        # Specular line on top cap
        pygame.draw.ellipse(surface, rim_col,
                            (ax - motor_r, ay - motor_h // 2,
                             motor_r * 2, motor_h), 1)

    # ── 6. Propellers: 4-blade with motion-blur ───────────────────
    prop_rx = size + 2            # horizontal disc radius
    prop_ry = max(3, size // 3)   # vertical (perspective foreshortening)
    n_blur  = 4                   # blur ghost frames

    for i, apt in enumerate(arm_pts):
        ax, ay = apt
        spin = prop_angle if i % 2 == 0 else -prop_angle

        # Semi-transparent disc (rotor wash)
        disc_surf = pygame.Surface((prop_rx * 2 + 4, prop_ry * 2 + 4),
                                   pygame.SRCALPHA)
        pygame.draw.ellipse(disc_surf, (*color, 40), disc_surf.get_rect())
        # Inner bright ring
        pygame.draw.ellipse(disc_surf, (*bright, 25),
                            disc_surf.get_rect().inflate(-prop_rx // 2, -prop_ry // 2))
        surface.blit(disc_surf, (ax - prop_rx - 2, ay - prop_ry - 2))

        # Motion-blur ghost blades (fading copies)
        for b in range(n_blur):
            blur_ang = spin - b * (math.pi / (n_blur * 2))
            blur_alpha = max(20, 90 - b * 20)
            blade_surf = pygame.Surface((prop_rx * 2 + 4, prop_ry * 2 + 4),
                                        pygame.SRCALPHA)
            for blade_off in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
                ang = blur_ang + blade_off
                bx1 = (prop_rx + 2) + math.cos(ang) * prop_rx
                by1 = (prop_ry + 2) + math.sin(ang) * prop_ry
                bx2 = (prop_rx + 2) - math.cos(ang) * prop_rx * 0.15
                by2 = (prop_ry + 2) - math.sin(ang) * prop_ry * 0.15
                pygame.draw.line(blade_surf,
                                 (*bright, blur_alpha),
                                 (int(bx1), int(by1)),
                                 (int(bx2), int(by2)), 2)
            surface.blit(blade_surf, (ax - prop_rx - 2, ay - prop_ry - 2))

        # Sharp foreground blades
        for blade_off in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
            ang = spin + blade_off
            bx1 = ax + math.cos(ang) * prop_rx
            by1 = ay + math.sin(ang) * prop_ry
            bx2 = ax - math.cos(ang) * prop_rx * 0.1
            by2 = ay - math.sin(ang) * prop_ry * 0.1
            pygame.draw.line(surface, (230, 235, 255),
                             (int(bx1), int(by1)), (int(bx2), int(by2)), 2)
        # Hub cap dot
        pygame.draw.circle(surface, rim_col, (ax, ay), 3)
        pygame.draw.circle(surface, (200, 205, 225), (ax, ay), 2)

    # ── 7. Central body – lower plate ─────────────────────────────
    plate_w = size - 2
    plate_h = max(3, size // 4)
    # Bottom plate (isometric box)
    plate_pts = [
        (xi - plate_w, yi + 2),
        (xi + plate_w, yi + 2),
        (xi + plate_w, yi + 2 + plate_h),
        (xi - plate_w, yi + 2 + plate_h),
    ]
    pygame.draw.polygon(surface, body_base, plate_pts)
    pygame.draw.polygon(surface, skid_col, plate_pts, 1)

    # ── 8. Upper body dome ────────────────────────────────────────
    body_r = size // 2 + 4

    # Outer glow ring
    glow_surf = pygame.Surface((body_r * 4, body_r * 4), pygame.SRCALPHA)
    pygame.draw.circle(glow_surf, (*color, 30),
                       (body_r * 2, body_r * 2), body_r + 6)
    pygame.draw.circle(glow_surf, (*color, 15),
                       (body_r * 2, body_r * 2), body_r + 10)
    surface.blit(glow_surf, (xi - body_r * 2, yi - body_r * 2))

    # Body shadow base (dark underside depth)
    pygame.draw.circle(surface, (12, 14, 22), (xi, yi + 2), body_r + 2)

    # Rim / band around equator
    pygame.draw.circle(surface, rim_col, (xi, yi), body_r + 1, 2)

    # Main dome (two-tone: bottom half body_base, top half body_top_col)
    pygame.draw.circle(surface, body_base, (xi, yi), body_r)
    # Upper hemisphere overlay
    dome_surf = pygame.Surface((body_r * 2 + 2, body_r + 2), pygame.SRCALPHA)
    pygame.draw.ellipse(dome_surf, (*body_top_col, 255),
                        (0, 0, body_r * 2 + 2, body_r + 2))
    surface.blit(dome_surf, (xi - body_r - 1, yi - body_r))

    # Colour accent band (drone neon stripe around middle)
    stripe_surf = pygame.Surface((body_r * 2 + 4, 5), pygame.SRCALPHA)
    pygame.draw.ellipse(stripe_surf, (*color, 180), stripe_surf.get_rect())
    surface.blit(stripe_surf, (xi - body_r - 2, yi - 2))

    # Inner ambient occlusion shadow
    ao_surf = pygame.Surface((body_r * 2, body_r * 2), pygame.SRCALPHA)
    pygame.draw.circle(ao_surf, (0, 0, 0, 80),
                       (body_r + 4, body_r + 5), body_r - 1)
    surface.blit(ao_surf, (xi - body_r, yi - body_r + 2))

    # Specular highlight (top-left glint)
    spec_r = max(3, body_r // 3)
    spec_x = xi - body_r // 3
    spec_y = yi - body_r // 2
    # Primary glint
    pygame.draw.circle(surface, (255, 255, 255), (spec_x, spec_y), spec_r)
    # Soft halo around glint
    spec_soft = pygame.Surface((spec_r * 4, spec_r * 4), pygame.SRCALPHA)
    pygame.draw.circle(spec_soft, (255, 255, 255, 80),
                       (spec_r * 2, spec_r * 2), spec_r + 2)
    surface.blit(spec_soft, (spec_x - spec_r * 2, spec_y - spec_r * 2))

    # ── 9. Camera / sensor pod (bottom front) ────────────────────
    cam_x, cam_y = xi, yi + body_r - 1
    pygame.draw.circle(surface, (15, 17, 25), (cam_x, cam_y), 4)
    pygame.draw.circle(surface, (0, 180, 240), (cam_x, cam_y), 3)
    pygame.draw.circle(surface, (200, 240, 255), (cam_x - 1, cam_y - 1), 1)

    # ── 10. Navigation LEDs ───────────────────────────────────────
    tick = int(prop_angle * 3)
    # Front: green blink
    if tick % 8 < 4:
        pygame.draw.circle(surface, (0, 255, 100),
                           (xi, yi - body_r - 1), 2)
        gf = pygame.Surface((8, 8), pygame.SRCALPHA)
        pygame.draw.circle(gf, (0, 255, 100, 80), (4, 4), 4)
        surface.blit(gf, (xi - 4, yi - body_r - 5))
    # Rear: red blink (offset phase)
    if (tick + 4) % 8 < 4:
        pygame.draw.circle(surface, (255, 60, 60),
                           (xi, yi + body_r + 1), 2)
        gr = pygame.Surface((8, 8), pygame.SRCALPHA)
        pygame.draw.circle(gr, (255, 60, 60, 80), (4, 4), 4)
        surface.blit(gr, (xi - 4, yi + body_r - 3))


# Per-algorithm rendering config: (pixel_offset, line_width, style)
# style: "solid" | "dash" | "dot"
ALGO_PATH_STYLE = {
    "A* Search":  {"offset":  0, "width": 3, "style": "solid"},
    "Dijkstra":   {"offset": -4, "width": 2, "style": "dash"},
    "Greedy BFS": {"offset": +4, "width": 2, "style": "dot"},
}


def _draw_styled_line(surface, color, pts, width, style):
    """
    Draw a polyline in 'solid', 'dash', or 'dot' style.
    pts : list of (x, y) pixel tuples (already offset)
    """
    if len(pts) < 2:
        return
    if style == "solid":
        pygame.draw.lines(surface, color, False, pts, width)
        return
    # For dash / dot, iterate segment by segment
    seg_on  = 8 if style == "dash" else 3
    seg_off = 6 if style == "dash" else 5
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length == 0:
            continue
        ux, uy = dx / length, dy / length
        pos = 0.0
        drawing = True
        while pos < length:
            seg = seg_on if drawing else seg_off
            end = min(pos + seg, length)
            if drawing:
                sx = int(x1 + ux * pos)
                sy = int(y1 + uy * pos)
                ex = int(x1 + ux * end)
                ey = int(y1 + uy * end)
                pygame.draw.line(surface, color, (sx, sy), (ex, ey), width)
            pos = end
            drawing = not drawing


def draw_all_paths(surface, metrics: dict, drones: dict, algo_names: list):
    """
    Draw the COMPLETE planned path for every algorithm simultaneously.

    Each algorithm gets:
      • A unique pixel offset so overlapping paths are always visible
      • A distinct line style (solid / dashed / dotted)
      • Traversed segments dimmed to ~40 % brightness
      • Remaining segments at full brightness
      • Waypoint dots at every grid node
    """
    for name in algo_names:          # Greedy BFS → Dijkstra → A* (A* on top)
        pix  = metrics[name]["pixel_path"]
        if not pix:
            continue
        color  = ALGO_COLORS[name]
        cfg    = ALGO_PATH_STYLE[name]
        off    = cfg["offset"]
        width  = cfg["width"]
        style  = cfg["style"]

        drone  = drones[name]
        idx    = min(drone["idx"], len(pix) - 1)

        # Shift all points by the per-algo pixel offset (perpendicular = diagonal)
        shifted = [(px + off, py + off) for (px, py) in pix]

        # ── Traversed portion (behind drone) ──
        dim = tuple(max(0, v - 130) for v in color)
        if idx > 0:
            seg = shifted[:idx + 1]
            _draw_styled_line(surface, dim, seg, width, style)
            for pt in seg[1:-1]:
                pygame.draw.circle(surface, dim,
                                   (int(pt[0]), int(pt[1])), width)

        # ── Remaining portion (ahead of drone) ──
        drone_pt = (drone["x"] + off, drone["y"] + off)
        remaining = [drone_pt] + shifted[idx:]
        if len(remaining) >= 2:
            _draw_styled_line(surface, color, remaining, width, style)
        for pt in remaining[1:-1]:
            pygame.draw.circle(surface, color,
                               (int(pt[0]), int(pt[1])), width + 1)

        # ── Goal node highlight ──
        gx, gy = shifted[-1]
        pygame.draw.circle(surface, color, (int(gx), int(gy)), width + 2, 1)


def draw_path_legend(surface, algo_names: list, fonts: dict):
    """
    Draw a floating legend in the top-left of the grid showing
    each algorithm's colour, line style and path status.
    """
    pad   = 6
    lh    = 16
    lw    = 170
    lx, ly = 6, 6
    total_h = pad * 2 + lh * len(algo_names)

    # Background panel
    bg = pygame.Surface((lw, total_h), pygame.SRCALPHA)
    bg.fill((8, 10, 18, 180))
    surface.blit(bg, (lx, ly))
    pygame.draw.rect(surface, (40, 44, 64),
                     (lx, ly, lw, total_h), 1, border_radius=4)

    for i, name in enumerate(algo_names):
        color = ALGO_COLORS[name]
        cfg   = ALGO_PATH_STYLE[name]
        ey    = ly + pad + i * lh + lh // 2

        # Colour swatch line (styled)
        swatch_pts = [(lx + pad, ey), (lx + pad + 28, ey)]
        _draw_styled_line(surface, color, swatch_pts,
                          cfg["width"], cfg["style"])

        # Algorithm name
        lbl = fonts["small"].render(name, True, color)
        surface.blit(lbl, (lx + pad + 34, ey - lbl.get_height() // 2))


# ══════════════════════════════════════════════════════════════════
#  MAIN VISUALISE FUNCTION
# ══════════════════════════════════════════════════════════════════

def visualize(initial_grid, _ignored_path, start: tuple, goal: tuple,
              storms: list = None, weather_active: bool = True):
    """
    Launch the interactive UAV Path Planning Simulator.

    Displays three drones (one per algorithm) simultaneously,
    a real-time metrics comparison panel, interactive controls,
    and an educational explanation of why A* is optimal.

    Parameters
    ----------
    initial_grid : np.ndarray   Binary obstacle grid from environment.py
    _ignored_path : ignored     (legacy parameter – kept for compatibility)
    start : (row, col)          Starting cell
    goal  : (row, col)          Destination cell
    """
    import numpy as np

    # ── Pygame initialisation ─────────────────────────────────────
    pygame.init()
    pygame.display.set_caption(
        "🚁  Autonomous UAV Path Planning Simulator  –  MCA Major Project"
    )

    env = UAVEnvironment(initial_grid.shape[0], initial_grid.shape[1])
    env.grid    = initial_grid.copy()
    env.start   = start
    env.goal    = goal
    env.weather_active = weather_active

    # Apply storms from the web frontend if provided (e.g., from launch_pygame.py)
    if storms is not None:
        env.storms = storms

    env.compute_weights()

    ROWS, COLS = env.rows, env.cols
    GRID_W     = COLS * CELL_SIZE
    GRID_H     = ROWS * CELL_SIZE
    WIN_W      = GRID_W
    WIN_H      = GRID_H + PANEL_H

    screen = pygame.display.set_mode((WIN_W, WIN_H))
    clock  = pygame.time.Clock()

    # ── Font system ───────────────────────────────────────────────
    def load_fonts():
        try:
            return {
                "title":  pygame.font.SysFont("Arial", 20, bold=True),
                "head":   pygame.font.SysFont("Arial", 14, bold=True),
                "body":   pygame.font.SysFont("Arial", 12),
                "small":  pygame.font.SysFont("Arial", 10),
                "mono":   pygame.font.SysFont("Courier New", 11, bold=True),
                "badge":  pygame.font.SysFont("Arial", 11, bold=True),
            }
        except Exception:
            f = pygame.font.Font(None, 18)
            return {k: f for k in ("title", "head", "body", "small", "mono", "badge")}

    fonts = load_fonts()

    # ── Interaction state ─────────────────────────────────────────
    curr_start   = list(env.start)
    curr_goal    = list(env.goal)
    click_mode   = "GOAL"     # "GOAL" | "START" | "OBSTACLE"
    is_dragging  = False
    drag_value   = 1          # 1 = draw obstacle, 0 = erase

    ALGO_NAMES = ["A* Search", "Dijkstra", "Greedy BFS"]

    # ── Run all three algorithms ──────────────────────────────────
    def run_all() -> dict:
        results = {}
        grid_snap    = env.grid.copy()
        weight_snap  = env.weights.copy()
        s = tuple(curr_start)
        g = tuple(curr_goal)
        for name in ALGO_NAMES:
            res = run_pathfinder(name, grid_snap, weight_snap, s, g)
            pix = ([grid_to_pixel(r, c) for r, c in res["path"]]
                   if res["path"] else [])
            results[name] = {**res, "pixel_path": pix}
        return results

    metrics = run_all()

    # ── Drone state factories ─────────────────────────────────────
    # Per-algorithm animation speed (pixels per frame).
    # A* is the fastest: it reaches the goal first in the animation.
    # Dijkstra is the slowest: it wastes time exploring irrelevant nodes.
    DRONE_SPEEDS = {
        "A* Search":  5.0,   # fastest – arrives first  ✦
        "Greedy BFS": 2.8,   # medium – heads straight but suboptimal
        "Dijkstra":   1.5,   # slowest – radiates all directions
    }

    def make_drones() -> dict:
        sp = grid_to_pixel(curr_start[0], curr_start[1])
        drones = {}
        for i, name in enumerate(ALGO_NAMES):
            drones[name] = {
                "x":          float(sp[0]),
                "y":          float(sp[1]),
                "idx":        1,
                "state":      "FLYING" if metrics[name]["pixel_path"] else "NO_PATH",
                "prop_angle": 0.0,
                "prop_speed": 0.35 + i * 0.06,   # slightly different rotation speeds
                "speed":      DRONE_SPEEDS[name],  # individual flight speed
            }
        return drones

    drones = make_drones()

    # ── Animation state ───────────────────────────────────────────
    storm_angle = 0.0
    pulse_t     = 0.0

    # ── Static explanation text (Why A* is best) ─────────────────
    WHY_LINES = [
        ("WHY A* IS THE BEST ALGORITHM  ─────────────────────────────────",
         ALGO_COLORS["A* Search"]),
        ("", None),
        ("A* combines two terms:  f(n) = g(n) + h(n)", TEXT_COLOR),
        ("  g(n) = exact cost from START to current node   (like Dijkstra)",
         TEXT_MUTED),
        ("  h(n) = heuristic estimate from node to GOAL   (Manhattan dist)",
         TEXT_MUTED),
        ("", None),
        ("Dijkstra  — No heuristic. Explores ALL directions equally → HIGH node count.",
         ALGO_COLORS["Dijkstra"]),
        ("            Optimal cost but wastes time on irrelevant far-off cells.",
         ALGO_COLORS["Dijkstra"]),
        ("Greedy BFS— Only h(n). Races toward goal but ignores real costs →",
         ALGO_COLORS["Greedy BFS"]),
        ("            May choose expensive storm-zone paths. NOT always optimal.",
         ALGO_COLORS["Greedy BFS"]),
        ("A* Search — Uses g + h: FEWEST nodes AND optimal cost. Provably best.",
         ALGO_COLORS["A* Search"]),
        ("", None),
        ("Legend:  Cyan (•) = A* explored   Purple (•) = Dijkstra explored   Red (•) = Greedy BFS explored",
         TEXT_MUTED),
    ]

    # ── Button layout helper ──────────────────────────────────────
    def make_buttons(panel_top: int) -> dict:
        btn_w  = 105
        btn_h  = 26
        btn_y  = panel_top + 108
        labels = ["GOAL", "START", "OBSTACLE", "CLEAR", "MAZE", "WEATHER"]
        total  = len(labels)
        spacing = (WIN_W - total * btn_w) // (total + 1)
        rects = {}
        for i, name in enumerate(labels):
            rx = spacing + i * (btn_w + spacing)
            rects[name] = pygame.Rect(rx, btn_y, btn_w, btn_h)
        return rects

    # ── Main loop ─────────────────────────────────────────────────
    running = True
    while running:
        panel_top = GRID_H
        buttons   = make_buttons(panel_top)

        # ── Event handling ────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

                elif event.key == pygame.K_SPACE:
                    # Restart all drones at start position
                    drones = make_drones()

                elif event.key == pygame.K_w:
                    # Toggle storm weather
                    env.weather_active = not env.weather_active
                    env.compute_weights()
                    metrics = run_all()
                    drones  = make_drones()

                elif event.key == pygame.K_r:
                    # Recalculate all paths
                    env.compute_weights()
                    metrics = run_all()
                    drones  = make_drones()

            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()
                if my < GRID_H:
                    # Click inside grid
                    c = mx // CELL_SIZE
                    r = my // CELL_SIZE
                    if 0 <= r < ROWS and 0 <= c < COLS:
                        if click_mode == "GOAL":
                            if env.grid[r, c] == 0 and [r, c] != curr_start:
                                curr_goal = [r, c]
                                env.goal  = tuple(curr_goal)
                                metrics   = run_all()
                                drones    = make_drones()

                        elif click_mode == "START":
                            if env.grid[r, c] == 0 and [r, c] != curr_goal:
                                curr_start = [r, c]
                                env.start  = tuple(curr_start)
                                metrics    = run_all()
                                drones     = make_drones()

                        elif click_mode == "OBSTACLE":
                            if [r, c] != curr_start and [r, c] != curr_goal:
                                is_dragging = True
                                drag_value  = 1 - int(env.grid[r, c])
                                env.grid[r, c] = drag_value
                                env.compute_weights()
                                metrics = run_all()
                                drones  = make_drones()
                else:
                    # Click in bottom panel – check buttons
                    for bname, brect in buttons.items():
                        if brect.collidepoint(mx, my):
                            if bname == "GOAL":
                                click_mode = "GOAL"
                            elif bname == "START":
                                click_mode = "START"
                            elif bname == "OBSTACLE":
                                click_mode = "OBSTACLE"
                            elif bname == "CLEAR":
                                env.clear_obstacles()
                                env.compute_weights()
                                metrics = run_all()
                                drones  = make_drones()
                            elif bname == "MAZE":
                                env.generate_random_obstacles(density=0.25)
                                env.compute_weights()
                                metrics = run_all()
                                drones  = make_drones()
                            elif bname == "WEATHER":
                                env.weather_active = not env.weather_active
                                env.compute_weights()
                                metrics = run_all()
                                drones  = make_drones()

            elif event.type == pygame.MOUSEBUTTONUP:
                is_dragging = False

            elif event.type == pygame.MOUSEMOTION:
                if is_dragging and click_mode == "OBSTACLE":
                    mx, my = event.pos
                    if my < GRID_H:
                        c = mx // CELL_SIZE
                        r = my // CELL_SIZE
                        if 0 <= r < ROWS and 0 <= c < COLS:
                            if [r, c] != curr_start and [r, c] != curr_goal:
                                if int(env.grid[r, c]) != drag_value:
                                    env.grid[r, c] = drag_value
                                    env.compute_weights()
                                    metrics = run_all()
                                    drones  = make_drones()

        # ── Micro-animation updates ───────────────────────────────
        storm_angle += 0.038
        pulse_t     += 0.065

        start_px = grid_to_pixel(curr_start[0], curr_start[1])
        goal_px  = grid_to_pixel(curr_goal[0],  curr_goal[1])

        # Update each drone's position along its path
        for name, d in drones.items():
            d["prop_angle"] += d["prop_speed"]
            pix   = metrics[name]["pixel_path"]
            speed = d.get("speed", DRONE_SPEED)   # use per-drone speed
            if d["state"] == "FLYING" and pix and d["idx"] < len(pix):
                tx, ty = pix[d["idx"]]
                dx = tx - d["x"]
                dy = ty - d["y"]
                dist = math.hypot(dx, dy)
                if dist <= speed:
                    d["x"], d["y"] = float(tx), float(ty)
                    d["idx"] += 1
                    if d["idx"] >= len(pix):
                        d["state"] = "ARRIVED"
                else:
                    ang = math.atan2(dy, dx)
                    d["x"] += speed * math.cos(ang)
                    d["y"] += speed * math.sin(ang)

        # ════════════════════════════════════════════════════════════
        #  RENDER PASS
        # ════════════════════════════════════════════════════════════
        screen.fill(BG_COLOR)

        # ── A. Grid cells ─────────────────────────────────────────
        for r in range(ROWS):
            for c in range(COLS):
                rect = pygame.Rect(c * CELL_SIZE, r * CELL_SIZE,
                                   CELL_SIZE, CELL_SIZE)
                # Grid line
                pygame.draw.rect(screen, GRID_LINE_COLOR, rect, 1)

                if env.grid[r, c] == 1:
                    # Obstacle – filled block with highlighted border
                    inner = rect.inflate(-4, -4)
                    pygame.draw.rect(screen, OBSTACLE_COLOR, inner,
                                     border_radius=3)
                    pygame.draw.rect(screen, OBSTACLE_BORDER, inner, 1,
                                     border_radius=3)
                elif env.weather_active:
                    # Tint storm cells slightly
                    for si, storm in enumerate(env.storms):
                        sr, sc = storm["center"]
                        dist   = math.hypot(r - sr, c - sc)
                        if dist <= storm["radius"]:
                            sc_color = STORM_COLORS[si % len(STORM_COLORS)]
                            tint     = pygame.Surface((CELL_SIZE - 2, CELL_SIZE - 2),
                                                      pygame.SRCALPHA)
                            tint.fill((*sc_color, 28))  # very translucent
                            screen.blit(tint, (c * CELL_SIZE + 1, r * CELL_SIZE + 1))
                            break

        # ── B. Explored node footprints (colour-coded dots) ───────
        for r in range(ROWS):
            for c in range(COLS):
                if env.grid[r, c] == 1:
                    continue
                if [r, c] == curr_start or [r, c] == curr_goal:
                    continue
                cx, cy = grid_to_pixel(r, c)
                # Dijkstra – top-right purple dot
                if (r, c) in metrics["Dijkstra"]["visited_set"]:
                    pygame.draw.circle(screen, ALGO_COLORS["Dijkstra"],
                                       (cx + 7, cy - 7), 3)
                # A* – top-left cyan dot
                if (r, c) in metrics["A* Search"]["visited_set"]:
                    pygame.draw.circle(screen, ALGO_COLORS["A* Search"],
                                       (cx - 7, cy - 7), 3)
                # Greedy BFS – bottom red dot
                if (r, c) in metrics["Greedy BFS"]["visited_set"]:
                    pygame.draw.circle(screen, ALGO_COLORS["Greedy BFS"],
                                       (cx, cy + 7), 3)

        # ── C. Storm zone animated spirals ────────────────────────
        if env.weather_active:
            for si, storm in enumerate(env.storms):
                sr, sc_pos  = storm["center"]
                storm_color = STORM_COLORS[si % len(STORM_COLORS)]
                cxs, cys    = grid_to_pixel(int(sr), int(sc_pos))
                pr           = int(storm["radius"] * CELL_SIZE)

                # Spiral arms (3-arm pinwheel)
                for arm in range(3):
                    pts = []
                    for rad in range(10, pr, 5):
                        theta = storm_angle + arm * (2 * math.pi / 3) + rad * 0.045
                        pts.append((cxs + rad * math.cos(theta),
                                    cys + rad * math.sin(theta)))
                    if len(pts) > 1:
                        pygame.draw.lines(screen, storm_color, False, pts, 2)

                # Outer boundary ring
                pygame.draw.circle(screen, storm_color, (cxs, cys), pr, 1)

                # Pulsing halo
                pulse_r = pr + int(math.sin(pulse_t * 1.4) * 4)
                dim_col = tuple(v // 4 for v in storm_color)
                pygame.draw.circle(screen, dim_col, (cxs, cys), pulse_r, 1)

                # Storm label
                s_lbl = fonts["small"].render(storm["label"], True, storm_color)
                screen.blit(s_lbl, (cxs - s_lbl.get_width() // 2, cys - pr - 14))

        # ── D+E. Draw all three algorithm paths simultaneously ─────
        # Greedy BFS first (bottom), Dijkstra second, A* last (on top)
        draw_all_paths(screen, metrics, drones,
                       list(reversed(ALGO_NAMES)))  # Greedy → Dijkstra → A*

        # ── On-grid path legend ────────────────────────────────────────
        draw_path_legend(screen, ALGO_NAMES, fonts)

        # ── F. Start & Goal beacons (pulsing rings) ───────────────
        sp_r = 9  + int((math.sin(pulse_t) + 1) * 5)
        gp_r = 11 + int((math.cos(pulse_t) + 1) * 6)

        # Start (green)
        pygame.draw.circle(screen, START_COLOR, start_px, sp_r, 1)
        pygame.draw.circle(screen, START_COLOR, start_px, 8)
        pygame.draw.circle(screen, BG_COLOR,    start_px, 3)

        # Goal (gold)
        pygame.draw.circle(screen, GOAL_COLOR,  goal_px,  gp_r, 1)
        pygame.draw.circle(screen, GOAL_COLOR,  goal_px,  12,   2)
        pygame.draw.circle(screen, GOAL_COLOR,  goal_px,  5)

        # Labels
        s_lbl = fonts["small"].render("START", True, START_COLOR)
        g_lbl = fonts["small"].render("GOAL",  True, GOAL_COLOR)
        screen.blit(s_lbl, (start_px[0] - s_lbl.get_width() // 2,
                             start_px[1] - 22))
        screen.blit(g_lbl, (goal_px[0]  - g_lbl.get_width() // 2,
                             goal_px[1]  - 24))

        # ── G. Draw drones (A* on top) ────────────────────────────
        # Draw in ALGO_NAMES order (Greedy BFS → Dijkstra → A*) so A* is on top
        for name in ALGO_NAMES:
            d   = drones[name]
            col = ALGO_COLORS[name]
            draw_drone(screen, d["x"], d["y"], col, d["prop_angle"])
            lbl = fonts["small"].render(name, True, col)
            screen.blit(lbl, (int(d["x"]) - lbl.get_width() // 2,
                               int(d["y"]) - 28))

        # ── H. Arrival overlay labels ─────────────────────────────
        arr_x = 8
        for name in ALGO_NAMES:
            if drones[name]["state"] == "ARRIVED":
                col  = ALGO_COLORS[name]
                card = fonts["body"].render(f"✔ {name} ARRIVED", True, col)
                screen.blit(card, (arr_x, GRID_H - 24))
                arr_x += card.get_width() + 18

        # ── NO PATH warning ───────────────────────────────────────
        np_x = WIN_W - 10
        for name in reversed(ALGO_NAMES):
            if drones[name]["state"] == "NO_PATH":
                col  = ALGO_COLORS[name]
                card = fonts["body"].render(f"✘ {name}: NO PATH", True, col)
                np_x -= card.get_width() + 10
                screen.blit(card, (np_x, GRID_H - 24))

        # ════════════════════════════════════════════════════════════
        #  BOTTOM PANEL
        # ════════════════════════════════════════════════════════════
        pygame.draw.rect(screen, PANEL_BG, (0, GRID_H, WIN_W, PANEL_H))
        pygame.draw.line(screen, PANEL_BORDER, (0, GRID_H), (WIN_W, GRID_H), 2)

        py = GRID_H + 10   # running y coordinate in the panel

        # ── Title ─────────────────────────────────────────────────
        title_surf = fonts["title"].render(
            "UAV PATH PLANNING  –  ALGORITHM PERFORMANCE COMPARISON", True,
            TEXT_COLOR)
        screen.blit(title_surf, (WIN_W // 2 - title_surf.get_width() // 2, py))
        py += 26

        # ── Metrics table ─────────────────────────────────────────
        COL_X = [10, 160, 310, 465]        # x positions for columns
        COL_H = ["METRIC",
                 "A* Search",
                 "Dijkstra",
                 "Greedy BFS"]
        COL_COLORS = [TEXT_MUTED,
                      ALGO_COLORS["A* Search"],
                      ALGO_COLORS["Dijkstra"],
                      ALGO_COLORS["Greedy BFS"]]

        # Header row
        for xi, (hdr, hcol) in enumerate(zip(COL_H, COL_COLORS)):
            hs = fonts["head"].render(hdr, True, hcol)
            screen.blit(hs, (COL_X[xi], py))
        py += 18
        pygame.draw.line(screen, PANEL_BORDER, (0, py), (WIN_W, py), 1)
        py += 4

        ROW_H = 16   # row height in pixels

        def draw_table_row(label: str, values: list, lower_is_better: bool = True):
            """Render one metrics table row, highlighting the best value."""
            nonlocal py

            # Determine best index (lowest or highest depending on metric)
            numeric = []
            for v in values:
                try:
                    # Strip units like µs / ms / N/A
                    num_str = v.replace("ms", "").replace("µs", "").replace("N/A", "9e9")
                    numeric.append(float(num_str))
                except Exception:
                    numeric.append(float("inf"))

            best_idx = numeric.index(min(numeric) if lower_is_better
                                     else max(numeric))

            # Label column
            lbl = fonts["body"].render(label, True, TEXT_MUTED)
            screen.blit(lbl, (COL_X[0], py))

            # Value columns
            for i, (val, name) in enumerate(zip(values, ALGO_NAMES)):
                col = ALGO_COLORS[name]
                if i == best_idx:
                    badge = fonts["mono"].render(val + "  ✦", True, HIGHLIGHT_GOLD)
                else:
                    badge = fonts["mono"].render(val, True, col)
                screen.blit(badge, (COL_X[i + 1], py))

            py += ROW_H

        def fmt_time(m) -> str:
            t = m["time_us"]
            return f"{t / 1000:.2f}ms" if t >= 1000 else f"{t:.0f}µs"

        def fmt_cost(m) -> str:
            return f"{m['cost']:.1f}" if m["path"] else "N/A"

        def fmt_nodes(m) -> str:
            return str(m["explored"])

        def fmt_len(m) -> str:
            return str(len(m["path"])) if m["path"] else "N/A"

        draw_table_row("Path length (steps)",
                       [fmt_len(metrics[n])   for n in ALGO_NAMES])
        draw_table_row("Total weighted cost",
                       [fmt_cost(metrics[n])  for n in ALGO_NAMES])
        draw_table_row("Nodes explored",
                       [fmt_nodes(metrics[n]) for n in ALGO_NAMES])
        draw_table_row("Execution time",
                       [fmt_time(metrics[n])  for n in ALGO_NAMES])

        py += 4
        pygame.draw.line(screen, PANEL_BORDER, (0, py), (WIN_W, py), 1)
        py += 6

        # ── Control Buttons ───────────────────────────────────────
        btn_configs = {
            "GOAL":     ("SET GOAL",   GOAL_COLOR,   (50, 40, 10)),
            "START":    ("SET START",  START_COLOR,  (10, 40, 20)),
            "OBSTACLE": ("OBSTACLES",  TEXT_COLOR,   (30, 30, 42)),
            "CLEAR":    ("CLEAR MAP",  (200, 70, 70), BG_COLOR),
            "MAZE":     ("GEN MAZE",   (150, 80, 220), BG_COLOR),
            "WEATHER":  (
                ("STORMS: ON" if env.weather_active else "STORMS: OFF"),
                (STORM_A_COLOR if env.weather_active else TEXT_MUTED),
                BG_COLOR
            ),
        }

        for bname, brect in buttons.items():
            cfg        = btn_configs[bname]
            btn_label  = cfg[0]
            btn_border = cfg[1]
            btn_bg     = cfg[2]

            # Active mode highlight
            is_active = (
                (bname == "GOAL"     and click_mode == "GOAL")     or
                (bname == "START"    and click_mode == "START")     or
                (bname == "OBSTACLE" and click_mode == "OBSTACLE")
            )
            if is_active:
                btn_bg = tuple(min(255, v + 30) for v in btn_bg)

            draw_rounded_rect(screen, btn_bg,    brect, radius=5)
            draw_rounded_rect(screen, btn_border, brect, radius=5,
                              border=1, border_color=btn_border)
            bl = fonts["body"].render(btn_label, True, btn_border)
            screen.blit(bl, (brect.x + (brect.width  - bl.get_width())  // 2,
                              brect.y + (brect.height - bl.get_height()) // 2))

        # ── Interaction mode hint ─────────────────────────────────
        py = buttons["GOAL"].bottom + 6
        mode_texts = {
            "GOAL":     ("MODE: Click grid to set GOAL position.",   GOAL_COLOR),
            "START":    ("MODE: Click grid to set START position.",  START_COLOR),
            "OBSTACLE": ("MODE: Click & drag grid to draw/erase OBSTACLES.", TEXT_COLOR),
        }
        mtxt, mcol = mode_texts[click_mode]
        ms = fonts["body"].render(mtxt, True, mcol)
        screen.blit(ms, (10, py))

        # Coordinate info (right-aligned)
        cs = fonts["body"].render(
            f"START: {tuple(curr_start)}   │   GOAL: {tuple(curr_goal)}",
            True, TEXT_COLOR)
        screen.blit(cs, (WIN_W - cs.get_width() - 10, py))

        py += 17
        pygame.draw.line(screen, PANEL_BORDER, (0, py), (WIN_W, py), 1)
        py += 7

        # ── "Why A*" explanation block ────────────────────────────
        for text, col in WHY_LINES:
            if not text:
                py += 4
                continue
            surf = fonts["small"].render(text, True, col or TEXT_COLOR)
            screen.blit(surf, (10, py))
            py += 13

        # ── Keyboard shortcut legend (bottom-right) ───────────────
        key_hints = [
            "SPACE = restart drones",
            "W = toggle storms",
            "R = recalculate paths",
            "ESC = exit",
        ]
        kx = WIN_W - 185
        ky = GRID_H + 10
        for kh in key_hints:
            ks = fonts["small"].render(kh, True, TEXT_MUTED)
            screen.blit(ks, (kx, ky))
            ky += 15

        # ── Algorithm colour legend ───────────────────────────────
        lx = WIN_W - 185
        ly = ky + 6
        for name in ALGO_NAMES:
            dot_col = ALGO_COLORS[name]
            pygame.draw.circle(screen, dot_col, (lx + 5, ly + 5), 5)
            nl = fonts["small"].render(name, True, dot_col)
            screen.blit(nl, (lx + 15, ly))
            ly += 14

        # ── Final flip ────────────────────────────────────────────
        pygame.display.flip()
        clock.tick(60)     # 60 FPS cap

    pygame.quit()
    sys.exit(0)
