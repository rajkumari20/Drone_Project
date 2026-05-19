from environment import create_environment
from astar import astar
from visualization import visualize

def main():
    grid = create_environment()

    start = (0, 0)
    goal = (15, 15)

    path = astar(grid, start, goal)

    print("\nCalculated Path:\n")
    print(path)

    if path:
        print("\nPath Found Successfully!")
    else:
        print("\nNo Path Found!")

    visualize(grid, path, start, goal)

if __name__ == "__main__":
    main()
