# 🚁 Virtual Drone Simulator (By Vikrant Basak)
# Requires: pip install ursina

from ursina import *
import random

app = Ursina()

# === Environment ===
window.title = "🛸 Virtual Drone Simulator"
window.borderless = False
window.fullscreen = False
window.exit_button.visible = True
window.color = color.rgb(60, 70, 80)

sky = Sky()
ground = Entity(model='plane', scale=100, texture='white_cube', texture_scale=(50,50), color=color.rgb(50,120,50), collider='box')

# === Drone Setup ===
drone = Entity(model='cube', color=color.azure, scale=(1,0.3,1), position=(0,2,0), collider='box')

# Drone rotors
rotors = []
for i in [(0.5,0,0.5), (-0.5,0,0.5), (0.5,0,-0.5), (-0.5,0,-0.5)]:
    rotor = Entity(parent=drone, model='circle', color=color.black, position=i, scale=0.25)
    rotors.append(rotor)

# Camera follow
camera.parent = drone
camera.position = (0, 4, -12)
camera.rotation_x = 10

speed = 5
ascend_speed = 3
rotation_speed = 70

# === Obstacle Course ===
obstacles = []
for _ in range(15):
    box = Entity(model='cube', color=color.red, scale=(random.uniform(1,3), random.uniform(1,4), random.uniform(1,3)),
                 position=(random.uniform(-20,20), random.uniform(1,5), random.uniform(-20,20)), collider='box')
    obstacles.append(box)

# === Drone Control Logic ===
def update():
    # Rotor spin animation
    for rotor in rotors:
        rotor.rotation_y += 500 * time.dt

    # Movement
    move = Vec3(0, 0, 0)
    if held_keys['w']:
        move.z -= speed * time.dt
    if held_keys['s']:
        move.z += speed * time.dt
    if held_keys['a']:
        move.x -= speed * time.dt
    if held_keys['d']:
        move.x += speed * time.dt
    if held_keys['q']:
        drone.y += ascend_speed * time.dt
    if held_keys['e']:
        drone.y -= ascend_speed * time.dt

    # Rotation
    if held_keys['j']:
        drone.rotation_y += rotation_speed * time.dt
    if held_keys['l']:
        drone.rotation_y -= rotation_speed * time.dt

    # Move drone
    drone.position += drone.forward * move.z + drone.right * move.x

    # Keep above ground
    if drone.y < 1:
        drone.y = 1

    # Collision detection
    for obs in obstacles:
        if drone.intersects(obs).hit:
            drone.color = color.yellow
            Audio('assets/error.wav') if hasattr(Audio, '__call__') else None
            invoke(reset_drone, delay=1)
            break
    else:
        drone.color = color.azure

def reset_drone():
    drone.position = (0, 2, 0)
    drone.rotation = (0, 0, 0)

# === On-screen Info ===
Text("W/S/A/D = Move | Q/E = Up/Down | J/L = Rotate", position=(-0.6, 0.45), color=color.white, scale=1.2)
Text("Drone Simulator by Vikrant Basak", position=(-0.4, 0.4), color=color.cyan, scale=1)

app.run()
