# =======================================================
#  3D Maze Explorer — Camera-Controlled Version
#  by Vikrant Basak + GPT-5
# =======================================================

from ursina import *
import random

app = Ursina()

window.title = "3D Maze Explorer"
window.color = color.black

# ---------- Settings ----------
maze_size = 21       # Number of cells per side (odd number recommended)
cell_size = 2
walls = []
visited = set()
goal = None
floor = None

# ---------- Maze Generation ----------
def generate_maze():
    global walls, visited, goal, floor

    # Clear old maze
    for w in walls:
        destroy(w)
    walls.clear()
    visited.clear()
    if goal:
        destroy(goal)
    if floor:
        destroy(floor)

    # Create empty grid
    maze = [[1 for _ in range(maze_size)] for _ in range(maze_size)]

    def neighbors(x, y):
        dirs = [(2,0), (-2,0), (0,2), (0,-2)]
        random.shuffle(dirs)
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if 0 <= nx < maze_size and 0 <= ny < maze_size:
                yield nx, ny, dx, dy

    def carve(x, y):
        maze[y][x] = 0
        visited.add((x, y))
        for nx, ny, dx, dy in neighbors(x, y):
            if (nx, ny) not in visited:
                maze[y + dy//2][x + dx//2] = 0
                carve(nx, ny)

    # Carve starting from top-left corner
    carve(0, 0)

    offset = (maze_size // 2) * cell_size

    # Floor plane
    floor = Entity(model='plane', color=color.dark_gray, scale=(maze_size * cell_size, 1, maze_size * cell_size), y=-cell_size/2)

    # Create walls
    for y in range(maze_size):
        for x in range(maze_size):
            if maze[y][x] == 1:
                wall = Entity(
                    model='cube',
                    color=color.gray,
                    scale=(cell_size, cell_size, cell_size),
                    position=(x*cell_size - offset, 0, y*cell_size - offset)
                )
                walls.append(wall)

    # Place goal cube at far end
    goal = Entity(
        model='cube',
        color=color.lime,
        scale=cell_size * 0.7,
        position=(offset - cell_size, cell_size/2, offset - cell_size)
    )

    print("✅ New Maze Generated! Find the green cube by moving the camera.")

# ---------- Camera Control ----------
move_speed = 8
rotation_speed = 80
vertical_speed = 4

def update():
    # Move camera using WASD + Space + Shift
    move = Vec3(
        (held_keys['d'] - held_keys['a']) * move_speed * time.dt,
        (held_keys['space'] - held_keys['shift']) * vertical_speed * time.dt,
        (held_keys['s'] - held_keys['w']) * move_speed * time.dt
    )

    camera.position += camera.forward * move.z
    camera.position += camera.right * move.x
    camera.position += Vec3(0, move.y, 0)

    # Rotate camera with arrow keys
    if held_keys['left arrow']:
        camera.rotation_y += rotation_speed * time.dt
    if held_keys['right arrow']:
        camera.rotation_y -= rotation_speed * time.dt
    if held_keys['up arrow']:
        camera.rotation_x += rotation_speed * time.dt
    if held_keys['down arrow']:
        camera.rotation_x -= rotation_speed * time.dt

# ---------- Input ----------
def input(key):
    if key == 'g':
        generate_maze()

# ---------- Setup ----------
generate_maze()

camera.position = (0, 8, -20)
camera.rotation_x = 15

Text(
    "3D Maze Explorer\nWASD = Move | Arrows = Look | Space/Shift = Up/Down | G = New Maze\nFind the GREEN cube!",
    color=color.white,
    scale=1.1,
    position=(0, .45),
    origin=(0, 0)
)

app.run()
