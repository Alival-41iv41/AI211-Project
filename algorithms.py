"""The five search algorithms. Every move costs 1.

Each search returns three things:
  history      - list of (explored cell, cells added to the frontier), used by the animation
  path         - cells from start to goal, empty if there is no path
  max_frontier - the largest size the frontier reached
"""
import heapq
from collections import deque

ROWS, COLS = 15, 27


def neighbors(cell, walls):
    """Open cells above, below, left and right."""
    r, c = cell
    around = [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
    return [(r, c) for r, c in around
            if 0 <= r < ROWS and 0 <= c < COLS and (r, c) not in walls]


def manhattan(a, b):
    """Heuristic h(n): steps to the goal if there were no walls."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def build_path(parent, goal):
    """Walk back from the goal to the start using the parent links."""
    if goal not in parent:
        return []
    path = []
    cell = goal
    while cell is not None:
        path.append(cell)
        cell = parent[cell]
    path.reverse()
    return path


def bfs(start, goal, walls):
    queue = deque([start])              # FIFO: the oldest cell comes out first
    parent = {start: None}
    history = []
    max_frontier = 1

    while queue:
        max_frontier = max(max_frontier, len(queue))
        cell = queue.popleft()
        added = []
        if cell != goal:
            for nxt in neighbors(cell, walls):
                if nxt not in parent:
                    parent[nxt] = cell
                    queue.append(nxt)
                    added.append(nxt)
        history.append((cell, added))
        if cell == goal:
            break
    return history, build_path(parent, goal), max_frontier


def dfs(start, goal, walls):
    stack = [(start, None)]             # LIFO: the newest cell comes out first
    parent = {}
    history = []
    max_frontier = 1

    while stack:
        max_frontier = max(max_frontier, len(stack))
        cell, came_from = stack.pop()
        if cell in parent:              # already explored from another side
            continue
        parent[cell] = came_from
        added = []
        if cell != goal:
            for nxt in neighbors(cell, walls):
                if nxt not in parent:
                    stack.append((nxt, cell))
                    added.append(nxt)
        history.append((cell, added))
        if cell == goal:
            break
    return history, build_path(parent, goal), max_frontier


def best_first(start, goal, walls, f):
    """Always explores the cell with the lowest f. UCS, Greedy and A* only differ in f."""
    g = {start: 0}                      # cost from the start to each cell
    parent = {start: None}
    explored = set()
    history = []
    max_frontier = 1
    count = 0                           # if two cells have equal f, the older one goes first
    heap = [(f(0, manhattan(start, goal)), count, start)]

    while heap:
        max_frontier = max(max_frontier, len(heap))
        _, _, cell = heapq.heappop(heap)
        if cell in explored:
            continue
        explored.add(cell)
        added = []
        if cell != goal:
            for nxt in neighbors(cell, walls):
                new_g = g[cell] + 1
                if nxt not in explored and (nxt not in g or new_g < g[nxt]):
                    g[nxt] = new_g
                    parent[nxt] = cell
                    count += 1
                    heapq.heappush(heap, (f(new_g, manhattan(nxt, goal)), count, nxt))
                    added.append(nxt)
        history.append((cell, added))
        if cell == goal:
            break
    return history, build_path(parent, goal), max_frontier


def ucs(start, goal, walls):
    return best_first(start, goal, walls, lambda g, h: g)


def greedy(start, goal, walls):
    return best_first(start, goal, walls, lambda g, h: h)


def astar(start, goal, walls):
    # the second h breaks ties: on equal f, prefer the cell closer to the goal
    return best_first(start, goal, walls, lambda g, h: (g + h, h))
