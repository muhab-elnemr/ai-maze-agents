import tkinter as tk
import random
from collections import deque

# ---------- CONFIG ----------
CELL = 42
DEFAULT_DELAY = 220
ALPHA = 0.35
REVISIT_PENALTY = 8
RANDOM_EXPLORATION = 0.15

COST = {'.': 1.0, '~': 14.0, '+': 0.4, 'S': 0.0, 'G': 0.0}

maze = [
 ['S','.','.','~','~','~','~','~','.','.','.','.','.'],
 ['#','#','.','#','#','#','#','~','#','#','#','#','.'],
 ['.','.','.','.','.','.','.','~','.','.','.','.','.'],
 ['.','#','#','#','#','#','.','~','.','#','#','#','.'],
 ['.','.','+','+','+','+','.','~','.','.','.','.','.'],
 ['#','#','#','#','#','#','.','~','#','#','#','#','#'],
 ['.','.','.','.','.','.','.','~','.','.','.','.','.'],
 ['.','#','.','#','#','#','#','~','#','#','#','#','.'],
 ['.','#','.','.','.','.','.','.','.','+','+','+','.'],
 ['.','#','#','#','#','#','#','#','#','#','#','.','.'],
 ['.','.','.','.','.','.','.','.','.','.','.','.','.'],
 ['#','#','#','#','#','#','#','#','#','#','#','#','.'],
 ['.','.','.','.','.','.','.','.','.','.','.','.','G']
]

ROWS, COLS = len(maze), len(maze[0])
MOVES = [(-1,0),(0,1),(1,0),(0,-1)]

# find start & goal
START = GOAL = None
for r in range(ROWS):
    for c in range(COLS):
        if maze[r][c] == 'S': START = (r,c)
        if maze[r][c] == 'G': GOAL = (r,c)

# ---------- root ----------
root = tk.Tk()
root.title("ECU Ai Project (Maze)")
root.configure(bg="#071018")
root.geometry("1100x720")  # reasonable default; user can resize

# ---------- create scrollable area ----------
ui_canvas = tk.Canvas(root, bg="#071018", highlightthickness=0)
v_scroll = tk.Scrollbar(root, orient="vertical", command=ui_canvas.yview)
h_scroll = tk.Scrollbar(root, orient="horizontal", command=ui_canvas.xview)
ui_canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

v_scroll.pack(side="right", fill="y")
h_scroll.pack(side="bottom", fill="x")
ui_canvas.pack(side="left", fill="both", expand=True)

content_frame = tk.Frame(ui_canvas, bg="#071018")
# put the content_frame into the canvas
ui_canvas.create_window((0,0), window=content_frame, anchor="nw")

def _on_frame_configure(event):
    ui_canvas.configure(scrollregion=ui_canvas.bbox("all"))

content_frame.bind("<Configure>", _on_frame_configure)

# mousewheel support (Windows / Mac / Linux)
def _on_mousewheel(event):
    # vertical scroll
    if event.state & 0x0001:  # if Shift pressed -> horizontal scroll
        ui_canvas.xview_scroll(-1 * int(event.delta/120), "units")
    else:
        ui_canvas.yview_scroll(-1 * int(event.delta/120), "units")

# bind appropriate mousewheel events
root.bind_all("<MouseWheel>", _on_mousewheel)      # Windows
root.bind_all("<Shift-MouseWheel>", _on_mousewheel)
root.bind_all("<Button-4>", _on_mousewheel)        # Linux scroll up
root.bind_all("<Button-5>", _on_mousewheel)        # Linux scroll down

# ---------- layout inside content_frame ----------
# header
header_frame = tk.Frame(content_frame, bg="#071018")
header_frame.grid(row=0, column=0, columnspan=3, sticky="we", pady=(12,6), padx=12)
title_label = tk.Label(header_frame, text="ECU Ai Project (Maze)", font=("Segoe UI", 18, "bold"), bg="#071018", fg="#06b6d4")
title_label.pack(side="left", padx=(6,12))

# canvas for maze (large)
CANVAS_W = COLS * CELL
CANVAS_H = ROWS * CELL
canvas = tk.Canvas(content_frame, width=CANVAS_W, height=CANVAS_H, bg="#051018", highlightthickness=0)
canvas.grid(row=1, column=0, padx=16, pady=12)

