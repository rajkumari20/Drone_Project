import numpy as np

GRID_SIZE = 20

def create_environment():
    grid = np.zeros((GRID_SIZE, GRID_SIZE))

    obstacles = [
        (5, 5),
        (5, 6),
        (5, 7),
        (10, 10),
        (11, 10),
        (12, 10),
        (8, 15),
        (9, 15),
        (10, 15)
    ]

    for obs in obstacles:
        grid[obs] = 1

    return grid
