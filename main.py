"""AI Search Algorithm Visualizer, AI-211 project. Run this file to start."""
import random
import sys
import time
import tkinter as tk
from tkinter import ttk

from algorithms import COLS, ROWS, astar, bfs, dfs, greedy, ucs

# name: (function, short explanation)
ALGORITHMS = {
    "Breadth-First Search": (bfs, "Queue. Explores the oldest cell first, level by level."),
    "Depth-First Search": (dfs, "Stack. Explores the newest cell first, one branch at a time."),
    "Uniform-Cost Search": (ucs, "f(n) = g(n). Explores the cell that is cheapest to reach."),
    "Greedy Best-First": (greedy, "f(n) = h(n). Explores the cell that looks closest to the goal."),
    "A* Search": (astar, "f(n) = g(n) + h(n). Cost so far plus the estimate left."),
}

BACKGROUND, INK, GRAY = "#ffffff", "#17212c", "#5a6773"
EMPTY, WALL, FRONTIER = "#eef1f5", "#26323e", "#ffc285"
EARLY, LATE = "#a99cf0", "#4527b8"          # explored cells go from light to dark
PATH, START, GOAL = "#e0203f", "#0b7a3b", "#e0203f"

GROW_TIME = 0.30        # seconds for one cell to grow to full size
PATH_TIME = 0.9         # seconds to draw the final path


def blend(a, b, t):
    """Mix two colours: t=0 gives a, t=1 gives b."""
    mixed = "#"
    for i in (1, 3, 5):
        x, y = int(a[i:i + 2], 16), int(b[i:i + 2], 16)
        mixed += f"{round(x + (y - x) * t):02x}"
    return mixed