# legend and stats on the right (in their own frame)
right_panel = tk.Frame(content_frame, bg="#071827")
right_panel.grid(row=1, column=1, sticky="n", padx=(8,24), pady=12)

# status label
info_var = tk.StringVar(value="Ready — choose an agent and press Run")
status_label = tk.Label(content_frame, textvariable=info_var, bg="#071018", fg="#e6eef8", font=("Segoe UI", 10), anchor="w")
status_label.grid(row=2, column=0, columnspan=2, sticky="we", padx=16, pady=(0,12))

# controls frame under canvas
ctrl_frame = tk.Frame(content_frame, bg="#0b1620")
ctrl_frame.grid(row=3, column=0, columnspan=2, sticky="we", padx=16, pady=(6,18))

# stats in right_panel
stats_card = tk.Frame(right_panel, bg="#0b1620")
stats_card.pack(fill="x", pady=(6,8), padx=6)
agent_label = tk.Label(stats_card, text="Agent: —", bg="#0b1620", fg="#e6eef8", font=("Segoe UI", 12, "bold"), anchor="w")
agent_label.pack(fill="x", padx=8, pady=(6,2))
steps_label = tk.Label(stats_card, text="Steps: 0", bg="#0b1620", fg="#e6eef8", anchor="w")
steps_label.pack(fill="x", padx=8, pady=2)
cost_label = tk.Label(stats_card, text="Total Cost: 0.00", bg="#0b1620", fg="#e6eef8", anchor="w")
cost_label.pack(fill="x", padx=8, pady=2)

# legend card
legend_card = tk.Frame(right_panel, bg="#071827")
legend_card.pack(fill="both", pady=(6,8), padx=6)
def legend_item(parent, name, color):
    f = tk.Frame(parent, bg="#071827")
    f.pack(anchor="w", pady=6, padx=8)
    c = tk.Canvas(f, width=20, height=12, bg="#071827", highlightthickness=0)
    c.create_rectangle(0,0,20,12, fill=color, outline="")
    c.pack(side="left")
    tk.Label(f, text=name, bg="#071827", fg="#e6eef8", font=("Segoe UI", 10)).pack(side="left", padx=8)

legend_item(legend_card, "Start", "#06b6d4")
legend_item(legend_card, "Goal", "#10b981")
legend_item(legend_card, "Floor", "#f8fafc")
legend_item(legend_card, "Expensive", "#b91c1c")
legend_item(legend_card, "Cheap", "#7c3aed")
tk.Label(legend_card, text="", bg="#071827").pack()
TRAIL_COLORS = {"random":"#fef3c7","reflex":"#ffedd5","goal":"#dbecff","utility":"#f3e8ff"}
legend_item(legend_card, "Random trail", TRAIL_COLORS["random"])
legend_item(legend_card, "Reflex trail", TRAIL_COLORS["reflex"])
legend_item(legend_card, "Goal trail", TRAIL_COLORS["goal"])
legend_item(legend_card, "Utility trail", TRAIL_COLORS["utility"])

# ---------- state ----------
agent_pos = START
prev_pos = None
last_positions = deque(maxlen=3)
visited = set()
trail = []

steps = 0
total_cost = 0.0
agent_type = None
path = []
running_job = None
delay = DEFAULT_DELAY

AGENT_COLORS = {"random":"#f59e0b","reflex":"#f97316","goal":"#3b82f6","utility":"#a78bfa"}

# ---------- helpers ----------
def valid(p):
    r,c = p
    return 0 <= r < ROWS and 0 <= c < COLS and maze[r][c] != '#'

def cell_cost(p):
    return COST[maze[p[0]][p[1]]]

