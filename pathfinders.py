import heapq
import time
import math

def heuristic(a, b):
    # Manhattan distance heuristic
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def run_pathfinder(algorithm_name, grid, weights, start, goal):
    """
    Wrapper to run pathfinders, measure performance metrics, and return details.
    """
    t_start = time.perf_counter_ns()
    
    if algorithm_name == "A* Search":
        path, explored_count = astar(grid, weights, start, goal)
    elif algorithm_name == "Dijkstra":
        path, explored_count = dijkstra(grid, weights, start, goal)
    elif algorithm_name == "Greedy BFS":
        path, explored_count = greedy_bfs(grid, weights, start, goal)
    else:
        path, explored_count = None, 0
        
    t_end = time.perf_counter_ns()
    
    # Calculate execution time in microseconds
    exec_time_us = (t_end - t_start) / 1000.0
    
    # Calculate total path cost based on cell weights
    path_cost = 0.0
    if path:
        # Cost is sum of weights of all steps (excluding the start cell itself)
        path_cost = sum(weights[p[0], p[1]] for p in path[1:])
        
    return {
        "path": path,
        "explored": explored_count,
        "time_us": exec_time_us,
        "cost": path_cost
    }

def astar(grid, weights, start, goal):
    rows, cols = grid.shape
    open_set = []
    # Entry format: (f_score, tiebreaker, node)
    # Using an incremental counter as tiebreaker to avoid tuple comparison on node coordinates
    counter = 0
    heapq.heappush(open_set, (heuristic(start, goal), counter, start))
    
    came_from = {}
    g_score = {start: 0.0}
    
    visited = set()
    explored_count = 0
    
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    
    while open_set:
        current = heapq.heappop(open_set)[2]
        
        if current in visited:
            continue
        visited.add(current)
        explored_count += 1
        
        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            return path, explored_count
            
        for dx, dy in directions:
            neighbor = (current[0] + dx, current[1] + dy)
            
            if (0 <= neighbor[0] < rows and 0 <= neighbor[1] < cols and grid[neighbor] == 0):
                # g_score incorporates neighbor's cell weight
                tentative_g = g_score[current] + weights[neighbor]
                
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score = tentative_g + heuristic(neighbor, goal)
                    counter += 1
                    heapq.heappush(open_set, (f_score, counter, neighbor))
                    
    return None, explored_count

def dijkstra(grid, weights, start, goal):
    rows, cols = grid.shape
    open_set = []
    counter = 0
    heapq.heappush(open_set, (0.0, counter, start))
    
    came_from = {}
    g_score = {start: 0.0}
    
    visited = set()
    explored_count = 0
    
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    
    while open_set:
        current = heapq.heappop(open_set)[2]
        
        if current in visited:
            continue
        visited.add(current)
        explored_count += 1
        
        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            return path, explored_count
            
        for dx, dy in directions:
            neighbor = (current[0] + dx, current[1] + dy)
            
            if (0 <= neighbor[0] < rows and 0 <= neighbor[1] < cols and grid[neighbor] == 0):
                # Dijkstra only uses actual accumulated cost (no heuristic)
                tentative_g = g_score[current] + weights[neighbor]
                
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    counter += 1
                    heapq.heappush(open_set, (tentative_g, counter, neighbor))
                    
    return None, explored_count

def greedy_bfs(grid, weights, start, goal):
    rows, cols = grid.shape
    open_set = []
    counter = 0
    heapq.heappush(open_set, (heuristic(start, goal), counter, start))
    
    came_from = {}
    visited = set()
    explored_count = 0
    
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    
    while open_set:
        current = heapq.heappop(open_set)[2]
        
        if current in visited:
            continue
        visited.add(current)
        explored_count += 1
        
        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            return path, explored_count
            
        for dx, dy in directions:
            neighbor = (current[0] + dx, current[1] + dy)
            
            if (0 <= neighbor[0] < rows and 0 <= neighbor[1] < cols and grid[neighbor] == 0):
                # Greedy BFS only evaluates heuristic to goal (completely ignores history/weights)
                if neighbor not in visited and neighbor not in came_from:
                    came_from[neighbor] = current
                    counter += 1
                    heapq.heappush(open_set, (heuristic(neighbor, goal), counter, neighbor))
                    
    return None, explored_count
