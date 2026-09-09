# microworld.py
# MicroWorld — a tiny life simulation
# Single-file tkinter app. No external libraries required.

import tkinter as tk
from tkinter import ttk
import random
import math
import time

# ---------- Config ----------
CANVAS_W = 900
CANVAS_H = 600

INITIAL_AGENTS = 12
INITIAL_FOOD = 40

AGENT_RADIUS = 6
FOOD_RADIUS = 4

MAX_SPEED = 2.0
ENERGY_LOSS_PER_TICK = 0.12
ENERGY_FROM_FOOD = 8.0
FOOD_SPAWN_INTERVAL_MS = 1200  # will be multiplied by slider
REPRO_ENERGY = 30.0
INITIAL_AGENT_ENERGY = 15.0
MIN_ENERGY_FOR_MOVE = 0.1

UPDATE_INTERVAL_MS = 60  # base update interval (will be scaled by speed slider)

# Colors
BG = "#061221"
AGENT_COLORS = ["#7FFFD4", "#FFD700", "#FF6B6B", "#A0E7E5", "#B388EB"]
FOOD_COLOR = "#90EE90"
HUD_BG = "#07202a"
HUD_FG = "#cfeef6"

# ---------- Utils ----------
def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

def clamp(v, a, b):
    return max(a, min(b, v))

# ---------- Entities ----------
class Food:
    def __init__(self, x, y, canvas):
        self.x = x
        self.y = y
        self.canvas = canvas
        self.id = canvas.create_oval(
            x - FOOD_RADIUS, y - FOOD_RADIUS, x + FOOD_RADIUS, y + FOOD_RADIUS,
            fill=FOOD_COLOR, outline=""
        )

    def remove(self):
        self.canvas.delete(self.id)

class Agent:
    def __init__(self, x, y, canvas, color=None, energy=INITIAL_AGENT_ENERGY):
        self.x = x
        self.y = y
        self.vx = random.uniform(-1, 1)
        self.vy = random.uniform(-1, 1)
        self.vx *= 0.7; self.vy *= 0.7
        self.canvas = canvas
        self.color = color if color else random.choice(AGENT_COLORS)
        self.energy = energy
        self.alive = True
        self.id = canvas.create_oval(
            self.x - AGENT_RADIUS, self.y - AGENT_RADIUS, self.x + AGENT_RADIUS, self.y + AGENT_RADIUS,
            fill=self.color, outline=""
        )
        # tiny "eye" to show heading
        self.eye = canvas.create_oval(0, 0, 0, 0, fill="#000000", outline="")

    def step(self, foods, width, height, dt, speed_scale):
        if not self.alive:
            return None
        # energy loss
        self.energy -= ENERGY_LOSS_PER_TICK * dt * speed_scale
        if self.energy <= 0:
            self.die()
            return None

        # simple behavior: seek nearest food if within some range, else wander
        nearest = None
        nearest_d = float('inf')
        for f in foods:
            d = dist((self.x, self.y), (f.x, f.y))
            if d < nearest_d:
                nearest = f
                nearest_d = d

        steer_x = 0
        steer_y = 0

        if nearest and nearest_d < 150:
            # steer towards food
            steer_x = (nearest.x - self.x)
            steer_y = (nearest.y - self.y)
        else:
            # wander: small random turns
            steer_x = random.uniform(-0.6, 0.6)
            steer_y = random.uniform(-0.6, 0.6)

        # apply steering
        self.vx += steer_x * 0.05 * dt
        self.vy += steer_y * 0.05 * dt

        # limit speed
        speed = math.hypot(self.vx, self.vy)
        max_s = MAX_SPEED * (0.6 + speed_scale * 1.2)  # speed scale factor
        if speed > max_s:
            self.vx = (self.vx / speed) * max_s
            self.vy = (self.vy / speed) * max_s

        # move
        self.x += self.vx * dt * (0.7 + speed_scale)
        self.y += self.vy * dt * (0.7 + speed_scale)

        # keep inside bounds
        margin = AGENT_RADIUS + 2
        self.x = clamp(self.x, margin, width - margin)
        self.y = clamp(self.y, margin, height - margin)
        if self.x <= margin: self.vx *= -0.6
        if self.x >= width - margin: self.vx *= -0.6
        if self.y <= margin: self.vy *= -0.6
        if self.y >= height - margin: self.vy *= -0.6

        # eat if touching food
        eaten = None
        for f in foods[:]:  # Use a copy to avoid modifying list during iteration
            if dist((self.x, self.y), (f.x, f.y)) < (AGENT_RADIUS + FOOD_RADIUS + 2):
                eaten = f
                break
        if eaten:
            eaten.remove()
            foods.remove(eaten)
            self.energy += ENERGY_FROM_FOOD

        # update canvas position
        self.canvas.coords(self.id,
                           self.x - AGENT_RADIUS, self.y - AGENT_RADIUS,
                           self.x + AGENT_RADIUS, self.y + AGENT_RADIUS)
        # draw small eye indicating heading direction
        heading = math.atan2(self.vy, self.vx) if (abs(self.vx) + abs(self.vy)) > 1e-6 else 0
        ex = self.x + math.cos(heading) * (AGENT_RADIUS / 2)
        ey = self.y + math.sin(heading) * (AGENT_RADIUS / 2)
        self.canvas.coords(self.eye, ex - 1.5, ey - 1.5, ex + 1.5, ey + 1.5)
        # tint by energy (low energy -> darker)
        e_norm = clamp(self.energy / (REPRO_ENERGY * 1.0), 0, 1)
        try:
            r = int(self.color[1:3], 16)
            g = int(self.color[3:5], 16)
            b = int(self.color[5:7], 16)
            r = int(r * (0.4 + 0.6 * e_norm))
            g = int(g * (0.4 + 0.6 * e_norm))
            b = int(b * (0.4 + 0.6 * e_norm))
            fill = f"#{r:02x}{g:02x}{b:02x}"
            self.canvas.itemconfig(self.id, fill=fill)
        except (ValueError, IndexError):
            pass  # Handle invalid color format gracefully

        # reproduction condition
        if self.energy >= REPRO_ENERGY:
            child = self.reproduce()
            return child

        return None

    def reproduce(self):
        child_energy = self.energy / 2.0
        self.energy = child_energy
        angle = random.uniform(0, math.pi * 2)
        dx = math.cos(angle) * (AGENT_RADIUS * 3)
        dy = math.sin(angle) * (AGENT_RADIUS * 3)
        child = Agent(clamp(self.x + dx, AGENT_RADIUS + 2, CANVAS_W - AGENT_RADIUS - 2),
                      clamp(self.y + dy, AGENT_RADIUS + 2, CANVAS_H - AGENT_RADIUS - 2),
                      self.canvas, color=random.choice(AGENT_COLORS), energy=child_energy)
        return child

    def die(self):
        self.alive = False
        self.canvas.delete(self.id)
        self.canvas.delete(self.eye)

