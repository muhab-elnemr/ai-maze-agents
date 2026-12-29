import tkinter as tk
import random
from collections import deque, defaultdict
import heapq
import copy

# ========== CONFIG ==========
CELL = 42
DELAY = 150             
ALPHA_HEUR = 0.35
COST = {'.': 1.0, '~': 14.0, '+': 0.4, 'S': 0.0, 'G': 0.0}

# ========== BASE MAP (for size & default S/G) ==========
TEMPLATE = [
 ['S','.','.','~','~','~','~','~','.','.','.','.','.'],
 ['#','#','.','#','#','#','#','~','#','#','#','#','.'],
 ['.','.','.','.','.','.','.','~','.','.','.','.','.'],
 ['.','#','#','#','#','#','.','~','.','#','#','#','.'],
 ['.','#','+','+','+','+','.','~','.','.','.','.','.'],
 ['#','#','#','#','#','#','.','~','#','#','#','#','#'],
 ['.','.','.','.','.','.','.','~','.','.','.','.','.'],
 ['.','#','.','#','#','#','#','~','#','#','#','#','.'],
 ['.','#','.','.','.','.','.','.','.','+','+','+','.'],
 ['.','#','#','#','#','#','#','#','#','#','#','.','.'],
 ['.','.','.','.','.','.','.','.','.','.','.','.','.'],
 ['#','#','#','#','#','#','#','#','#','#','#','#','.'],
 ['.','.','.','.','.','.','.','.','.','.','.','.','G']
]

maze = copy.deepcopy(TEMPLATE)
ROWS, COLS = len(maze), len(maze[0])
MOVES = [(-1,0),(0,1),(1,0),(0,-1)]

# find START and GOAL positions (fixed coordinates)
START = None; GOAL = None
for r in range(ROWS):
    for c in range(COLS):
        if TEMPLATE[r][c] == 'S': START = (r,c)
        if TEMPLATE[r][c] == 'G': GOAL = (r,c)
if START is None: START = (0,0)
if GOAL is None: GOAL = (ROWS-1, COLS-1)

# ========== UI SETUP ==========
root = tk.Tk()
root.title("Ai Project - ECU")
root.configure(bg="#071018")
root.geometry("980x720")

canvas = tk.Canvas(root, width=COLS*CELL, height=ROWS*CELL, bg="#051018", highlightthickness=0)
canvas.pack(pady=8)

info_var = tk.StringVar(value="Ready — choose an agent and press Run")
status = tk.Label(root, textvariable=info_var, bg="#071018", fg="#e6eef8", font=("Segoe UI", 10))
status.pack(pady=(4,8))

ctrl = tk.Frame(root, bg="#0b1620")
ctrl.pack(pady=(0,12))

def make_button(text, cmd, bg, fg="#071827", w=18):
    b = tk.Button(ctrl, text=text, command=cmd, width=w, bg=bg, fg=fg, relief="flat", padx=6, pady=6)
    b.pack(side="left", padx=6)
    return b

# ========== STATE ==========
agent_pos = START
last_positions = deque(maxlen=4)
visited = set()
visited_counts = defaultdict(int)
steps = 0
total_cost = 0.0
agent_type = None
path = []           # used only for optional previews (not for goal/utility decisions)
job = None

# control
stuck_counter = 0
STUCK_THRESHOLD = 10
MAX_STEPS = ROWS * COLS * 8

AGENT_COLORS = {"random":"#f59e0b","reflex":"#f97316","goal":"#3b82f6","utility":"#a78bfa"}

# ========== HELPERS ==========
def valid(p):
    r,c = p
    return 0<=r<ROWS and 0<=c<COLS and maze[r][c] != '#'

def cell_cost(p):
    return COST.get(maze[p[0]][p[1]], 1.0)

