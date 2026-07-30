/**
 * ═══════════════════════════════════════════════════════════════════════════════
 *  AeroNav AI - Enhanced Web Simulation with 3 Drone Animation
 *  Replaces the Pygame visualizer with full browser-based rendering
 *  
 *  Features:
 *    - 3 animated drones (A*, Dijkstra, Greedy BFS) with spinning propellers
 *    - Color-coded path trails with styles (solid, dashed, dotted) + pixel offsets
 *    - Color-coded explored node footprints
 *    - Animated storm zone spirals
 *    - Pulsing start/goal beacons
 *    - Real-time metrics comparison table with gold-star best highlighting
 *    - Interactive click-to-place modes (GOAL, START, OBSTACLE with drag)
 * ═══════════════════════════════════════════════════════════════════════════════
 */

window.addEventListener('DOMContentLoaded', () => {
  // ── DOM References ──────────────────────────────────────────────
  const canvas = document.getElementById('gridCanvas');
  const ctx = canvas.getContext('2d');
  const canvasInfo = document.getElementById('canvasInfo');

  // ── Grid State ──────────────────────────────────────────────────
  let rows = 20, cols = 20, cellSize = 28;
  let grid = Array.from({ length: rows }, () => Array(cols).fill(0));
  let start = [0, 0];
  let goal = [18, 18];
  let storms = [];
  let weatherActive = true;
  let currentResults = null;
  let showExplored = true;
  let animatePathCheck = false;
  let mode = 'GOAL';

  // ── Animation State ─────────────────────────────────────────────
  let animFrameId = null;
  let stormAngle = 0;
  let pulseTime = 0;
  let lastTimestamp = 0;

  // ── Drone Animation State ───────────────────────────────────────
  let drones = {};
  let animationProgress = 0;
  let isAnimatingPath = false;
  let pathAnimationStart = 0;

  // ── Drag State ──────────────────────────────────────────────────
  let isDragging = false;
  let dragValue = 1;

  // ── Algorithm config ────────────────────────────────────────────
  const ALGO_NAMES = ['A* Search', 'Dijkstra', 'Greedy BFS'];

  const ALGO_COLORS = {
    'A* Search': { r: 0, g: 255, b: 255 },       // Cyan
    'Dijkstra': { r: 180, g: 50, b: 255 },        // Violet
    'Greedy BFS': { r: 255, g: 50, b: 50 },       // Red
  };

  const ALGO_COLOR_STRS = {
    'A* Search': '#00FFFF',
    'Dijkstra': '#B432FF',
    'Greedy BFS': '#FF3232',
  };

  // Per-algorithm pixel offsets so overlapping paths are visible
  const ALGO_OFFSETS = {
    'A* Search': 0,
    'Dijkstra': -4,
    'Greedy BFS': 4,
  };

  // Per-algorithm line widths
  const ALGO_WIDTHS = {
    'A* Search': 3.5,
    'Dijkstra': 3,
    'Greedy BFS': 2.5,
  };

  // Per-algorithm path styles
  const ALGO_STYLES = {
    'A* Search': 'solid',
    'Dijkstra': 'dash',
    'Greedy BFS': 'dot',
  };

  // Per-algorithm drone flight speed (pixels per frame)
  const DRONE_SPEEDS = {
    'A* Search': 5.0,
    'Dijkstra': 1.5,
    'Greedy BFS': 2.8,
  };

  // Per-algorithm prop speed
  const PROP_SPEEDS = {
    'A* Search': 0.45,
    'Dijkstra': 0.25,
    'Greedy BFS': 0.35,
  };

  // ── Storm Colors ────────────────────────────────────────────────
  const STORM_COLORS = [
    { r: 200, g: 50, b: 150 },   // Pink plasma
    { r: 50, g: 200, b: 200 },   // Teal ion
  ];

  // ── Mode Labels ─────────────────────────────────────────────────
  const modeLabels = {
    'GOAL': '📍 Click to set Goal',
    'START': '🟢 Click to set Start',
    'OBSTACLE': '🖱️ Click/drag to draw/erase obstacles',
  };

  function updateModeIndicator() {
    if (canvasInfo) {
      canvasInfo.textContent = `Mode: ${modeLabels[mode] || mode}`;
    }
  }

  // ══════════════════════════════════════════════════════════════════
  //  BACKEND COMMUNICATION
  // ══════════════════════════════════════════════════════════════════

  function fetchState() {
    fetch('/state')
      .then(r => r.json())
      .then(j => {
        rows = j.rows;
        cols = j.cols;
        grid = j.grid;
        start = j.start;
        goal = j.goal;
        weatherActive = j.weather_active;
        storms = j.storms || [];
        resizeCanvas();
        initDrones();
        updateUI();
      })
      .catch(err => {
        console.error('Failed to fetch /state', err);
        resizeCanvas();
      });
  }

  function syncGridToBackend() {
    fetch('/api/update-grid', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        grid: grid,
        start: start,
        goal: goal,
        weather_active: weatherActive,
      }),
    }).catch(err => console.error('Sync grid failed:', err));
  }

  // ══════════════════════════════════════════════════════════════════
  //  CANVAS SETUP
  // ══════════════════════════════════════════════════════════════════

  function resizeCanvas() {
    canvas.width = cols * cellSize;
    canvas.height = rows * cellSize;
  }

  function gridToPixel(r, c) {
    return { x: c * cellSize + cellSize / 2, y: r * cellSize + cellSize / 2 };
  }

  // ══════════════════════════════════════════════════════════════════
  //  UI UPDATES
  // ══════════════════════════════════════════════════════════════════

  function updateUI() {
    const el1 = document.getElementById('startPos');
    const el2 = document.getElementById('goalPos');
    const el3 = document.getElementById('weatherToggle');
    if (el1) el1.textContent = `(${start[0]}, ${start[1]})`;
    if (el2) el2.textContent = `(${goal[0]}, ${goal[1]})`;
    if (el3) el3.checked = weatherActive;
    updateModeIndicator();
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRONE MANAGEMENT
  // ══════════════════════════════════════════════════════════════════

  function initDrones() {
    const sp = gridToPixel(start[0], start[1]);
    drones = {};
    for (const name of ALGO_NAMES) {
      const hasPath = currentResults && currentResults[name] && currentResults[name].path && currentResults[name].path.length > 0;
      drones[name] = {
        x: sp.x,
        y: sp.y,
        pathIdx: 1,
        propAngle: 0,
        state: hasPath ? 'FLYING' : 'NO_PATH',
      };
    }
  }

  function resetDrones() {
    initDrones();
    animationProgress = 0;
    isAnimatingPath = false;
  }

  // ══════════════════════════════════════════════════════════════════
  //  RUN MISSION
  // ══════════════════════════════════════════════════════════════════

  function runMission() {
    const btn = document.getElementById('btnStart');
    if (btn) { btn.disabled = true; btn.textContent = '⏳ Running...'; }

    const statusEl = document.getElementById('status');
    if (statusEl) {
      statusEl.textContent = 'Running...';
      statusEl.style.color = '#00F0FF';
    }

    syncGridToBackend();

    const selectedAlgos = Array.from(document.querySelectorAll('.algo-select:checked')).map(cb => cb.value);
    const algosToSend = selectedAlgos.length > 0 ? selectedAlgos : ALGO_NAMES;

    fetch('/api/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        grid: grid,
        start: start,
        goal: goal,
        algorithm: algosToSend[0] || 'A* Search',
        algorithms: algosToSend,
        weather_active: weatherActive,
      }),
    })
      .then(r => r.json())
      .then(j => {
        currentResults = j.results;
        displayResults(j.results);
        if (statusEl) {
          statusEl.textContent = 'Complete ✓';
          statusEl.style.color = '#00FF41';
        }
        resetDrones();
        if (animatePathCheck) {
          startPathAnimation();
        }
      })
      .catch(err => {
        console.error('Mission failed:', err);
        if (statusEl) {
          statusEl.textContent = 'Failed ✗';
          statusEl.style.color = '#FF006E';
        }
      })
      .finally(() => {
        if (btn) { btn.disabled = false; btn.textContent = '🚀 Start Mission'; }
      });
  }

  // ══════════════════════════════════════════════════════════════════
  //  PATH ANIMATION
  // ══════════════════════════════════════════════════════════════════

  function startPathAnimation() {
    animationProgress = 0;
    isAnimatingPath = true;
    pathAnimationStart = performance.now();
  }

  // ══════════════════════════════════════════════════════════════════
  //  DISPLAY RESULTS
  // ══════════════════════════════════════════════════════════════════

  function displayResults(results) {
    const resultsDiv = document.getElementById('results');
    const tableBody = document.getElementById('performanceTable');

    if (resultsDiv) {
      let html = '';
      for (const [name, res] of Object.entries(results)) {
        const color = ALGO_COLOR_STRS[name];
        const icon = name === 'A* Search' ? '⭐' : name === 'Dijkstra' ? '✓' : '⚡';
        html += `<div style="margin-bottom:8px;padding:8px;background:rgba(0,240,255,0.05);border-left:3px solid ${color};border-radius:4px;font-size:12px;">
          <strong style="color:${color};">${icon} ${name}</strong><br>
          Path: ${res.path.length} steps | Cost: ${res.cost.toFixed(1)} | Nodes: ${res.explored.length} | Time: ${Math.round(res.time_us)}µs
        </div>`;
      }
      resultsDiv.innerHTML = html;
    }

    if (tableBody) {
      let rowsHtml = '<tr><th>Algorithm</th><th>Path</th><th>Cost</th><th>Nodes</th><th>Time</th></tr>';

      // Find best values for highlighting
      let bestCost = Infinity, bestNodes = Infinity, bestTime = Infinity;
      for (const [name, res] of Object.entries(results)) {
        if (res.path.length > 0 && res.cost < bestCost) bestCost = res.cost;
        if (res.explored.length < bestNodes) bestNodes = res.explored.length;
        if (res.time_us < bestTime) bestTime = res.time_us;
      }

      for (const [name, res] of Object.entries(results)) {
        const color = ALGO_COLOR_STRS[name];
        const icon = name === 'A* Search' ? '⭐' : name === 'Dijkstra' ? '✓' : '⚡';
        const isBestCost = res.path.length > 0 && res.cost === bestCost;
        const isBestNodes = res.explored.length === bestNodes;
        const isBestTime = res.time_us === bestTime;
        rowsHtml += `<tr>
          <td><strong style="color:${color};">${icon} ${name}</strong></td>
          <td>${res.path.length}</td>
          <td>${res.cost.toFixed(1)}${isBestCost ? ' ✦' : ''}</td>
          <td>${res.explored.length}${isBestNodes ? ' ✦' : ''}</td>
          <td>${Math.round(res.time_us)}µs${isBestTime ? ' ✦' : ''}</td>
        </tr>`;
      }
      tableBody.innerHTML = rowsHtml;
    }
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRAWING - MAIN
  // ══════════════════════════════════════════════════════════════════

  function draw(timestamp) {
    // Update animation timers
    if (timestamp) {
      const dt = lastTimestamp ? timestamp - lastTimestamp : 16;
      stormAngle += 0.038 * (dt / 16);
      pulseTime += 0.065 * (dt / 16);

      // Update path animation
      if (isAnimatingPath) {
        const elapsed = timestamp - pathAnimationStart;
        animationProgress = Math.min(elapsed / 800, 1);
        if (animationProgress >= 1) isAnimatingPath = false;
      }

      // Update drone positions
      updateDrones(dt);

      lastTimestamp = timestamp;
    }

    // Clear canvas
    ctx.fillStyle = '#05050C';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Draw grid cells
    drawGrid();

    // Draw storm zones (behind everything)
    if (weatherActive && storms.length > 0) {
      drawStorms();
    }

    // Draw explored nodes (behind paths/drones)
    if (currentResults && showExplored) {
      drawExploredNodes();
    }

    // Draw paths
    if (currentResults) {
      drawAllPaths();
    }

    // Draw start & goal beacons
    drawBeacon(start, '#3296FF', 9);
    drawBeacon(goal, '#FFD964', 11);

    // Draw labels
    drawLabel(start, 'START', '#3296FF', -22);
    drawLabel(goal, 'GOAL', '#FFD964', -24);

    // Draw path legend
    drawPathLegend();

    // Draw drones
    for (const name of ALGO_NAMES) {
      const d = drones[name];
      const col = ALGO_COLORS[name];
      drawDrone(d.x, d.y, col, d.propAngle);
      drawLabel([null, null], name, ALGO_COLOR_STRS[name], -28, d.x, d.y);
    }

    // Draw arrival / no-path overlays
    drawStatusOverlays();

    // Continue animation loop
    animFrameId = requestAnimationFrame(draw);
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRONE UPDATE LOOP
  // ══════════════════════════════════════════════════════════════════

  function updateDrones(dt) {
    for (const name of ALGO_NAMES) {
      const d = drones[name];
      if (!d) continue;

      // Spin propellers
      d.propAngle += PROP_SPEEDS[name] * (dt / 16);

      if (d.state !== 'FLYING') continue;

      const pix = getPixelPath(name);
      if (!pix || pix.length === 0) {
        d.state = 'NO_PATH';
        continue;
      }

      const speed = DRONE_SPEEDS[name] * (dt / 16);
      if (d.pathIdx >= pix.length) {
        d.state = 'ARRIVED';
        continue;
      }

      const target = pix[d.pathIdx];
      const dx = target.x - d.x;
      const dy = target.y - d.y;
      const dist = Math.hypot(dx, dy);

      if (dist <= speed) {
        d.x = target.x;
        d.y = target.y;
        d.pathIdx++;
        if (d.pathIdx >= pix.length) {
          d.state = 'ARRIVED';
        }
      } else {
        const ang = Math.atan2(dy, dx);
        d.x += speed * Math.cos(ang);
        d.y += speed * Math.sin(ang);
      }
    }
  }

  function getPixelPath(name) {
    if (!currentResults || !currentResults[name] || !currentResults[name].path) return null;
    const off = ALGO_OFFSETS[name] || 0;
    return currentResults[name].path.map(([r, c]) => {
      const p = gridToPixel(r, c);
      return { x: p.x + off, y: p.y + off };
    });
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRAWING - GRID
  // ══════════════════════════════════════════════════════════════════

  function drawGrid() {
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const x = c * cellSize, y = r * cellSize;
        const rect = { x, y, w: cellSize, h: cellSize };

        // Grid line
        ctx.strokeStyle = '#191928';
        ctx.lineWidth = 0.5;
        ctx.strokeRect(x, y, cellSize, cellSize);

        if (grid[r][c] === 1) {
          // Obstacle
          ctx.fillStyle = '#46413C';
          ctx.fillRect(x + 2, y + 2, cellSize - 4, cellSize - 4);
          ctx.strokeStyle = '#5a544e';
          ctx.lineWidth = 1;
          ctx.strokeRect(x + 2, y + 2, cellSize - 4, cellSize - 4);
        }
      }
    }
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRAWING - STORMS
  // ══════════════════════════════════════════════════════════════════

  function drawStorms() {
    for (let si = 0; si < storms.length; si++) {
      const storm = storms[si];
      const sr = storm.center[0];
      const sc = storm.center[1];
      const radius = storm.radius;
      const scolor = STORM_COLORS[si % STORM_COLORS.length];
      const cx = sc * cellSize + cellSize / 2;
      const cy = sr * cellSize + cellSize / 2;
      const pr = radius * cellSize;

      // Radial gradient fill
      const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, pr);
      grad.addColorStop(0, `rgba(${scolor.r}, ${scolor.g}, ${scolor.b}, 0.12)`);
      grad.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, cy, pr, 0, Math.PI * 2);
      ctx.fill();

      // Spiral pinwheel arms (3 arms)
      for (let arm = 0; arm < 3; arm++) {
        ctx.beginPath();
        let first = true;
        for (let rad = 10; rad < pr; rad += 5) {
          const theta = stormAngle + arm * (2 * Math.PI / 3) + rad * 0.045;
          const px = cx + rad * Math.cos(theta);
          const py = cy + rad * Math.sin(theta);
          if (first) { ctx.moveTo(px, py); first = false; }
          else ctx.lineTo(px, py);
        }
        ctx.strokeStyle = `rgba(${scolor.r}, ${scolor.g}, ${scolor.b}, 0.6)`;
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }

      // Outer boundary ring
      ctx.strokeStyle = `rgba(${scolor.r}, ${scolor.g}, ${scolor.b}, 0.4)`;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(cx, cy, pr, 0, Math.PI * 2);
      ctx.stroke();

      // Pulsing halo
      const pulseR = pr + Math.sin(pulseTime * 1.4) * 4;
      ctx.strokeStyle = `rgba(${scolor.r}, ${scolor.g}, ${scolor.b}, 0.15)`;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(cx, cy, pulseR, 0, Math.PI * 2);
      ctx.stroke();

      // Storm label
      ctx.fillStyle = `rgba(${scolor.r}, ${scolor.g}, ${scolor.b}, 0.8)`;
      ctx.font = '10px Arial';
      ctx.textAlign = 'center';
      ctx.fillText(storm.label, cx, cy - pr - 14);
    }
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRAWING - EXPLORED NODES
  // ══════════════════════════════════════════════════════════════════

  function drawExploredNodes() {
    const colorMap = {
      'A* Search': 'rgba(0, 240, 255, 0.12)',
      'Dijkstra': 'rgba(157, 0, 255, 0.12)',
      'Greedy BFS': 'rgba(255, 0, 110, 0.12)',
    };
    const dotColorMap = {
      'A* Search': '#00F0FF',
      'Dijkstra': '#9D00FF',
      'Greedy BFS': '#FF006E',
    };

    for (const [name, res] of Object.entries(currentResults)) {
      if (!res.explored || res.explored.length === 0) continue;

      // Fill background
      ctx.fillStyle = colorMap[name];
      for (const [r, c] of res.explored) {
        if (grid[r][c] === 1) continue;
        if (r === start[0] && c === start[1]) continue;
        if (r === goal[0] && c === goal[1]) continue;
        const x = c * cellSize + 2;
        const y = r * cellSize + 2;
        ctx.fillRect(x, y, cellSize - 4, cellSize - 4);
      }

      // Small corner dots (matching Pygame style)
      const offsets = {
        'A* Search': [-7, -7],     // top-left
        'Dijkstra': [7, -7],       // top-right
        'Greedy BFS': [0, 7],      // bottom
      };
      const [dx, dy] = offsets[name] || [0, 0];
      ctx.fillStyle = dotColorMap[name];
      for (const [r, c] of res.explored) {
        if (grid[r][c] === 1) continue;
        if (r === start[0] && c === start[1]) continue;
        if (r === goal[0] && c === goal[1]) continue;
        const cx = c * cellSize + cellSize / 2 + dx;
        const cy = r * cellSize + cellSize / 2 + dy;
        ctx.beginPath();
        ctx.arc(cx, cy, 2.5, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRAWING - PATHS
  // ══════════════════════════════════════════════════════════════════

  function drawStyledLine(pts, color, width, style) {
    if (pts.length < 2) return;

    if (style === 'solid') {
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.beginPath();
      ctx.moveTo(pts[0].x, pts[0].y);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
      ctx.stroke();
      return;
    }

    // Dash or dot style
    const segOn = style === 'dash' ? 8 : 3;
    const segOff = style === 'dash' ? 6 : 5;

    for (let i = 0; i < pts.length - 1; i++) {
      const x1 = pts[i].x, y1 = pts[i].y;
      const x2 = pts[i + 1].x, y2 = pts[i + 1].y;
      const dx = x2 - x1, dy = y2 - y1;
      const length = Math.hypot(dx, dy);
      if (length === 0) continue;
      const ux = dx / length, uy = dy / length;

      let pos = 0;
      let drawing = true;
      while (pos < length) {
        const seg = drawing ? segOn : segOff;
        const end = Math.min(pos + seg, length);
        if (drawing) {
          ctx.strokeStyle = color;
          ctx.lineWidth = width;
          ctx.lineCap = 'round';
          ctx.beginPath();
          ctx.moveTo(x1 + ux * pos, y1 + uy * pos);
          ctx.lineTo(x1 + ux * end, y1 + uy * end);
          ctx.stroke();
        }
        pos = end;
        drawing = !drawing;
      }
    }
  }

  function drawAllPaths() {
    // Draw in reverse order: Greedy BFS → Dijkstra → A* (A* on top)
    for (let i = ALGO_NAMES.length - 1; i >= 0; i--) {
      const name = ALGO_NAMES[i];
      const res = currentResults[name];
      if (!res || !res.path || res.path.length === 0) continue;

      const color = ALGO_COLOR_STRS[name];
      const width = ALGO_WIDTHS[name];
      const style = ALGO_STYLES[name];
      const off = ALGO_OFFSETS[name];

      // Build pixel path with offset
      const fullPix = res.path.map(([r, c]) => {
        const p = gridToPixel(r, c);
        return { x: p.x + off, y: p.y + off };
      });

      // Determine how much of the path to show
      let endIdx = fullPix.length;
      if (animatePathCheck && isAnimatingPath) {
        endIdx = Math.ceil(fullPix.length * animationProgress);
      }

      if (endIdx <= 0) continue;

      const visiblePix = fullPix.slice(0, endIdx);

      // Draw dimmed portion (behind drone) and bright portion (ahead)
      const d = drones[name];
      let droneIdx = Math.min(d.pathIdx, fullPix.length - 1);

      // Traversed portion (dim)
      const dimColor = name === 'A* Search' ? '#007F7F' :
        name === 'Dijkstra' ? '#5A1A7F' : '#7F1A1A';

      if (droneIdx > 0) {
        const traversed = fullPix.slice(0, Math.min(droneIdx + 1, endIdx));
        drawStyledLine(traversed, dimColor, width, style);
      }

      // Remaining portion (bright)
      const dronePt = { x: d.x + off, y: d.y + off };
      const remaining = [dronePt, ...fullPix.slice(Math.max(droneIdx, 0), endIdx)];
      if (remaining.length >= 2) {
        drawStyledLine(remaining, color, width, style);
      }

      // Waypoint dots at every grid node
      for (let j = 1; j < visiblePix.length - 1; j++) {
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(visiblePix[j].x, visiblePix[j].y, width, 0, Math.PI * 2);
        ctx.fill();
      }

      // Goal highlight
      if (fullPix.length > 0) {
        const last = fullPix[fullPix.length - 1];
        ctx.strokeStyle = color;
        ctx.lineWidth = width + 1;
        ctx.beginPath();
        ctx.arc(last.x, last.y, width + 2, 0, Math.PI * 2);
        ctx.stroke();
      }
    }
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRAWING - PATH LEGEND
  // ══════════════════════════════════════════════════════════════════

  function drawPathLegend() {
    const pad = 6;
    const lh = 16;
    const lw = 170;
    const lx = 6, ly = 6;
    const totalH = pad * 2 + lh * ALGO_NAMES.length;

    // Background panel
    ctx.fillStyle = 'rgba(8, 10, 18, 0.7)';
    ctx.fillRect(lx, ly, lw, totalH);
    ctx.strokeStyle = '#282C40';
    ctx.lineWidth = 1;
    ctx.strokeRect(lx, ly, lw, totalH);

    for (let i = 0; i < ALGO_NAMES.length; i++) {
      const name = ALGO_NAMES[i];
      const color = ALGO_COLOR_STRS[name];
      const style = ALGO_STYLES[name];
      const width = ALGO_WIDTHS[name];
      const ey = ly + pad + i * lh + lh / 2;

      // Swatch line
      const swatch = [
        { x: lx + pad, y: ey },
        { x: lx + pad + 28, y: ey },
      ];
      drawStyledLine(swatch, color, width, style);

      // Label
      ctx.fillStyle = color;
      ctx.font = '10px Arial';
      ctx.textAlign = 'left';
      ctx.fillText(name, lx + pad + 34, ey + 4);
    }
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRAWING - BEACONS
  // ══════════════════════════════════════════════════════════════════

  function drawBeacon(pos, color, baseRadius) {
    const { x, y } = gridToPixel(pos[0], pos[1]);
    const pulseR = baseRadius + Math.sin(pulseTime) * 3;

    // Outer pulsing ring
    ctx.strokeStyle = color;
    ctx.lineWidth = 1;
    ctx.globalAlpha = 0.5;
    ctx.beginPath();
    ctx.arc(x, y, pulseR, 0, Math.PI * 2);
    ctx.stroke();
    ctx.globalAlpha = 1;

    // Inner filled circle
    ctx.shadowColor = color;
    ctx.shadowBlur = 12;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, y, baseRadius * 0.7, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;

    // White border
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(x, y, baseRadius * 0.7, 0, Math.PI * 2);
    ctx.stroke();
  }

  function drawLabel(pos, text, color, yOff, overrideX, overrideY) {
    const { x, y } = pos[0] !== null ?
      gridToPixel(pos[0], pos[1]) :
      { x: overrideX, y: overrideY };
    ctx.fillStyle = color;
    ctx.font = 'bold 10px Arial';
    ctx.textAlign = 'center';
    ctx.fillText(text, x, y + yOff);
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRAWING - STATUS OVERLAYS
  // ══════════════════════════════════════════════════════════════════

  function drawStatusOverlays() {
    let ax = 8;
    for (const name of ALGO_NAMES) {
      const d = drones[name];
      if (d.state === 'ARRIVED') {
        ctx.fillStyle = ALGO_COLOR_STRS[name];
        ctx.font = 'bold 12px Arial';
        ctx.textAlign = 'left';
        const txt = `✔ ${name} ARRIVED`;
        ctx.fillText(txt, ax, canvas.height - 24);
        ax += ctx.measureText(txt).width + 18;
      }
    }

    let nx = canvas.width - 10;
    for (let i = ALGO_NAMES.length - 1; i >= 0; i--) {
      const name = ALGO_NAMES[i];
      const d = drones[name];
      if (d.state === 'NO_PATH') {
        ctx.fillStyle = ALGO_COLOR_STRS[name];
        ctx.font = 'bold 12px Arial';
        ctx.textAlign = 'right';
        const txt = `✘ ${name}: NO PATH`;
        nx -= ctx.measureText(txt).width + 10;
        ctx.fillText(txt, nx, canvas.height - 24);
      }
    }
  }

  // ══════════════════════════════════════════════════════════════════
  //  DRAWING - DRONE (Geometric Quadcopter)
  // ══════════════════════════════════════════════════════════════════

  function drawDrone(x, y, color, propAngle) {
    const size = 13;
    const { r, g, b } = color;
    const dark = `rgb(${Math.max(0, r - 90)}, ${Math.max(0, g - 90)}, ${Math.max(0, b - 90)})`;
    const mid = `rgb(${Math.max(0, r - 40)}, ${Math.max(0, g - 40)}, ${Math.max(0, b - 40)})`;
    const bright = `rgb(${Math.min(255, r + 60)}, ${Math.min(255, g + 60)}, ${Math.min(255, b + 60)})`;
    const bodyColor = '#1C2030';
    const bodyTop = '#343A50';
    const armTop = '#5A5F78';
    const armSide = '#2A2D3E';
    const rimColor = '#464E69';
    const motorSide = '#1E2132';
    const motorTop = '#373C55';
    const skidColor = '#262A3A';
    const white = '#FFFFFF';

    const ARM = size + 7;
    const ARM_W = 4;

    // Arm tip positions (isometric)
    const armDirs = [
      { dx: -1, dy: -1 }, { dx: 1, dy: -1 },
      { dx: 1, dy: 1 }, { dx: -1, dy: 1 },
    ];
    const armPts = armDirs.map(d => ({
      x: x + d.dx * ARM * 0.72,
      y: y + d.dy * ARM * 0.36,
    }));

    // Drop shadow
    ctx.fillStyle = 'rgba(0, 0, 0, 0.2)';
    ctx.beginPath();
    ctx.ellipse(x, y + size * 0.3, ARM * 0.6, ARM * 0.25, 0, 0, Math.PI * 2);
    ctx.fill();

    // Engine glow halo
    const glowGrad = ctx.createRadialGradient(x, y, 0, x, y, ARM + 10);
    glowGrad.addColorStop(0, `rgba(${r}, ${g}, ${b}, 0.08)`);
    glowGrad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = glowGrad;
    ctx.beginPath();
    ctx.arc(x, y, ARM + 10, 0, Math.PI * 2);
    ctx.fill();

    // Arm segments (underside, then top face, then edge line)
    for (const apt of armPts) {
      // Underside edge
      ctx.fillStyle = armSide;
      ctx.beginPath();
      ctx.moveTo(x, y + ARM_W);
      ctx.lineTo(x, y + ARM_W + 2);
      ctx.lineTo(apt.x, apt.y + ARM_W + 2);
      ctx.lineTo(apt.x, apt.y + ARM_W);
      ctx.closePath();
      ctx.fill();

      // Top face
      ctx.fillStyle = armTop;
      ctx.beginPath();
      ctx.moveTo(x - ARM_W, y);
      ctx.lineTo(x + ARM_W, y);
      ctx.lineTo(apt.x + ARM_W, apt.y);
      ctx.lineTo(apt.x - ARM_W, apt.y);
      ctx.closePath();
      ctx.fill();

      // Edge highlight
      ctx.strokeStyle = rimColor;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(apt.x, apt.y);
      ctx.stroke();
    }

    // Landing skids
    for (const apt of armPts) {
      const legBot = apt.y + size * 0.4 + 5;
      ctx.strokeStyle = skidColor;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(apt.x, apt.y + 3);
      ctx.lineTo(apt.x, legBot);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(apt.x - 4, legBot);
      ctx.lineTo(apt.x + 4, legBot);
      ctx.stroke();
    }

    // Motor cylinders
    const motorR = Math.max(5, Math.floor(size / 3) + 1);
    const motorH = Math.max(4, Math.floor(size / 4));
    for (const apt of armPts) {
      // Cylinder body
      ctx.fillStyle = motorSide;
      ctx.fillRect(apt.x - motorR, apt.y, motorR * 2, motorH);

      // Top cap
      ctx.fillStyle = motorTop;
      ctx.beginPath();
      ctx.ellipse(apt.x, apt.y - motorH / 2, motorR, motorH / 2, 0, 0, Math.PI * 2);
      ctx.fill();

      // Cap accent
      ctx.fillStyle = mid;
      ctx.beginPath();
      ctx.ellipse(apt.x, apt.y - motorH / 2 + 1, motorR - 2, motorH / 2 - 1, 0, 0, Math.PI * 2);
      ctx.fill();
    }

    // Propellers with motion blur
    const propRx = size + 2;
    const propRy = Math.max(3, Math.floor(size / 3));
    for (let i = 0; i < armPts.length; i++) {
      const apt = armPts[i];
      const spin = i % 2 === 0 ? propAngle : -propAngle;

      // Transparent disc
      ctx.fillStyle = `rgba(${r}, ${g}, ${b}, 0.15)`;
      ctx.beginPath();
      ctx.ellipse(apt.x, apt.y, propRx, propRy, 0, 0, Math.PI * 2);
      ctx.fill();

      // 4 blades
      for (let b = 0; b < 4; b++) {
        const ang = spin + b * Math.PI / 2;
        const ex = apt.x + Math.cos(ang) * propRx;
        const ey = apt.y + Math.sin(ang) * propRy;
        const sx = apt.x - Math.cos(ang) * propRx * 0.1;
        const sy = apt.y - Math.sin(ang) * propRy * 0.1;
        ctx.strokeStyle = bright;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(sx, sy);
        ctx.lineTo(ex, ey);
        ctx.stroke();
      }

      // Hub cap
      ctx.fillStyle = rimColor;
      ctx.beginPath();
      ctx.arc(apt.x, apt.y, 2.5, 0, Math.PI * 2);
      ctx.fill();
    }

    // Central body - lower plate
    const plateW = size - 2;
    const plateH = Math.max(3, Math.floor(size / 4));
    ctx.fillStyle = bodyColor;
    ctx.beginPath();
    ctx.moveTo(x - plateW, y + 2);
    ctx.lineTo(x + plateW, y + 2);
    ctx.lineTo(x + plateW, y + 2 + plateH);
    ctx.lineTo(x - plateW, y + 2 + plateH);
    ctx.closePath();
    ctx.fill();

    // Body glow
    const bodyGrad = ctx.createRadialGradient(x, y, 0, x, y, size + 6);
    bodyGrad.addColorStop(0, `rgba(${r}, ${g}, ${b}, 0.08)`);
    bodyGrad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = bodyGrad;
    ctx.beginPath();
    ctx.arc(x, y, size + 6, 0, Math.PI * 2);
    ctx.fill();

    // Main dome (two-tone)
    const bodyR = Math.floor(size / 2) + 4;
    ctx.fillStyle = bodyColor;
    ctx.beginPath();
    ctx.arc(x, y, bodyR, 0, Math.PI * 2);
    ctx.fill();

    // Upper hemisphere
    ctx.fillStyle = bodyTop;
    ctx.beginPath();
    ctx.ellipse(x, y - bodyR / 2, bodyR, bodyR / 2, 0, Math.PI, 0);
    ctx.fill();

    // Rim band
    ctx.strokeStyle = rimColor;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(x, y, bodyR, 0, Math.PI * 2);
    ctx.stroke();

    // Color accent band
    ctx.fillStyle = `rgba(${r}, ${g}, ${b}, 0.5)`;
    ctx.fillRect(x - bodyR - 1, y - 2, bodyR * 2 + 2, 4);

    // Specular highlight
    ctx.fillStyle = 'rgba(255, 255, 255, 0.5)';
    ctx.beginPath();
    ctx.arc(x - bodyR * 0.3, y - bodyR * 0.4, 3, 0, Math.PI * 2);
    ctx.fill();

    // Camera sensor pod
    ctx.fillStyle = '#0F1120';
    ctx.beginPath();
    ctx.arc(x, y + bodyR - 1, 3, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#00B4F0';
    ctx.beginPath();
    ctx.arc(x, y + bodyR - 1, 2, 0, Math.PI * 2);
    ctx.fill();

    // Navigation LEDs
    const tick = Math.floor(propAngle * 3);
    if (tick % 8 < 4) {
      // Front green
      ctx.fillStyle = '#00FF64';
      ctx.beginPath();
      ctx.arc(x, y - bodyR - 1, 2, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = 'rgba(0, 255, 100, 0.3)';
      ctx.beginPath();
      ctx.arc(x, y - bodyR - 1, 5, 0, Math.PI * 2);
      ctx.fill();
    }
    if ((tick + 4) % 8 < 4) {
      // Rear red
      ctx.fillStyle = '#FF3C3C';
      ctx.beginPath();
      ctx.arc(x, y + bodyR + 1, 2, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = 'rgba(255, 60, 60, 0.3)';
      ctx.beginPath();
      ctx.arc(x, y + bodyR + 1, 5, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // ══════════════════════════════════════════════════════════════════
  //  CANVAS INTERACTION
  // ══════════════════════════════════════════════════════════════════

  function getGridCell(e) {
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const c = Math.floor(x / cellSize);
    const r = Math.floor(y / cellSize);
    return { r, c, inBounds: r >= 0 && r < rows && c >= 0 && c < cols };
  }

  canvas.addEventListener('click', (e) => {
    const cell = getGridCell(e);
    if (!cell.inBounds) return;
    const { r, c } = cell;

    if (mode === 'GOAL') {
      if (grid[r][c] === 0 && (r !== start[0] || c !== start[1])) {
        goal = [r, c];
        document.getElementById('goalPos').textContent = `(${r}, ${c})`;
        currentResults = null;
        resetDrones();
        syncGridToBackend();
      }
    } else if (mode === 'START') {
      if (grid[r][c] === 0 && (r !== goal[0] || c !== goal[1])) {
        start = [r, c];
        document.getElementById('startPos').textContent = `(${r}, ${c})`;
        currentResults = null;
        resetDrones();
        syncGridToBackend();
      }
    } else if (mode === 'OBSTACLE') {
      if ((r !== start[0] || c !== start[1]) && (r !== goal[0] || c !== goal[1])) {
        grid[r][c] = grid[r][c] === 1 ? 0 : 1;
        currentResults = null;
        resetDrones();
        syncGridToBackend();
      }
    }
  });

  // Mouse move - hover info
  canvas.addEventListener('mousemove', (e) => {
    const cell = getGridCell(e);
    if (cell.inBounds && canvasInfo) {
      const val = grid[cell.r][cell.c];
      const extra = val === 1 ? ' [Obstacle]' : '';
      canvasInfo.textContent = `Mode: ${modeLabels[mode]} | Cell (${cell.r}, ${cell.c})${extra}`;
    }

    // Drag handling for obstacle mode
    if (isDragging && mode === 'OBSTACLE') {
      const { r, c, inBounds } = cell;
      if (inBounds && (r !== start[0] || c !== start[1]) && (r !== goal[0] || c !== goal[1])) {
        if (grid[r][c] !== dragValue) {
          grid[r][c] = dragValue;
          currentResults = null;
          resetDrones();
        }
      }
    }
  });

  canvas.addEventListener('mouseleave', () => {
    updateModeIndicator();
  });

  // Drag support
  canvas.addEventListener('mousedown', (e) => {
    if (mode !== 'OBSTACLE') return;
    const cell = getGridCell(e);
    if (!cell.inBounds) return;
    const { r, c } = cell;
    if ((r === start[0] && c === start[1]) || (r === goal[0] && c === goal[1])) return;

    isDragging = true;
    dragValue = grid[r][c] === 1 ? 0 : 1;
    grid[r][c] = dragValue;
    currentResults = null;
    resetDrones();
  });

  document.addEventListener('mouseup', () => {
    if (isDragging) {
      isDragging = false;
      syncGridToBackend();
    }
  });

  // ══════════════════════════════════════════════════════════════════
  //  GRID SIZE SETTER (exposed globally)
  // ══════════════════════════════════════════════════════════════════

  window.setGridSize = function (size) {
    rows = size;
    cols = size;
    if (size === 40) cellSize = 18;
    else if (size === 60) cellSize = 12;
    else cellSize = 28;

    grid = Array.from({ length: rows }, () => Array(cols).fill(0));
    currentResults = null;
    start = [0, 0];
    goal = [rows - 2, cols - 2];
    storms = [];
    weatherActive = true;

    document.getElementById('startPos').textContent = `(${start[0]}, ${start[1]})`;
    document.getElementById('goalPos').textContent = `(${goal[0]}, ${goal[1]})`;

    resizeCanvas();
    resetDrones();
    syncGridToBackend();
  };

  // ══════════════════════════════════════════════════════════════════
  //  EVENT BINDINGS
  // ══════════════════════════════════════════════════════════════════

  // Mode buttons using data-mode attribute
  document.querySelectorAll('[data-mode]').forEach(btn => {
    btn.addEventListener('click', () => {
      mode = btn.dataset.mode;
      updateModeIndicator();
    });
  });

  // Start Mission
  const btnStart = document.getElementById('btnStart');
  if (btnStart) btnStart.addEventListener('click', runMission);

  // Generate environment
  document.getElementById('btnGenerate').addEventListener('click', () => {
    let density = 0.25;
    if (document.getElementById('randomMaze') && document.getElementById('randomMaze').checked) {
      density = 0.25;
    } else if (document.getElementById('obstacleDensity')) {
      density = parseInt(document.getElementById('obstacleDensity').value) / 100;
    }
    grid = Array.from({ length: rows }, () =>
      Array.from({ length: cols }, () => Math.random() < density ? 1 : 0)
    );
    grid[start[0]][start[1]] = 0;
    grid[goal[0]][goal[1]] = 0;
    currentResults = null;
    resetDrones();
    syncGridToBackend();
  });

  // Clear map
  document.getElementById('btnClear').addEventListener('click', () => {
    grid = Array.from({ length: rows }, () => Array(cols).fill(0));
    currentResults = null;
    resetDrones();
    syncGridToBackend();
  });

  // Remove/fix Pygame button — replace with info alert
  const btnPygame = document.getElementById('btnPygame');
  if (btnPygame) {
    btnPygame.textContent = '🎨 Simulation In-Browser';
    btnPygame.style.opacity = '0.6';
    btnPygame.title = 'All simulation runs directly in the browser (Pygame replaced)';
    btnPygame.addEventListener('click', () => {
      alert('✅ All 3-drone animation now runs directly in the browser! Pygame is no longer needed.');
    });
  }

  // Obstacle density slider
  const densitySlider = document.getElementById('obstacleDensity');
  const densityVal = document.getElementById('densityValue');
  if (densitySlider && densityVal) {
    densitySlider.addEventListener('input', (e) => {
      densityVal.textContent = e.target.value;
    });
  }

  // Weather toggle
  const weatherToggle = document.getElementById('weatherToggle');
  if (weatherToggle) {
    weatherToggle.addEventListener('change', (e) => {
      weatherActive = e.target.checked;
    });
  }

  // Show explored nodes
  const chkExplored = document.getElementById('chkShowExplored');
  if (chkExplored) {
    chkExplored.addEventListener('change', (e) => {
      showExplored = e.target.checked;
    });
  }

  // Animate path
  const chkAnimate = document.getElementById('chkAnimatePath');
  if (chkAnimate) {
    chkAnimate.addEventListener('change', (e) => {
      animatePathCheck = e.target.checked;
      if (e.target.checked && currentResults) {
        startPathAnimation();
      }
    });
  }

  // Show storms checkbox
  const chkStorms = document.getElementById('chkShowStorms');
  if (chkStorms) {
    chkStorms.addEventListener('change', (e) => {
      weatherActive = e.target.checked;
    });
  }

  // ══════════════════════════════════════════════════════════════════
  //  INITIALIZATION
  // ══════════════════════════════════════════════════════════════════

  resizeCanvas();
  fetchState();
  resetDrones();
  updateModeIndicator();

  // Start the animation loop
  animFrameId = requestAnimationFrame(draw);

  // Highlight active nav item
  document.querySelectorAll('.nav-item a').forEach(link => {
    link.classList.remove('active');
    if (link.href === window.location.href) {
      link.classList.add('active');
    }
  });
});

