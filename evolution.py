# Chicken Evolution Simulator — NextGen (Fixed Version)
# Features: Adapt, Evolve, Eradicate + improved camera + fixed Vec3 bug
# Requirements: pip install ursina numpy

from ursina import *
import numpy as np
import random, time

# ------------------- SETTINGS -------------------
POP_SIZE = 12               # fewer chickens to reduce crowding
FOOD_COUNT = 28
GENERATION_TIME = 25        # seconds per generation
MUTATION_STD = 0.08
WORLD_SIZE = 18
SELECTION_RATIO = 0.4
ENERGY_LOSS = 0.12
REPRODUCTION_THRESHOLD = 3

# Adapt / Evolve / Eradicate settings
ADAPT_STRENGTH = 0.06
EVOLVE_BLEND = 0.18
ERADICATE_THRESHOLD = 0.18
ERADICATE_MUTATION_STD = 0.6
EVENT_MSG_DURATION = 3.5

# -------------------------------------------------
class Chicken(Entity):
    """A stylized chicken that moves, eats, and evolves."""
    def __init__(self, dna=None, generation=1):
        super().__init__(model=None,
                         position=(random.uniform(-WORLD_SIZE/2, WORLD_SIZE/2),
                                   0.25,
                                   random.uniform(-WORLD_SIZE/2, WORLD_SIZE/2)))
        # DNA: [speed, size, vision]
        if dna is None:
            self.dna = np.clip(np.random.normal([2.0, 1.0, 4.0], 0.25), 0.15, None)
        else:
            self.dna = np.array(dna, dtype=float)

        self.generation = generation
        self.energy = 10.0
        self.food_eaten = 0
        self.target = None

        # Derived traits
        self.speed = float(self.dna[0])
        self.size = float(self.dna[1])
        self.vision = float(self.dna[2])

        # Visual parts (body, beak, legs)
        self.body = Entity(parent=self, model='sphere', scale=self.size, color=self.gen_color())
        self.beak = Entity(parent=self, model='cube', color=color.orange,
                           scale=(0.18*self.size, 0.09*self.size, 0.32*self.size),
                           position=(0, 0.09*self.size, 0.36*self.size), rotation_x=22)
        self.legs = [
            Entity(parent=self, model='cube', color=color.rgb(240,190,100),
                   scale=(0.08, 0.18, 0.08), position=(-0.09, -0.32*self.size, 0.06)),
            Entity(parent=self, model='cube', color=color.rgb(240,190,100),
                   scale=(0.08, 0.18, 0.08), position=(0.09, -0.32*self.size, 0.06))
        ]

    def gen_color(self):
        """Pick color by generation and speed."""
        hue = (self.generation * 0.12) % 1.0
        brightness = min(1.0, 0.45 + (self.dna[0] * 0.12))
        return color.color(hue*360, 0.65, brightness)

    def update_traits(self):
        self.speed = float(self.dna[0])
        self.size = float(self.dna[1])
        self.vision = float(self.dna[2])
        self.body.scale = self.size
        self.beak.scale = (0.18*self.size, 0.09*self.size, 0.32*self.size)
        self.beak.y = 0.09*self.size
        self.beak.z = 0.36*self.size
        for i, leg in enumerate(self.legs):
            leg.scale = (0.08, 0.18, 0.08)
            leg.y = -0.32*self.size

    def update(self):
        if not hasattr(self, 'world'):
            return

        if self.energy <= 0:
            destroy(self)
            if self in self.world.chickens:
                self.world.chickens.remove(self)
            return

        # Movement logic
        if not self.target or distance_xz(self, self.target) > self.vision:
            foods_in_range = [f for f in self.world.foods if distance_xz(self, f) < self.vision]
            self.target = random.choice(foods_in_range) if foods_in_range else None

        if self.target:
            direction = (self.target.position - self.position).normalized()
            self.position += direction * time.dt * self.speed
        else:
            self.position += Vec3(random.uniform(-1,1), 0, random.uniform(-1,1)) * (self.speed * 0.28 * time.dt)

        self.x = max(-WORLD_SIZE/2, min(WORLD_SIZE/2, self.x))
        self.z = max(-WORLD_SIZE/2, min(WORLD_SIZE/2, self.z))

        # ✅ FIXED: use scale_y (float) instead of Vec3
        for f in list(self.world.foods):
            if distance_xz(self, f) < (0.48 + self.body.scale_y * 0.18):
                self.eat(f)

        cost = ENERGY_LOSS * time.dt * (1 + self.speed*0.1 + (self.size-1.0)*0.08)
        self.energy -= max(0.0, cost)

    def eat(self, food):
        destroy(food)
        if food in self.world.foods:
            self.world.foods.remove(food)
        self.energy += 2.2
        self.food_eaten += 1
        prev = self.body.color
        self.body.color = color.lime
        invoke(setattr, self.body, 'color', prev, delay=0.25)

        if self.food_eaten >= REPRODUCTION_THRESHOLD:
            self.reproduce()
            self.food_eaten = 0

    def reproduce(self):
        child_dna = self.dna + np.random.normal(0, MUTATION_STD, 3)
        child_gen = self.generation + 1
        child = Chicken(dna=child_dna, generation=child_gen)
        child.world = self.world
        child.position = self.position + Vec3(random.uniform(-0.9,0.9), 0, random.uniform(-0.9,0.9))
        child.update_traits()
        self.world.chickens.append(child)
        self.energy -= 2.2


# Helper for distance
def distance_xz(a, b):
    return ((a.x - b.x)**2 + (a.z - b.z)**2)**0.5


