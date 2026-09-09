import cv2
import time
from datetime import datetime

# Log file name
log_file = "cheating_log.txt"

# Start webcam
cap = cv2.VideoCapture(0)

# Try to read the first frame for reference
ret, frame1 = cap.read()
ret, frame2 = cap.read()

print("Cheating Detector Started (Mock Project)")
print("Press 'q' to quit.\n")

def log_event(message):
    with open(log_file, "a") as file:
        file.write(f"{datetime.now()} - {message}\n")

while cap.isOpened():
    diff = cv2.absdiff(frame1, frame2)
    gray = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)

    _, thresh = cv2.threshold(blur, 20, 255, cv2.THRESH_BINARY)
    dilated = cv2.dilate(thresh, None, iterations=3)
    contours, _ = cv2.findContours(dilated, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

    movement_detected = False

    for contour in contours:
        if cv2.contourArea(contour) < 20000:
            continue

        movement_detected = True
        (x, y, w, h) = cv2.boundingRect(contour)
        cv2.rectangle(frame1, (x, y), (x + w, y + h), (0, 0, 255), 2)
        cv2.putText(frame1, "Suspicious Movement!", (10, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

    cv2.imshow("Cheating Detector (Mock)", frame1)

    if movement_detected:
        log_event("Suspicious Activity Detected")

    frame1 = frame2
    ret, frame2 = cap.read()

    if not ret:
        break

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()

print("\nProgram Ended.")
print(f"Logs saved in: {log_file}")
