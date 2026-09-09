import cv2
import mediapipe as mp
import numpy as np
import random
from collections import deque

# -----------------------------
# Webcam setup
# -----------------------------
cap = cv2.VideoCapture(0)
cap.set(3, 640)
cap.set(4, 480)
h, w = 480, 640

# -----------------------------
# Mediapipe hand tracking
# -----------------------------
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1)
mp_draw = mp.solutions.drawing_utils

# -----------------------------
# Game objects
# -----------------------------
objects = [{'x': random.randint(50,w-50), 
            'y': random.randint(50,h-50), 
            'dx': random.choice([-3,3]), 
            'dy': random.choice([-3,3]),
            'radius':10,
            'color':(0,255,255),
            'warp':0} for _ in range(10)]

# Portals
portals = []  # list of dicts {'x','y','radius','color','pulse'}

# Score
score = 0

# -----------------------------
# Hand smoothing
# -----------------------------
smooth_window = 5
index_buffer = deque(maxlen=smooth_window)
wrist_buffer = deque(maxlen=smooth_window)

# Pinch detection
prev_distance = None

# Telekinesis parameters
telekinesis_range = 100
telekinesis_strength = 0.2

# -----------------------------
# Helper: draw portal particles
# -----------------------------
def draw_portal_particles(frame, x, y, radius, color):
    for i in range(15):
        angle = np.random.rand()*2*np.pi
        r = radius + np.random.randint(5,20)
        px = int(x + r*np.cos(angle))
        py = int(y + r*np.sin(angle))
        cv2.circle(frame,(px,py),2,color,-1)

# -----------------------------
# Main loop
# -----------------------------
while True:
    ret, frame = cap.read()
    if not ret:
        break
    frame = cv2.flip(frame,1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    result = hands.process(rgb)

    # -----------------------------
    # Hand tracking
    # -----------------------------
    shoot_portal = False
    pull_active = False
    if result.multi_hand_landmarks:
        hand = result.multi_hand_landmarks[0]
        mp_draw.draw_landmarks(frame, hand)

        wrist = hand.landmark[mp_hands.HandLandmark.WRIST]
        index_tip = hand.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
        thumb_tip = hand.landmark[mp_hands.HandLandmark.THUMB_TIP]

        wx, wy = int(wrist.x*w), int(wrist.y*h)
        ix, iy = int(index_tip.x*w), int(index_tip.y*h)
        tx, ty = int(thumb_tip.x*w), int(thumb_tip.y*h)

        # Smooth positions
        wrist_buffer.append((wx,wy))
        index_buffer.append((ix,iy))
        smooth_wx = int(np.mean([p[0] for p in wrist_buffer]))
        smooth_wy = int(np.mean([p[1] for p in wrist_buffer]))
        smooth_ix = int(np.mean([p[0] for p in index_buffer]))
        smooth_iy = int(np.mean([p[1] for p in index_buffer]))

        # Pinch detection
        distance = np.hypot(ix-tx, iy-ty)
        if prev_distance is None:
            prev_distance = distance

        # Pinch to spawn portal
        if distance < 40 and (prev_distance - distance) > 5 and len(portals)<4:
            shoot_portal = True

        # Fist detection (index + thumb closed) for telekinesis pull
        if distance < 50:
            pull_active = True

        prev_distance = distance

    # -----------------------------
    # Create portal
    # -----------------------------
    if shoot_portal:
        color = (random.randint(150,255),0,random.randint(150,255))
        portals.append({'x':smooth_ix,'y':smooth_iy,'radius':30,'color':color,'pulse':0})

    # -----------------------------
    # Draw portals
    # -----------------------------
    for p in portals:
        # Pulse effect
        p['pulse'] += 0.2
        r = int(p['radius'] + 5*np.sin(p['pulse']))
        cv2.circle(frame,(p['x'],p['y']),r,p['color'],3)
        draw_portal_particles(frame,p['x'],p['y'],r,p['color'])

    # -----------------------------
    # Move objects
    # -----------------------------
    for obj in objects:
        # Normal movement
        obj['x'] += obj['dx']
        obj['y'] += obj['dy']

        # Bounce walls
        if obj['x'] < 10 or obj['x'] > w-10:
            obj['dx'] *= -1
        if obj['y'] < 10 or obj['y'] > h-10:
            obj['dy'] *= -1

        # -----------------------------
        # Telekinesis pull
        # -----------------------------
        if pull_active:
            dist = np.hypot(obj['x']-smooth_ix, obj['y']-smooth_iy)
            if dist < telekinesis_range:
                obj['dx'] += (smooth_ix - obj['x'])*telekinesis_strength
                obj['dy'] += (smooth_iy - obj['y'])*telekinesis_strength

        # -----------------------------
        # Teleport through portals
        # -----------------------------
        for i, p in enumerate(portals):
            if np.hypot(obj['x']-p['x'], obj['y']-p['y']) < p['radius']:
                # Choose random other portal
                if len(portals)>1:
                    other = random.choice([pl for j,pl in enumerate(portals) if j!=i])
                    obj['x'] = other['x'] + random.randint(-10,10)
                    obj['y'] = other['y'] + random.randint(-10,10)
                    score += 1
                    obj['warp'] = 5  # trigger warp effect

        # -----------------------------
        # Draw object
        # -----------------------------
        draw_radius = obj['radius'] + int(obj['warp'])
        cv2.circle(frame,(int(obj['x']),int(obj['y'])),draw_radius,obj['color'],-1)
        if obj['warp']>0:
            obj['warp'] -= 0.3

    # -----------------------------
    # Display score
    # -----------------------------
    cv2.putText(frame,f"Score: {score}",(10,30),cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,255),2)

    # -----------------------------
    # Show frame
    # -----------------------------
    cv2.imshow("Teleportation Simulator", frame)
    key = cv2.waitKey(1)
    if key & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