def manhattan(a,b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

# A* used by Reflex only (small quick sampling)
def a_star_general(start, goal, moves=None, jitter_cost=0.0, alpha=None, max_nodes=5000):
    if moves is None:
        moves = MOVES[:]; random.shuffle(moves)
    if alpha is None:
        alpha = ALPHA_HEUR
    heap = []
    heapq.heappush(heap, (alpha*manhattan(start,goal) + random.random()*1e-6, 0.0, start, []))
    g_costs = {start: 0.0}
    nodes = 0
    while heap and nodes < max_nodes:
        nodes += 1
        f, g, node, pth = heapq.heappop(heap)
        if node == goal:
            return pth
        if g > g_costs.get(node, float('inf')):
            continue
        for m in moves:
            n = (node[0]+m[0], node[1]+m[1])
            if not valid(n):
                continue
            base = cell_cost(n)
            jitter = 1.0 + random.uniform(-jitter_cost, jitter_cost)
            ng = g + max(0.0, base * jitter)
            if ng < g_costs.get(n, float('inf')):
                g_costs[n] = ng
                h = alpha * manhattan(n, goal)
                nf = ng + h + random.random()*1e-6
                heapq.heappush(heap, (nf, ng, n, pth + [n]))
    return []

# ========== RANDOM MAP GENERATOR (ensures at least connectivity S->G) ==========
def generate_random_map(obstacle_prob=0.20, tilde_prob=0.06, plus_prob=0.06, max_attempts=60):
    """
    Generate a solvable map by:
     - carving a random biased path from S to G
     - placing obstacles '#' and terrains '~' '+' elsewhere
    """
    global maze
    attempts = 0
    while attempts < max_attempts:
        attempts += 1
        new_map = [['.' for _ in range(COLS)] for _ in range(ROWS)]
        new_map[START[0]][START[1]] = 'S'
        new_map[GOAL[0]][GOAL[1]] = 'G'
        cur = START
        path_cells = {cur}
        steps_taken = 0
        max_steps = ROWS*COLS*4
        # carve path (biased toward goal but random)
        while cur != GOAL and steps_taken < max_steps:
            steps_taken += 1
            neighbors = []
            for m in MOVES:
                n = (cur[0]+m[0], cur[1]+m[1])
                if 0<=n[0]<ROWS and 0<=n[1]<COLS:
                    neighbors.append(n)
            neighbors.sort(key=lambda x: manhattan(x, GOAL))
            cutoff = max(1, min(3, len(neighbors)))
            nxt = random.choice(neighbors[:cutoff])
            new_map[nxt[0]][nxt[1]] = '.'
            path_cells.add(nxt)
            cur = nxt
        # fill other cells with obstacles/terrains with given probabilities
        for r in range(ROWS):
            for c in range(COLS):
                if (r,c) in path_cells or (r,c) == START or (r,c) == GOAL:
                    continue
                p = random.random()
                if p < obstacle_prob:
                    new_map[r][c] = '#'
                else:
                    if p < obstacle_prob + tilde_prob:
                        new_map[r][c] = '~'
                    elif p < obstacle_prob + tilde_prob + plus_prob:
                        new_map[r][c] = '+'
                    else:
                        new_map[r][c] = '.'
        # verify reachability
        q = deque([START])
        seen = {START}
        found = False
        while q:
            pos = q.popleft()
            if pos == GOAL:
                found = True; break
            for m in MOVES:
                n = (pos[0]+m[0], pos[1]+m[1])
                if 0<=n[0]<ROWS and 0<=n[1]<COLS and n not in seen and new_map[n[0]][n[1]] != '#':
                    seen.add(n); q.append(n)
        if found:
            maze = new_map
            return True
    maze = copy.deepcopy(TEMPLATE)
    return False

# ========== DRAW ==========
def draw():
    canvas.delete("all")
    for r in range(ROWS):
        for c in range(COLS):
            x1,y1 = c*CELL, r*CELL
            x2,y2 = x1+CELL, y1+CELL
            t = maze[r][c]
            if t == '#': col = "#021016"
            elif t == 'S': col = "#06b6d4"
            elif t == 'G': col = "#10b981"
            elif t == '~': col = "#b91c1c"
            elif t == '+': col = "#06b6d4"
            else: col = "#f8fafc"
            canvas.create_rectangle(x1,y1,x2,y2,fill=col,outline="#09202a")
    # visited shading
    for p in visited:
        r,c = p
        canvas.create_rectangle(c*CELL+6, r*CELL+6, c*CELL+CELL-6, r*CELL+CELL-6, fill="#dbeffc", outline="")
    # draw optional planned path preview (not used by goal/utility decisions)
    if path:
        for p in path:
            r,c = p
            canvas.create_rectangle(c*CELL+12, r*CELL+12, c*CELL+CELL-12, r*CELL+CELL-12, outline="#ffffff", width=0)
    # agent
    r,c = agent_pos
    cx,cy = c*CELL+CELL//2, r*CELL+CELL//2
    canvas.create_oval(cx-14, cy-14, cx+14, cy+14, fill=AGENT_COLORS.get(agent_type, "#f97316"), outline="#071827", width=2)

# ========== AGENT DECISION (online per-step) ==========
def utility_value(cell, weights=None):
    """Calculate utility score for a given neighbor cell."""
    # default weights (you can tune these)
    if weights is None:
        weights = {
            "dist": -1.6,       # negative because closer distance is better
            "cost": -2.0,
            "visited": -3.5,
            "noise": 0.8
        }
    # distance (Manhattan) scaled
    d = manhattan(cell, GOAL)
    # cost of stepping into that cell
    c = cell_cost(cell)
    # visited penalty
    v = visited_counts[cell]
    noise = random.uniform(-weights["noise"], weights["noise"])
    score = weights["dist"] * d + weights["cost"] * c + weights["visited"] * v + noise
    return score

def choose_goal_step(options):
    """
    Online Goal-based: choose neighbor that greedily reduces distance-to-goal,
    but break ties by cost + small noise + visited penalty.
    """
    best = None; best_score = 1e9
    for p in options:
        # lower score is better here (distance prioritized)
        sc = manhattan(p, GOAL) * 1.0 + cell_cost(p) * 0.8 + visited_counts[p] * 1.2 + random.random()*0.8
        if sc < best_score:
            best_score = sc; best = p
    return best

def choose_utility_step(options):
    """Choose neighbor with max utility_value (higher is better)."""
    best = None; best_score = -1e9
    for p in options:
        sc = utility_value(p)
        if sc > best_score:
            best_score = sc; best = p
    return best

# ========== STEP LOOP ==========
def step():
    global agent_pos, steps, total_cost, job, path, stuck_counter
    if steps >= MAX_STEPS:
        info_var.set(f"Stopped: exceeded maximum steps ({MAX_STEPS}).")
        return
    if agent_pos == GOAL:
        info_var.set(f"{agent_type.upper()} finished | Steps: {steps} | Cost: {total_cost:.2f}")
        return

    # All valid neighbors
    neighbors = [(agent_pos[0]+m[0], agent_pos[1]+m[1]) for m in MOVES if valid((agent_pos[0]+m[0], agent_pos[1]+m[1]))]
    # candidates exclude immediate backtrack to make moves more natural for some agents
    candidates = [n for n in neighbors if n not in last_positions]
    if not candidates:
        candidates = neighbors[:]

    # prefer never visited if exists (helps exploration)
    never_visited = [n for n in candidates if visited_counts[n] == 0]
    if never_visited:
        options = never_visited
    else:
        options = candidates[:]

    nxt = None

    if agent_type == "random":
        # simple uniform random neighbor
        nxt = random.choice(neighbors) if neighbors else agent_pos

    elif agent_type == "reflex":
        # 1-step lookahead using a quick A* sample; small exploration epsilon
        EPSILON = 0.12
        if random.random() < EPSILON:
            nxt = random.choice(options) if options else agent_pos
        else:
            # score options by immediate cost + estimate to goal via quick A*
            scored = []
            for p in options:
                immediate = cell_cost(p)
                sub_path = a_star_general(start=p, goal=GOAL, jitter_cost=0.02, alpha=ALPHA_HEUR, max_nodes=200)
                if sub_path:
                    est = sum(cell_cost(x) for x in sub_path)
                else:
                    est = manhattan(p, GOAL) * 1.0
                total_est = immediate + est + 0.6 * visited_counts[p] + random.random()*0.6
                scored.append((total_est, p))
            if scored:
                min_score = min(s[0] for s in scored)
                bests = [s[1] for s in scored if abs(s[0] - min_score) < 1e-9]
                nxt = random.choice(bests)

    elif agent_type == "goal":
        # online greedy goal-step
        nxt = choose_goal_step(options) if options else agent_pos

    elif agent_type == "utility":
        # online utility maximization per step
        nxt = choose_utility_step(options) if options else agent_pos

    else:
        nxt = random.choice(options) if options else agent_pos

    if nxt is None:
        nxt = options[0] if options else agent_pos

    # stuck detection / recovery
    if visited_counts[nxt] > 0:
        stuck_counter += 1
    else:
        stuck_counter = 0

    if stuck_counter >= STUCK_THRESHOLD:
        # recovery: try BFS to nearest unvisited cell
        q = deque([(agent_pos, [])])
        seen = {agent_pos}
        found = None
        while q:
            pos, pth = q.popleft()
            if maze[pos[0]][pos[1]] == '.' and visited_counts[pos] == 0 and pos != agent_pos:
                found = pth; break
            for m in MOVES:
                n = (pos[0]+m[0], pos[1]+m[1])
                if valid(n) and n not in seen:
                    seen.add(n); q.append((n, pth+[n]))
        if found:
            # follow that small path
            try:
                nxt = found[0]
            except:
                nxt = agent_pos
            stuck_counter = 0
        else:
            # small random teleport-ish move: pick any never visited cell reachable and do BFS to it
            unvisited = [(r,c) for r in range(ROWS) for c in range(COLS) if maze[r][c]=='.' and visited_counts[(r,c)]==0]
            if unvisited:
                target = random.choice(unvisited)
                # compute path
                q = deque([(agent_pos, [])]); seen = {agent_pos}; found = None
                while q:
                    pos, pth = q.popleft()
                    if pos == target:
                        found = pth; break
                    for m in MOVES:
                        n = (pos[0]+m[0], pos[1]+m[1])
                        if valid(n) and n not in seen:
                            seen.add(n); q.append((n, pth+[n]))
                if found:
                    nxt = found[0] if found else agent_pos
                    stuck_counter = 0
        stuck_counter = max(0, stuck_counter-3)

    # perform move
    last_positions.append(agent_pos)
    agent_pos = nxt
    visited.add(nxt)
    visited_counts[nxt] += 1
    steps += 1
    total_cost += cell_cost(nxt)

    draw()
    info_var.set(f"{agent_type.upper()} running | Steps: {steps} | Cost: {total_cost:.2f}")
    job = root.after(DELAY, step)

# ========== RUNNER ==========
def run_agent(t):
    global agent_type, agent_pos, visited, visited_counts, steps, total_cost, path, job, last_positions, stuck_counter
    if job: root.after_cancel(job)
    agent_type = t
    # generate fresh random map each run
    ok = generate_random_map(obstacle_prob=0.20, tilde_prob=0.07, plus_prob=0.06)
    if not ok:
        print("Warning: failed to generate solvable random map, using template.")
    # reset state
    agent_pos = START
    visited = {START}
    visited_counts = defaultdict(int); visited_counts[START] = 1
    last_positions.clear()
    steps = 0; total_cost = 0.0; path = []; stuck_counter = 0

    draw()
    info_var.set(f"{t.upper()} running... (press the same model button to re-run with a new map)")
    job = root.after(DELAY, step)

# ========== BUTTONS ==========
make_button("Random", lambda: run_agent("random"), "#f59e0b")
make_button("Simple Reflex", lambda: run_agent("reflex"), "#f97316")
make_button("Goal-Based", lambda: run_agent("goal"), "#3b82f6")
make_button("Utility-Based", lambda: run_agent("utility"), "#a78bfa")

# initial map & draw
generate_random_map()
draw()
root.mainloop()
