# AI Search Algorithm Visualizer

AI-211 project, GIK Institute. Mohid Salman (2025421), Syed Ali Abbas Abidi (2025806), Shafay Ali Hasan (2025775).

Shows how BFS, DFS, UCS, Greedy Best-First and A* search a grid with walls.

## Run

Needs Python 3.9 or newer. There is nothing to install.

    python main.py

## Files

- `algorithms.py`: the five searches
- `main.py`: the window and the animation

## The problem

- State: a cell. Actions: up, down, left, right. Every move costs 1.
- Goal test: done when a cell is explored, the same for all five.
- Heuristic for Greedy and A*: Manhattan distance.