# ---------- Simulation Manager ----------
class MicroWorld:
    def __init__(self, root):
        self.root = root
        self.root.title("MicroWorld — Life Simulation")
        self.root.config(bg=BG)
        # top frame
        top = tk.Frame(root, bg=HUD_BG)
        top.pack(fill=tk.X, padx=6, pady=6)
        title = tk.Label(top, text="🌱 MicroWorld", bg=HUD_BG, fg=HUD_FG, font=("Consolas", 16, "bold"))
        title.pack(side=tk.LEFT, padx=8)

        # control buttons
        ctrl = tk.Frame(top, bg=HUD_BG)
        ctrl.pack(side=tk.RIGHT, padx=8)
        self.btn_start = tk.Button(ctrl, text="Start", command=self.start, bg="#48c774", fg="#012", width=8)
        self.btn_start.pack(side=tk.LEFT, padx=4)
        self.btn_pause = tk.Button(ctrl, text="Pause", command=self.pause, bg="#ffcf6e", fg="#012", width=8)
        self.btn_pause.pack(side=tk.LEFT, padx=4)
        self.btn_reset = tk.Button(ctrl, text="Reset", command=self.reset, bg="#ff6b6b", fg="#012", width=8)
        self.btn_reset.pack(side=tk.LEFT, padx=4)

        # canvas + sidebar
        main = tk.Frame(root, bg=BG)
        main.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))

        self.canvas = tk.Canvas(main, width=CANVAS_W, height=CANVAS_H, bg=BG, highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, padx=(6, 4), pady=6)

        side = tk.Frame(main, width=260, bg=HUD_BG)
        side.pack(side=tk.LEFT, fill=tk.Y, padx=(4, 6), pady=6)
        side.pack_propagate(False)

        # side controls
        tk.Label(side, text="Controls", bg=HUD_BG, fg=HUD_FG, font=("Consolas", 13, "bold")).pack(pady=(8, 6))
        tk.Button(side, text="Add 10 Food", command=lambda: self.add_food(10)).pack(fill=tk.X, padx=12, pady=4)
        tk.Button(side, text="Add Agent", command=self.spawn_agent).pack(fill=tk.X, padx=12, pady=4)

        # speed slider
        tk.Label(side, text="Simulation Speed", bg=HUD_BG, fg=HUD_FG).pack(padx=12, pady=(8, 0), anchor="w")
        self.speed_var = tk.DoubleVar(value=1.0)
        self.speed_slider = ttk.Scale(side, from_=0.2, to=3.0, variable=self.speed_var, orient=tk.HORIZONTAL)
        self.speed_slider.pack(fill=tk.X, padx=12)

        # food spawn rate slider
        tk.Label(side, text="Food Spawn Rate", bg=HUD_BG, fg=HUD_FG).pack(padx=12, pady=(8, 0), anchor="w")
        self.food_rate_var = tk.DoubleVar(value=1.0)
        self.food_slider = ttk.Scale(side, from_=0.2, to=3.0, variable=self.food_rate_var, orient=tk.HORIZONTAL)
        self.food_slider.pack(fill=tk.X, padx=12)

        # stats box
        tk.Label(side, text="Stats", bg=HUD_BG, fg=HUD_FG, font=("Consolas", 13, "bold")).pack(pady=(12, 6))
        self.stat_pop = tk.Label(side, text="Population: 0", bg=HUD_BG, fg=HUD_FG, anchor="w")
        self.stat_pop.pack(fill=tk.X, padx=12, pady=2)
        self.stat_food = tk.Label(side, text="Food: 0", bg=HUD_BG, fg=HUD_FG, anchor="w")
        self.stat_food.pack(fill=tk.X, padx=12, pady=2)
        self.stat_avg = tk.Label(side, text="Avg Energy: 0", bg=HUD_BG, fg=HUD_FG, anchor="w")
        self.stat_avg.pack(fill=tk.X, padx=12, pady=2)

        # footer
        tk.Label(side, text="Tip: Add agents & food, then press Start", bg=HUD_BG, fg="#8fd3d9", wraplength=220).pack(side=tk.BOTTOM, pady=8)

        # world state
        self.agents = []
        self.foods = []
        self.running = False
        self.last_update_time = time.time()
        self.food_spawn_acc = 0.0

        # init
        self.reset(initial=True)

    # ---------- world ops ----------
    def reset(self, initial=False):
        self.canvas.delete("all")
        for a in self.agents:
            a.die()
        for f in self.foods:
            f.remove()
        self.agents.clear()
        self.foods.clear()
        if initial:
            for _ in range(INITIAL_FOOD):
                self.add_food(1, random_place=True)
            for _ in range(INITIAL_AGENTS):
                self.add_agent_random()
        self.update_stats_labels()

    def start(self):
        if not self.running:
            self.running = True
            self.last_update_time = time.time()
            self._loop()

    def pause(self):
        self.running = False

    def add_food(self, count=1, random_place=False):
        for _ in range(count):
            x = random.uniform(10, CANVAS_W - 10) if random_place else random.uniform(30, CANVAS_W - 30)
            y = random.uniform(10, CANVAS_H - 10) if random_place else random.uniform(30, CANVAS_H - 30)
            f = Food(x, y, self.canvas)
            self.foods.append(f)
        self.update_stats_labels()

    def add_agent_random(self):
        x = random.uniform(30, CANVAS_W - 30)
        y = random.uniform(30, CANVAS_H - 30)
        a = Agent(x, y, self.canvas, color=random.choice(AGENT_COLORS), energy=INITIAL_AGENT_ENERGY)
        self.agents.append(a)
        self.update_stats_labels()

    def spawn_agent(self):
        self.add_agent_random()

    # ---------- main loop ----------
    def _loop(self):
        if not self.running:
            return
        now = time.time()
        dt = now - self.last_update_time  # Use actual time difference
        self.last_update_time = now
        speed_scale = self.speed_var.get()
        # update agents
        new_agents = []
        for agent in list(self.agents):
            if not agent.alive:
                self.agents.remove(agent)
                continue
            child = agent.step(self.foods, CANVAS_W, CANVAS_H, dt, speed_scale)
            if child:
                new_agents.append(child)
        self.agents.extend(new_agents)

        # food spawn logic (accumulate)
        rate = self.food_rate_var.get()
        self.food_spawn_acc += rate * (dt / 60.0)
        while self.food_spawn_acc > (FOOD_SPAWN_INTERVAL_MS / 1000.0):
            self.add_food(1, random_place=True)
            self.food_spawn_acc -= (FOOD_SPAWN_INTERVAL_MS / 1000.0)

        # update stats
        self.update_stats_labels()

        # schedule next tick
        interval = int(UPDATE_INTERVAL_MS / clamp(speed_scale, 0.2, 3.0))
        self.root.after(interval, self._loop)

    # ---------- stats ----------
    def update_stats_labels(self):
        pop = len(self.agents)
        food = len(self.foods)
        avg_e = sum(a.energy for a in self.agents) / pop if pop > 0 else 0
        self.stat_pop.config(text=f"Population: {pop}")
        self.stat_food.config(text=f"Food: {food}")
        self.stat_avg.config(text=f"Avg Energy: {avg_e:.1f}")

# ---------- Run ----------
if __name__ == "__main__":
    root = tk.Tk()
    app = MicroWorld(root)
    root.mainloop()