def manhattan(a,b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

# ---------- draw ----------
def draw():
    canvas.delete("all")
    for r in range(ROWS):
        for c in range(COLS):
            x1,y1 = c*CELL, r*CELL
            x2,y2 = x1+CELL, y1+CELL
            tile = maze[r][c]
            if tile == '#': color="#021016"
            elif tile == 'S': color="#06b6d4"
            elif tile == 'G': color="#10b981"
            elif tile == '~': color="#b91c1c"
            elif tile == '+': color="#7c3aed"
            else: color="#f8fafc"
            canvas.create_rectangle(x1,y1,x2,y2,fill=color,outline="#09202a")

    for p in visited:
        r,c = p
        canvas.create_rectangle(c*CELL+6, r*CELL+6, c*CELL+CELL-6, r*CELL+CELL-6, fill="#dbeffc", outline="")

    for p in trail:
        r,c = p
        cx,cy = c*CELL+CELL//2, r*CELL+CELL//2
        canvas.create_oval(cx-3, cy-3, cx+3, cy+3, fill=TRAIL_COLORS.get(agent_type,"#ddd"), outline="")

    r,c = agent_pos
    cx,cy = c*CELL+CELL//2, r*CELL+CELL//2
    canvas.create_oval(cx-14, cy-14, cx+14, cy+14, fill=AGENT_COLORS.get(agent_type,"#f97316"), outline="#071827", width=2)

# ---------- BFS ----------
def bfs():
    q = deque([(START, [])])
    seen = {START}
    while q:
        pos, pth = q.popleft()
        if pos == GOAL:
            return pth
        for m in MOVES:
            n = (pos[0]+m[0], pos[1]+m[1])
            if valid(n) and n not in seen:
                seen.add(n)
                q.append((n, pth + [n]))
    return []

# ---------- step ----------
def step():
    global agent_pos, prev_pos, steps, total_cost, running_job

    if agent_pos == GOAL:
        info_var.set(f"{agent_type.upper()} finished — Steps: {steps} | Cost: {total_cost:.2f}")
        agent_label.config(text=f"Agent: {agent_type.upper()}")
        steps_label.config(text=f"Steps: {steps}")
        cost_label.config(text=f"Total Cost: {total_cost:.2f}")
        running_job = None
        return

    neighbors = [(agent_pos[0]+m[0], agent_pos[1]+m[1]) for m in MOVES if valid((agent_pos[0]+m[0], agent_pos[1]+m[1]))]
    if not neighbors:
        info_var.set("No valid moves — stopped")
        running_job = None
        return

    unvisited = [n for n in neighbors if n not in visited and n not in last_positions]
    if unvisited:
        options = unvisited
    else:
        options = [n for n in neighbors if n != prev_pos and n not in last_positions]
        if not options:
            options = [n for n in neighbors if n != prev_pos]
            if not options:
                options = neighbors

    next_pos = None
    if agent_type == "random":
        if random.random() < RANDOM_EXPLORATION:
            candidate_pool = neighbors
        else:
            candidate_pool = options
        if prev_pos:
            candidate_pool = sorted(candidate_pool, key=lambda p: manhattan(p, prev_pos), reverse=True)
        top_k = max(1, min(3, len(candidate_pool)))
        next_pos = random.choice(candidate_pool[:top_k])

    elif agent_type == "reflex":
        chosen = None
        for move in MOVES:
            candidate = (agent_pos[0]+move[0], agent_pos[1]+move[1])
            if candidate in options:
                chosen = candidate
                break
        if not chosen:
            for move in MOVES:
                candidate = (agent_pos[0]+move[0], agent_pos[1]+move[1])
                if candidate in neighbors:
                    chosen = candidate
                    break
        next_pos = chosen

    elif agent_type == "goal":
        if path:
            next_pos = path.pop(0)
        else:
            info_var.set("Goal agent: no path found (BFS failed)")
            running_job = None
            return

    elif agent_type == "utility":
        def utility_value(p):
            return total_cost + cell_cost(p) + ALPHA * manhattan(p, GOAL) + (REVISIT_PENALTY if p in visited else 0)
        next_pos = min(options, key=utility_value)

    if next_pos:
        prev_pos = agent_pos
        last_positions.append(prev_pos)
        agent_pos = next_pos
        visited.add(agent_pos)
        trail.append(agent_pos)
        steps += 1
        total_cost += cell_cost(agent_pos)

        agent_label.config(text=f"Agent: {agent_type.upper()}")
        steps_label.config(text=f"Steps: {steps}")
        cost_label.config(text=f"Total Cost: {total_cost:.2f}")
        info_var.set(f"{agent_type.upper()} — running")

        draw()
        running_job = root.after(delay, step)
    else:
        info_var.set(f"{agent_type.upper()} stopped (no acceptable move)")
        running_job = None

# ---------- controls ----------
def run_agent(t):
    global agent_type, agent_pos, prev_pos, last_positions, visited, steps, total_cost, path, trail, running_job, delay
    stop_agent()
    agent_type = t
    agent_pos = START
    prev_pos = None
    last_positions = deque(maxlen=3)
    visited = {START}
    trail = [START]
    steps = 0
    total_cost = 0.0
    path = bfs() if t == "goal" else []
    draw()
    info_var.set(f"{t.upper()} running...")
    agent_label.config(text=f"Agent: {agent_type.upper()}")
    steps_label.config(text=f"Steps: {steps}")
    cost_label.config(text=f"Total Cost: {total_cost:.2f}")
    running_job = root.after(delay, step)

def stop_agent():
    global running_job
    if running_job:
        root.after_cancel(running_job)
        running_job = None
        info_var.set("Stopped")

def reset_all():
    global agent_pos, prev_pos, last_positions, visited, steps, total_cost, agent_type, path, trail, running_job
    stop_agent()
    agent_type = None
    agent_pos = START
    prev_pos = None
    last_positions = deque(maxlen=3)
    visited = set()
    steps = 0
    total_cost = 0.0
    path = []
    trail = []
    draw()
    agent_label.config(text="Agent: —")
    steps_label.config(text="Steps: 0")
    cost_label.config(text="Total Cost: 0.00")
    info_var.set("Reset — choose an agent")

def set_speed(val):
    global delay
    try:
        v = float(val)
        delay = int(DEFAULT_DELAY * (11 - v) / 10)
    except:
        pass

# ---------- button builder ----------
def make_button(parent, text, cmd, width=12, bg="#184e63", fg="#e6eef8"):
    b = tk.Button(parent, text=text, command=cmd, width=width, bg=bg, fg=fg, activebackground="#0ea5e9", relief="flat", bd=0, padx=6, pady=6)
    b.bind("<Enter>", lambda e: b.config(bg="#0ea5e9"))
    b.bind("<Leave>", lambda e: b.config(bg=bg))
    return b

# place buttons in ctrl_frame
btn_frame = tk.Frame(ctrl_frame, bg="#0b1620")
btn_frame.pack(side="left", padx=8, pady=8)

make_button(btn_frame, "Random", lambda: run_agent("random"), width=10, bg="#f59e0b", fg="#071827").grid(row=0,column=0,padx=6)
make_button(btn_frame, "Simple Reflex", lambda: run_agent("reflex"), width=12, bg="#f97316", fg="#071827").grid(row=0,column=1,padx=6)
make_button(btn_frame, "Goal-Based (BFS)", lambda: run_agent("goal"), width=14, bg="#3b82f6").grid(row=0,column=2,padx=6)
make_button(btn_frame, "Utility-Based", lambda: run_agent("utility"), width=12, bg="#a78bfa").grid(row=0,column=3,padx=6)
make_button(btn_frame, "Stop", stop_agent, width=8, bg="#374151").grid(row=0,column=4,padx=6)
make_button(btn_frame, "Reset", reset_all, width=8, bg="#111827").grid(row=0,column=5,padx=6)

# speed control
speed_frame = tk.Frame(ctrl_frame, bg="#0b1620")
speed_frame.pack(side="right", padx=8)
tk.Label(speed_frame, text="Speed", bg="#0b1620", fg="#e6eef8").pack(side="left", padx=(6,4))
speed_slider = tk.Scale(speed_frame, from_=1, to=10, orient="horizontal", command=set_speed, bg="#0b1620", fg="#e6eef8", showvalue=False, length=140)
speed_slider.set(6)
speed_slider.pack(side="left", padx=(0,8))

# initial draw and labels
draw()
agent_label.config(text="Agent: —")
steps_label.config(text="Steps: 0")
cost_label.config(text="Total Cost: 0.00")
info_var.set("Ready — choose an agent and press Run")

root.mainloop()