# ------------------- WORLD -------------------
class World(Entity):
    def __init__(self):
        super().__init__()
        self.chickens = []
        self.foods = []
        self.gen = 1
        self.generation_start = time.time()

        # Ground, light, camera
        self.ground = Entity(model='plane', scale=(WORLD_SIZE,1,WORLD_SIZE),
                             texture='white_cube', texture_scale=(WORLD_SIZE, WORLD_SIZE),
                             color=color.rgb(120,200,120))
        DirectionalLight(y=2, rotation=(50, -30, 0))
        AmbientLight(color=color.rgba(120,120,120,0.6))
        camera.position = (0, 26, -34)
        camera.rotation_x = 34

        # HUD
        self.hud = Text('', position=(-0.82, 0.42), scale=1.1, color=color.white)
        self.event_text = Text('', position=(0, 0.45), origin=(0,0), scale=1.1, color=color.yellow)
        self.paused = False

        self.spawn_generation()

    def spawn_food(self, count=1):
        for _ in range(count):
            f = Entity(model='cube', color=color.yellow, scale=0.32,
                       position=(random.uniform(-WORLD_SIZE/2, WORLD_SIZE/2),
                                 0.15,
                                 random.uniform(-WORLD_SIZE/2, WORLD_SIZE/2)))
            self.foods.append(f)

    def spawn_generation(self, survivors=None):
        for c in list(self.chickens): destroy(c)
        for f in list(self.foods): destroy(f)
        self.chickens.clear(); self.foods.clear()

        if survivors and len(survivors) > 0:
            food_density = len(survivors) / max(1, FOOD_COUNT)
            best_dna = np.mean([c.dna for c in survivors], axis=0)
            while len(self.chickens) < POP_SIZE:
                parent = random.choice(survivors)
                child_dna = parent.dna + np.random.normal(0, MUTATION_STD, 3)
                child_dna = child_dna * (1.0 - EVOLVE_BLEND) + best_dna * EVOLVE_BLEND
                if len(self.foods) < FOOD_COUNT * 0.7:
                    child_dna[0] += ADAPT_STRENGTH
                    child_dna[2] += ADAPT_STRENGTH * 1.5
                else:
                    child_dna[1] += ADAPT_STRENGTH * 0.9
                child_dna = np.clip(child_dna, 0.12, None)
                new = Chicken(dna=child_dna, generation=self.gen)
                new.world = self
                new.update_traits()
                self.chickens.append(new)
        else:
            for _ in range(POP_SIZE):
                c = Chicken(generation=self.gen)
                c.world = self
                c.update_traits()
                self.chickens.append(c)

        self.spawn_food(FOOD_COUNT)
        self.generation_start = time.time()
        self.show_event(f"Generation {self.gen} started")

    def evaluate_and_transition(self):
        ranked = sorted(self.chickens, key=lambda c: c.food_eaten, reverse=True)
        survivors = ranked[:max(1, int(len(ranked) * SELECTION_RATIO))]
        survivors_fraction = len(survivors) / max(1, POP_SIZE)

        if survivors_fraction < ERADICATE_THRESHOLD:
            self.show_event("💀 Eradication Event! Repopulating...", color=color.red, duration=4)
            top = survivors[0] if survivors else None
            new_survivors = []
            if top:
                seed_dna = top.dna
                new_survivors.append(top)
                for _ in range(max(1, POP_SIZE//2)):
                    dna = seed_dna + np.random.normal(0, ERADICATE_MUTATION_STD, 3)
                    dna = np.clip(dna, 0.12, None)
                    c = Chicken(dna=dna, generation=self.gen)
                    c.world = self
                    c.update_traits()
                    new_survivors.append(c)
            self.gen += 1
            self.spawn_generation(survivors=new_survivors)
            return

        self.show_event(f"🧬 Generation {self.gen} evolving...", duration=2.8)
        self.gen += 1
        self.spawn_generation(survivors=survivors)

    def show_event(self, text, duration=EVENT_MSG_DURATION, color=color.yellow):
        self.event_text.text = text
        self.event_text.color = color
        invoke(setattr, self.event_text, 'text', '', delay=duration)

    def update(self):
        if self.paused:
            return

        if len(self.foods) < FOOD_COUNT:
            self.spawn_food(1)

        if time.time() - self.generation_start > GENERATION_TIME:
            self.evaluate_and_transition()

        if self.chickens:
            sp = float(np.mean([c.dna[0] for c in self.chickens]))
            sz = float(np.mean([c.dna[1] for c in self.chickens]))
            vi = float(np.mean([c.dna[2] for c in self.chickens]))
            self.hud.text = f"Gen {self.gen} | Pop: {len(self.chickens)} | Speed:{sp:.2f} Size:{sz:.2f} Vision:{vi:.2f}"


# ------------------- MAIN APP -------------------
app = Ursina()
window.title = "Chicken Evolution Simulator — NextGen (Fixed)"
window.borderless = False
window.fps_counter.enabled = False
window.exit_button.enabled = True

world = World()

def input(key):
    if key == 'space':
        world.paused = not world.paused
        world.show_event("Paused" if world.paused else "Resumed", color=color.azure)
    if key == 'r':
        world.show_event("Resetting simulation...", color=color.orange)
        world.gen = 1
        world.spawn_generation()
    if key == 'escape':
        application.quit()

print("""
Chicken Evolution Simulator — NextGen (Fixed)
Controls:
  Space = Pause/Resume
  R     = Reset
  Esc   = Quit
""")

app.run()
