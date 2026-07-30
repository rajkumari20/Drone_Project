from flask import Flask, jsonify, render_template, request, redirect, url_for
import json
import numpy as np
from datetime import datetime

from environment import UAVEnvironment
from pathfinders import run_pathfinder

app = Flask(__name__, static_folder="frontend/static", template_folder="frontend/templates")

# Global experiment history
experiment_history = []

# Persistent environment state (shared across requests)
_env_state = None

def _get_env():
    """Get or create a persistent UAVEnvironment shared across requests."""
    global _env_state
    if _env_state is None:
        _env_state = UAVEnvironment(rows=20, cols=20)
        _env_state.weather_active = True
        _env_state.compute_weights()
    return _env_state

@app.route('/')
def landing():
    return render_template('landing.html')

@app.route('/index')
def index():
    return redirect(url_for('simulation'))

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/simulation')
def simulation():
    return render_template('simulation.html')

@app.route('/analytics')
def analytics():
    return render_template('analytics.html')

@app.route('/experiments')
def experiments():
    return render_template('experiments.html')

@app.route('/documentation')
def documentation():
    return render_template('documentation.html')

@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/state')
def state():
    env = _get_env()
    env.compute_weights()
    # Build storm data for frontend rendering
    storms_data = []
    for s in env.storms:
        storms_data.append({
            "center": [float(s["center"][0]), float(s["center"][1])],
            "radius": float(s["radius"]),
            "label":  s["label"],
        })
    return jsonify({
        'rows': env.rows,
        'cols': env.cols,
        'grid': env.grid.tolist(),
        'start': env.start,
        'goal': env.goal,
        'weather_active': env.weather_active,
        'storms': storms_data,
    })


@app.route('/api/update-grid', methods=['POST'])
def update_grid():
    """Update the persistent environment's grid from the frontend."""
    payload = request.json or {}
    env = _get_env()

    grid_list = payload.get('grid')
    start = payload.get('start')
    goal = payload.get('goal')
    weather_active = payload.get('weather_active')

    if grid_list is not None and len(grid_list) > 0:
        grid_arr = np.array(grid_list, dtype=np.int8)
        rows, cols = grid_arr.shape
        # Update environment dimensions to match new grid
        env.rows = rows
        env.cols = cols
        env.grid = grid_arr
        # Recreate weights with correct shape
        env.weights = np.ones((rows, cols), dtype=float)
    if start is not None and len(start) == 2:
        env.start = tuple(start)
    if goal is not None and len(goal) == 2:
        env.goal = tuple(goal)
    if weather_active is not None:
        env.weather_active = weather_active

    env.compute_weights()
    return jsonify({'status': 'ok', 'rows': env.rows, 'cols': env.cols})


@app.route('/api/run', methods=['POST'])
def run_mission():
    payload = request.json or {}
    env = _get_env()

    # Update environment from payload first
    grid_list = payload.get('grid')
    start = tuple(payload.get('start')) if payload.get('start') is not None else None
    goal = tuple(payload.get('goal')) if payload.get('goal') is not None else None
    algorithm = payload.get('algorithm', 'A* Search')
    weather_active = payload.get('weather_active')

    if grid_list is not None and len(grid_list) > 0:
        grid_arr = np.array(grid_list, dtype=np.int8)
        rows, cols = grid_arr.shape
        env.rows = rows
        env.cols = cols
        env.grid = grid_arr
        env.weights = np.ones((rows, cols), dtype=float)
    if start is not None:
        env.start = start
    if goal is not None:
        env.goal = goal
    if weather_active is not None:
        env.weather_active = weather_active

    # Recompute weights to match current grid/shape & weather state
    env.compute_weights()
    rows, cols = env.rows, env.cols

    selected_algos = payload.get('algorithms')
    if not selected_algos or not isinstance(selected_algos, list):
        selected_algos = ["A* Search", "Dijkstra", "Greedy BFS"]

    results = {}
    for name in selected_algos:
        res = run_pathfinder(name, env.grid, env.weights, env.start, env.goal)
        explored_list = []
        path_list = res['path'] if res['path'] else []
        
        if 'visited_set' in res and res['visited_set']:
            explored_list = list(res['visited_set'])
        
        results[name] = {
            'path': path_list,
            'explored': explored_list,
            'cost': float(res['cost']),
            'time_us': float(res['time_us']),
        }

    # Save to experiment history
    experiment = {
        'id': len(experiment_history) + 1,
        'timestamp': datetime.now().isoformat(),
        'algorithm': algorithm,
        'rows': rows,
        'cols': cols,
        'grid_size': rows,
        'results': results,
        'start': list(env.start),
        'goal': list(env.goal)
    }
    experiment_history.append(experiment)

    return jsonify({'results': results, 'start': env.start, 'goal': env.goal})

@app.route('/api/experiments')
def get_experiments():
    return jsonify(experiment_history)


@app.route('/launch-pygame', methods=['POST'])
def launch_pygame():
    """Legacy endpoint - Pygame has been replaced by browser-based simulation."""
    return jsonify({
        'status': 'Pygame simulator has been replaced by the in-browser simulation. All 3-drone animation runs directly in the web canvas.',
        'start': list(_get_env().start),
        'goal': list(_get_env().goal),
        'rows': _get_env().rows,
        'cols': _get_env().cols
    })


if __name__ == '__main__':
    port = 5050  # Default port; change if needed (5000 often used by AirPlay on macOS)
    app.run(port=port, debug=True)

