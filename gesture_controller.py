import cv2
import mediapipe as mp
import pyautogui
import numpy as np

# Disable pyautogui fail-safe (optional)
pyautogui.FAILSAFE = False

# Initialize MediaPipe
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

# Screen size
screen_w, screen_h = pyautogui.size()

# Start webcam
cap = cv2.VideoCapture(0)

smooth_x, smooth_y = 0, 0
smooth_factor = 0.2

while True:
    success, frame = cap.read()
    if not success:
        break

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)

    if result.multi_hand_landmarks:
        for hand_landmarks in result.multi_hand_landmarks:
            mp_draw.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS
            )

            # Index finger tip
            index_tip = hand_landmarks.landmark[8]
            x = int(index_tip.x * w)
            y = int(index_tip.y * h)

            cv2.circle(frame, (x, y), 10, (0, 255, 255), -1)

            # Convert to screen coordinates
            target_x = int(index_tip.x * screen_w)
            target_y = int(index_tip.y * screen_h)

            # Smooth movement
            smooth_x += (target_x - smooth_x) * smooth_factor
            smooth_y += (target_y - smooth_y) * smooth_factor

            pyautogui.moveTo(int(smooth_x), int(smooth_y))

            # Click when thumb and index are close
            thumb_tip = hand_landmarks.landmark[4]

            distance = np.hypot(
                (thumb_tip.x - index_tip.x),
                (thumb_tip.y - index_tip.y)
            )

            if distance < 0.03:
                pyautogui.click()
                cv2.putText(frame, "CLICK", (20, 50),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            1, (0, 0, 255), 3)

    cv2.imshow("MediaPipe Air Mouse", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
