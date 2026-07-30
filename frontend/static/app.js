window.addEventListener('DOMContentLoaded', () => {
  const canvas = document.getElementById('gridCanvas');
  const ctx = canvas.getContext('2d');
  const canvasInfo = document.getElementById('canvasInfo');
  
  let rows = 20, cols = 20, cell = 28;
  let grid = Array.from({length: rows}, () => Array(cols).fill(0));
  let start = [0, 0], goal = [18, 18];
  let mode = 'GOAL';
  let currentResults = null;
  let showExplored = true;
  let showWeather = false;
  let animatePath = false;
  let animationProgress = 0;

  // UI state tracking
  const modeLabels = { GOAL: '📍 Set Goal', START: '🟢 Set Start', OBSTACLE: '🧱 Draw/Erase' };
  
  function updateModeIndicator() {
    canvasInfo.textContent = `Mode: ${modeLabels[mode]}`;
  }

  function fetchState(){
    fetch('/state')
      .then(r=>r.json())
      .then(j=>{
        rows = j.rows; cols = j.cols; grid = j.grid; start = j.start; goal = j.goal;
        resize(); draw();
        updateModeIndicator();
      })
      .catch(err=>{
        console.error('Failed to fetch /state', err);
        canvasInfo.textContent = '❌ Failed to load state';
      });
  }

  function resize(){
    canvas.width = cols * cell;
    canvas.height = rows * cell;
  }

  function draw(){
    // Background
    ctx.fillStyle = '#05050C';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Grid cells
    for(let r=0; r<rows; r++){
      for(let c=0; c<cols; c++){
        const x = c * cell, y = r * cell;
        ctx.strokeStyle = '#191928';
        ctx.lineWidth = 0.5;
        ctx.strokeRect(x, y, cell, cell);
        
        // Obstacles
        if(grid[r][c] === 1){
          ctx.fillStyle = '#46413C';
          ctx.fillRect(x+2, y+2, cell-4, cell-4);
          ctx.strokeStyle = '#5a544e';
          ctx.lineWidth = 1;
          ctx.strokeRect(x+2, y+2, cell-4, cell-4);
        }
      }
    }

    // Draw paths if results exist
    if(currentResults){
      drawExploredNodes(currentResults);
      drawPaths(currentResults);
    }

    // Start and goal positions
    drawMarker(start, '#3296FF', '🟢');
    drawMarker(goal, '#FFD964', '🎯');
  }

  function drawMarker(pos, color, emoji){
    const [r, c] = pos;
    const cx = c * cell + cell / 2;
    const cy = r * cell + cell / 2;
    const radius = cell / 2.8;
    
    // Glow effect
    ctx.shadowColor = color;
    ctx.shadowBlur = 12;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;
    
    // Border
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.stroke();
  }

  function drawExploredNodes(results){
    if(!showExplored) return;
    
    const colorMap = {
      'A* Search': 'rgba(0, 255, 255, 0.15)',
      'Dijkstra': 'rgba(180, 50, 255, 0.15)',
      'Greedy BFS': 'rgba(255, 50, 50, 0.15)'
    };
    
    for(const [name, res] of Object.entries(results)){
      if(!res.explored || res.explored.length === 0) continue;
      
      ctx.fillStyle = colorMap[name];
      for(const [r, c] of res.explored){
        const x = c * cell + 2;
        const y = r * cell + 2;
        ctx.fillRect(x, y, cell - 4, cell - 4);
      }
    }
  }

  function drawPaths(results){
    const styles = {
      'A* Search': '#00FFFF',
      'Dijkstra': '#B432FF',
      'Greedy BFS': '#FF3232'
    };
    const lineWidths = {
      'A* Search': 3.5,
      'Dijkstra': 3,
      'Greedy BFS': 2.5
    };
    
    for(const [name, res] of Object.entries(results)){
      if(!res.path || res.path.length === 0) continue;
      
      ctx.strokeStyle = styles[name];
      ctx.lineWidth = lineWidths[name];
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      
      let endIdx = res.path.length;
      if(animatePath){
        endIdx = Math.ceil(res.path.length * animationProgress);
      }
      
      if(endIdx > 0){
        ctx.beginPath();
        for(let i=0; i<endIdx; i++){
          const [r, c] = res.path[i];
          const x = c * cell + cell / 2;
          const y = r * cell + cell / 2;
          
          if(i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
    }
  }

  canvas.addEventListener('mousemove', (e) => {
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const c = Math.floor(x / cell);
    const r = Math.floor(y / cell);
    
    if(r >= 0 && r < rows && c >= 0 && c < cols){
      const cellValue = grid[r][c];
      const info = `(${r}, ${c})${cellValue === 1 ? ' [Obstacle]' : ''}`;
      canvasInfo.textContent = `${modeLabels[mode]} | ${info}`;
    }
  });

  canvas.addEventListener('mouseleave', () => {
    updateModeIndicator();
  });

  canvas.addEventListener('click', (e) => {
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const c = Math.floor(x / cell);
    const r = Math.floor(y / cell);
    
    if(r < 0 || r >= rows || c < 0 || c >= cols) return;
    
    if(mode === 'GOAL'){ goal = [r, c]; }
    else if(mode === 'START'){ start = [r, c]; }
    else if(mode === 'OBSTACLE'){ grid[r][c] = grid[r][c] === 1 ? 0 : 1; }
    
    draw();
  });

  // Button handlers
  document.getElementById('btnGoal').onclick = () => { mode = 'GOAL'; updateModeIndicator(); };
  document.getElementById('btnStart').onclick = () => { mode = 'START'; updateModeIndicator(); };
  document.getElementById('btnObstacle').onclick = () => { mode = 'OBSTACLE'; updateModeIndicator(); };
  
  document.getElementById('btnClear').onclick = () => {
    grid = Array.from({length: rows}, () => Array(cols).fill(0));
    currentResults = null;
    draw();
  };
  
  document.getElementById('btnMaze').onclick = () => {
    grid = Array.from({length: rows}, () => 
      Array.from({length: cols}, () => Math.random() < 0.25 ? 1 : 0)
    );
    currentResults = null;
    draw();
  };
  
  document.getElementById('btnRun').onclick = () => {
    const btn = document.getElementById('btnRun');
    btn.disabled = true;
    btn.textContent = '⏳ Running...';
    animationProgress = 0;
    
    fetch('/api/run', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({grid, start, goal})
    })
      .then(r => r.json())
      .then(j => {
        currentResults = j.results;
        renderResults(j.results);
        draw();
        
        if(animatePath){
          animatePathDrawing();
        }
      })
      .catch(err => {
        console.error('run failed', err);
        canvasInfo.textContent = '❌ Failed to run algorithms';
      })
      .finally(() => {
        btn.disabled = false;
        btn.textContent = '⚡ Run Algorithms';
      });
  };

  function animatePathDrawing(){
    animationProgress = 0;
    const duration = 800;
    const startTime = performance.now();
    
    function frame(now){
      const elapsed = now - startTime;
      animationProgress = Math.min(elapsed / duration, 1);
      draw();
      
      if(animationProgress < 1){
        requestAnimationFrame(frame);
      }
    }
    
    requestAnimationFrame(frame);
  }

  function renderResults(results){
    const el = document.getElementById('metrics');
    el.innerHTML = '';
    
    const table = document.createElement('table');
    table.className = 'results-table';
    
    // Header
    const header = table.createTHead();
    const headerRow = header.insertRow();
    headerRow.innerHTML = '<th>Algorithm</th><th>Path</th><th>Cost</th><th>Nodes</th><th>Time</th>';
    
    // Rows
    const tbody = table.createTBody();
    for(const [name, res] of Object.entries(results)){
      const row = tbody.insertRow();
      row.className = 'result-row';
      const icon = name === 'A* Search' ? '⭐' : name === 'Dijkstra' ? '✓' : '⚡';
      row.innerHTML = `
        <td><strong>${icon} ${name}</strong></td>
        <td>${res.path.length}</td>
        <td>${res.cost.toFixed(1)}</td>
        <td>${res.explored.length}</td>
        <td>${Math.round(res.time_us)}µs</td>
      `;
    }
    
    el.appendChild(table);
  }

  // Pygame launcher with grid sync
  document.getElementById('btnPygame').onclick = () => {
    const btn = document.getElementById('btnPygame');
    btn.disabled = true;
    btn.textContent = '⏳ Syncing & Launching...';
    
    // First sync the current grid state to backend
    fetch('/api/update-grid', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({grid, start, goal})
    })
    .then(() => fetch('/launch-pygame', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'}
    }))
    .then(r => r.json())
    .then(j => {
      console.log('Pygame simulator launched with state:', j);
    })
    .catch(err => {
      console.error('pygame launch failed', err);
      canvasInfo.textContent = '❌ Failed to launch Pygame simulator';
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = '🎮 Launch Pygame Simulator';
    });
  };

  // Checkbox handlers
  document.getElementById('chkShowExplored').addEventListener('change', (e) => {
    showExplored = e.target.checked;
    if(currentResults) draw();
  });
  
  document.getElementById('chkShowWeather').addEventListener('change', (e) => {
    showWeather = e.target.checked;
    if(currentResults) draw();
  });
  
  document.getElementById('chkAnimatePath').addEventListener('change', (e) => {
    animatePath = e.target.checked;
  });

  // Initial load
  fetchState();
});