class App:
    def __init__(self, root):
        self.root = root
        self.walls = set()
        self.start, self.goal = (7, 4), (7, 22)
        self.zoom = max(1, root.winfo_fpixels("1i") / 96)       # Windows display zoom, e.g. 1.25
        self.size = int(min((root.winfo_screenheight() - 170) / ROWS,
                            (root.winfo_screenwidth() - 390 * self.zoom) / COLS))
        self.build_window()
        self.draw_board()
        self.clear_search()
        self.last_time = time.perf_counter()
        self.update_frame()

    # ---------- window ----------

    def build_window(self):
        self.root.title("AI Search Algorithm Visualizer")
        self.root.configure(bg=BACKGROUND)
        self.root.resizable(False, False)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=BACKGROUND, foreground=INK, font=("Segoe UI", 11))
        style.configure("TScale", troughcolor=EMPTY)
        style.configure("TButton", padding=7, background=EMPTY, relief="flat")
        style.configure("Play.TButton", background=LATE, foreground="white", font=("Segoe UI", 11, "bold"))
        style.map("Play.TButton", background=[("active", "#5a3cd0")])
        style.map("TRadiobutton", background=[("active", BACKGROUND)], indicatorcolor=[("selected", LATE)])

        self.canvas = tk.Canvas(self.root, width=COLS * self.size, height=ROWS * self.size,
                                bg=BACKGROUND, highlightthickness=0)
        self.canvas.pack(side="left", padx=16, pady=16)
        self.canvas.bind("<Button-1>", self.mouse_down)
        self.canvas.bind("<B1-Motion>", self.mouse_drag)

        panel = ttk.Frame(self.root)
        panel.pack(side="left", fill="y", padx=(4, 18), pady=16)

        self.heading(panel, "Algorithm")
        self.choice = tk.StringVar(value="Breadth-First Search")
        for name in ALGORITHMS:
            ttk.Radiobutton(panel, text=name, value=name, variable=self.choice,
                            command=self.clear_search).pack(anchor="w", pady=2)
        self.about = tk.Label(panel, bg=BACKGROUND, fg=GRAY, font=("Segoe UI", 10),
                              width=32, height=2, wraplength=int(270 * self.zoom), justify="left", anchor="nw")
        self.about.pack(anchor="w", pady=(6, 10))

        self.play_button = ttk.Button(panel, text="Play", style="Play.TButton", command=self.play_or_pause)
        self.play_button.pack(fill="x", pady=2)
        row = ttk.Frame(panel)
        row.pack(fill="x")
        ttk.Button(row, text="Step", width=8, command=self.step).pack(side="left", expand=True, fill="x")
        ttk.Button(row, text="Reset", width=8, command=self.clear_search).pack(side="left", expand=True, fill="x")
        row = ttk.Frame(panel)
        row.pack(fill="x")
        ttk.Button(row, text="Random walls", command=self.random_walls).pack(side="left", expand=True, fill="x")
        ttk.Button(row, text="Clear walls", command=self.clear_walls).pack(side="left", expand=True, fill="x")

        row = ttk.Frame(panel)
        row.pack(fill="x", pady=10)
        ttk.Label(row, text="Speed").pack(side="left", padx=(0, 8))
        self.speed = tk.DoubleVar(value=50)     # cells per second
        ttk.Scale(row, from_=5, to=200, variable=self.speed).pack(side="left", expand=True, fill="x")

        self.heading(panel, "Results")
        self.results = {}
        for name in ("Nodes explored", "Max frontier size", "Path length", "Execution time"):
            row = ttk.Frame(panel)
            row.pack(fill="x", pady=1)
            ttk.Label(row, text=name).pack(side="left")
            self.results[name] = ttk.Label(row, font=("Segoe UI", 11, "bold"))
            self.results[name].pack(side="right")
        ttk.Label(panel, text="Purple: explored. Orange: frontier.\n"
                              "Drag on the grid to draw or erase walls.\nDrag S or G to move them.",
                  foreground=GRAY, font=("Segoe UI", 10)).pack(side="bottom", anchor="w")

    def heading(self, parent, text):
        ttk.Label(parent, text=text, font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 4))

    # ---------- drawing ----------

    def box(self, cell, scale=1.0):
        """Corner coordinates of a cell, shrunk towards its centre by scale."""
        x, y = self.center(cell)
        half = (self.size - 2) / 2 * scale
        return x - half, y - half, x + half, y + half

    def center(self, cell):
        return (cell[1] + 0.5) * self.size, (cell[0] + 0.5) * self.size

    def draw_board(self):
        self.canvas.delete("all")
        for r in range(ROWS):
            for c in range(COLS):
                color = WALL if (r, c) in self.walls else EMPTY
                self.canvas.create_rectangle(self.box((r, c)), fill=color, outline="")
        for cell, color, letter in ((self.start, START, "S"), (self.goal, GOAL, "G")):
            self.canvas.create_oval(self.box(cell, 0.9), fill=color, outline="", tags="ends")
            self.canvas.create_text(self.center(cell), text=letter, fill="white", tags="ends",
                                    font=("Segoe UI", -self.size // 2, "bold"))

    def grow(self, cell, color):
        """Add a small square that update_frame() grows to full size."""
        item = self.canvas.create_rectangle(self.box(cell, 0.1), fill=color, outline="", tags="search")
        self.growing.append((item, cell, color, time.perf_counter()))

    # ---------- mouse ----------

    def cell_under(self, event):
        r, c = int(event.y // self.size), int(event.x // self.size)
        return (r, c) if 0 <= r < ROWS and 0 <= c < COLS else None

    def mouse_down(self, event):
        cell = self.cell_under(event)
        if cell == self.start:
            self.tool = "start"
        elif cell == self.goal:
            self.tool = "goal"
        else:
            self.tool = "erase" if cell in self.walls else "wall"
            self.mouse_drag(event)

    def mouse_drag(self, event):
        cell = self.cell_under(event)
        if cell is None or cell in (self.start, self.goal):
            return
        if self.tool == "wall":
            self.walls.add(cell)
        elif self.tool == "erase":
            self.walls.discard(cell)
        elif cell in self.walls:
            return                      # start and goal cannot sit on a wall
        elif self.tool == "start":
            self.start = cell
        else:
            self.goal = cell
        self.draw_board()
        self.clear_search()

    def random_walls(self):
        cells = [(r, c) for r in range(ROWS) for c in range(COLS) if (r, c) not in (self.start, self.goal)]
        while True:                     # try again until a path exists
            self.walls = set(random.sample(cells, len(cells) // 4))
            if bfs(self.start, self.goal, self.walls)[1]:
                break
        self.draw_board()
        self.clear_search()

    def clear_walls(self):
        self.walls = set()
        self.draw_board()
        self.clear_search()

    # ---------- running a search ----------

    def clear_search(self):
        self.canvas.delete("search")
        self.history = []               # empty means the search has not run yet
        self.growing = []
        self.shown = 0                  # how many explored cells are on screen
        self.waiting = 0.0              # cells that are due but not shown yet
        self.path_done = 0.0            # 0 = path not drawn, 1 = fully drawn
        self.set_playing(False)
        self.about.config(text=ALGORITHMS[self.choice.get()][1])
        for label in self.results.values():
            label.config(text="–")

    def run_search(self):
        """Run the whole search at once. The animation then replays its history."""
        if self.history:
            return
        search = ALGORITHMS[self.choice.get()][0]
        begin = time.perf_counter()
        self.history, self.path, self.max_frontier = search(self.start, self.goal, self.walls)
        self.run_time = (time.perf_counter() - begin) * 1000

    def set_playing(self, playing):
        self.playing = playing
        self.play_button.config(text="Pause" if playing else "Play")

    def play_or_pause(self):
        if self.history and self.shown == len(self.history):
            self.clear_search()         # finished, so play again from the beginning
        self.run_search()
        self.set_playing(not self.playing)

    def step(self):
        self.run_search()
        self.set_playing(False)
        self.show_next_cell()

    def show_next_cell(self):
        if self.shown == len(self.history):
            return
        cell, added = self.history[self.shown]
        self.grow(cell, blend(EARLY, LATE, self.shown / len(self.history)))
        for nxt in added:
            self.grow(nxt, FRONTIER)
        self.canvas.tag_raise("ends")
        self.shown += 1
        self.results["Nodes explored"].config(text=self.shown)
        if self.shown == len(self.history):
            self.set_playing(False)
            self.results["Max frontier size"].config(text=self.max_frontier)
            self.results["Path length"].config(text=len(self.path) - 1 if self.path else "No path")
            self.results["Execution time"].config(text=f"{self.run_time:.2f} ms")

    # ---------- animation ----------

    def update_frame(self):
        """Runs about 60 times a second. Movement depends on real time, so it stays smooth."""
        now = time.perf_counter()
        passed = min(now - self.last_time, 0.1)
        self.last_time = now

        if self.playing:
            self.waiting += passed * self.speed.get()
            while self.waiting >= 1 and self.playing:
                self.waiting -= 1
                self.show_next_cell()

        still_growing = []
        for item, cell, color, born in self.growing:
            t = min((now - born) / GROW_TIME, 1)
            ease = 1 - (1 - t) ** 3     # fast at first, then slows down
            self.canvas.coords(item, self.box(cell, 0.1 + 0.9 * ease))
            self.canvas.itemconfig(item, fill=blend("#ffffff", color, 0.4 + 0.6 * ease))
            if t < 1:
                still_growing.append((item, cell, color, born))
        self.growing = still_growing

        finished = self.history and self.shown == len(self.history)
        if finished and self.path and not self.growing and self.path_done < 1:
            self.path_done = min(self.path_done + passed / PATH_TIME, 1)
            self.draw_path()

        self.root.after(10, self.update_frame)

    def draw_path(self):
        """Draw the path up to path_done, ending part of the way into a cell."""
        position = self.path_done * (len(self.path) - 1)
        whole = int(position)
        points = [self.center(cell) for cell in self.path[:whole + 1]]
        if whole < len(self.path) - 1:
            (x1, y1), (x2, y2) = points[-1], self.center(self.path[whole + 1])
            part = position - whole
            points.append((x1 + (x2 - x1) * part, y1 + (y2 - y1) * part))
        self.canvas.delete("path")
        for color, width in (("white", 0.36), (PATH, 0.22)):
            self.canvas.create_line(points, fill=color, width=self.size * width, capstyle="round",
                                    joinstyle="round", tags=("search", "path"))
        self.canvas.tag_raise("ends")


if __name__ == "__main__":
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)      # sharp text on Windows
    window = tk.Tk()
    App(window)
    window.mainloop()
