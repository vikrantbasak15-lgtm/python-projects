import sys
import cv2
import mediapipe as mp
import pyttsx3
import random
from PyQt6.QtWidgets import QApplication, QLabel, QWidget, QVBoxLayout
from PyQt6.QtGui import QImage, QPixmap, QPainter, QColor, QFont
from PyQt6.QtCore import QTimer, Qt

# -----------------------------
# Setup PyQt GUI
# -----------------------------
app = QApplication([])
window = QWidget()
window.setWindowTitle("Ultimate Mini Iron Man HUD GUI")
layout = QVBoxLayout()
window.setLayout(layout)
label = QLabel()
layout.addWidget(label)
window.show()

# -----------------------------
# Setup Webcam & Mediapipe
# -----------------------------
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)   # reduce resolution for performance
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

mp_face = mp.solutions.face_mesh.FaceMesh(max_num_faces=1)
mp_hands = mp.solutions.hands.Hands(max_num_hands=1)
mp_draw = mp.solutions.drawing_utils

# Voice engine
engine = pyttsx3.init()
engine.setProperty('rate', 180)

# Particle data
particles = [(random.randint(0, 640), random.randint(0, 480)) for _ in range(50)]

# Arc reactor parameters
arc_radius = 30
arc_pulse = 0.5
arc_pulse_dir = 1

# -----------------------------
# Update frame function
# -----------------------------
def update_frame():
    global arc_radius, arc_pulse, arc_pulse_dir

    ret, frame = cap.read()
    if not ret:
        return
    frame = cv2.flip(frame,1)
    h, w, c = frame.shape

    # Convert to RGB
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # -----------------------------
    # Face Tracking (target glow)
    # -----------------------------
    face_results = mp_face.process(rgb_frame)
    if face_results.multi_face_landmarks:
        for face in face_results.multi_face_landmarks:
            nose = face.landmark[1]
            fx = int(nose.x * w)
            fy = int(nose.y * h)
            cv2.circle(frame, (fx, fy), 50, (0,255,255), 3)
            cv2.putText(frame,"TARGET LOCK",(fx-50, fy-60), cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,255,255),2)

    # -----------------------------
    # Hand Tracking (menu marker)
    # -----------------------------
    hand_results = mp_hands.process(rgb_frame)
    if hand_results.multi_hand_landmarks:
        for hand in hand_results.multi_hand_landmarks:
            lm = hand.landmark[mp.solutions.hands.HandLandmark.WRIST]
            hx = int(lm.x * w)
            hy = int(lm.y * h)
            cv2.circle(frame,(hx,hy),15,(255,0,255),-1)
            mp_draw.draw_landmarks(frame, hand)

    # -----------------------------
    # HUD overlays
    # -----------------------------
    cv2.rectangle(frame,(5,5),(w-5,h-5),(0,255,255),2)
    cv2.putText(frame,"BATTERY: 95%",(20,30),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,255,0),2)
    cv2.putText(frame,"ALTITUDE: 120m",(20,60),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,255,0),2)
    cv2.putText(frame,"SPEED: 1.2 m/s",(20,90),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,255,0),2)

    # -----------------------------
    # Particles
    # -----------------------------
    for i in range(len(particles)):
        px, py = particles[i]
        cv2.circle(frame,(px,py),2,(0,255,255),-1)
        # simple upward movement
        particles[i] = (px, (py-1)%h)

    # -----------------------------
    # Arc reactor pulse (draw on frame)
    # -----------------------------
    # pulse radius
    arc_radius += arc_pulse_dir
    if arc_radius > 40 or arc_radius < 25:
        arc_pulse_dir *= -1
    center_x, center_y = w//2, h//2
    cv2.circle(frame,(center_x, center_y),arc_radius,(0,140,255),3)

    # -----------------------------
    # Convert to QImage and show
    # -----------------------------
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb_frame.shape
    bytes_per_line = ch * w
    qt_img = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
    label.setPixmap(QPixmap.fromImage(qt_img))

# -----------------------------
# Timer for 30 FPS
# -----------------------------
timer = QTimer()
timer.timeout.connect(update_frame)
timer.start(30)

sys.exit(app.exec())
