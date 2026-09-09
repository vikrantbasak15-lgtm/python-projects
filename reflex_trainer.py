# reflex_trainer.py
# 🎮 Reflex Trainer Game
# Author: Vikrant Basak
# Description: Tests your reaction speed using colors + timing

import tkinter as tk
import random
import time

# ------------------------------
# Variables
# ------------------------------
waiting_for_click = False
start_time = 0
scores = []

# ------------------------------
# Functions
# ------------------------------
def start_game():
    """Starts countdown and prepares next color change."""
    info_label.config(text="Get ready...", fg="white")
    start_button.config(state="disabled")
    root.after(random.randint(2000, 5000), show_color)

def show_color():
    """Shows green color, waits for player to click."""
    global waiting_for_click, start_time
    waiting_for_click = True
    canvas.config(bg="green")
    info_label.config(text="CLICK NOW!", fg="yellow")
    start_time = time.time()

def record_click(event=None):
    """Measures reaction time when player clicks."""
    global waiting_for_click, scores
    if waiting_for_click:
        waiting_for_click = False
        reaction_time = (time.time() - start_time) * 1000  # in ms
        scores.append(reaction_time)
        avg = sum(scores) / len(scores)
        info_label.config(
            text=f"⏱️ Reaction: {reaction_time:.0f} ms | Avg: {avg:.0f} ms",
            fg="white"
        )
        canvas.config(bg="red")
        start_button.config(state="normal", text="Try Again")
    else:
        info_label.config(text="Too early! Wait for green.", fg="orange")

def reset_scores():
    """Clears all previous attempts."""
    global scores
    scores = []
    info_label.config(text="Scores cleared! Click Start.", fg="white")

# ------------------------------
# GUI Setup
# ------------------------------
root = tk.Tk()
root.title("⚡ Reflex Trainer Game")
root.geometry("400x400")
root.config(bg="#1e1e1e")

info_label = tk.Label(
    root, text="Click Start to begin.", font=("Segoe UI", 14), bg="#1e1e1e", fg="white"
)
info_label.pack(pady=20)

canvas = tk.Canvas(root, width=300, height=200, bg="gray")
canvas.pack(pady=20)
canvas.bind("<Button-1>", record_click)

start_button = tk.Button(root, text="Start", command=start_game, bg="#0078D7", fg="white", width=15)
start_button.pack(pady=10)

reset_button = tk.Button(root, text="Reset Scores", command=reset_scores, bg="red", fg="white", width=15)
reset_button.pack(pady=5)

tk.Label(root, text="Click when the screen turns green!", bg="#1e1e1e", fg="lightgray").pack(pady=10)

root.mainloop()
