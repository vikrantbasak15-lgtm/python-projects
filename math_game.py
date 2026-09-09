
"""
Air Force Math Mission Game – Self-Contained
Solve math problems to launch a jet
Auto-installs pyttsx3 for voice (optional)
Run in VS Code, press Esc to exit
"""

import tkinter as tk
from tkinter import messagebox
import random
import sys
import subprocess
try:
    import pyttsx3
    engine = pyttsx3.init()
    engine.setProperty('rate', 150)
except ImportError:
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "pyttsx3"])
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty('rate', 150)
    except:
        engine = None

class MathMissionGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Air Force Math Mission")
        self.root.geometry("800x600")
        self.root.configure(bg="#1a1a2e")  # Dark Air Force blue
        self.root.bind("<Escape>", lambda e: self.root.destroy())
        self.score = 0
        self.jet_x = 50
        self.jet_y = 300
        self.question = ""
        self.answer = 0
        self.user_input = ""

        # Canvas for jet
        self.canvas = tk.Canvas(root, width=800, height=200, bg="#1a1a2e", highlightthickness=0)
        self.canvas.pack(pady=20)
        self.jet = self.canvas.create_polygon(
            50, 280, 20, 300, 80, 300, fill="#00eaff"  # Cyan jet
        )

        # Question label
        self.question_label = tk.Label(
            root,
            text="Mission: Solve to launch jet!",
            font=("Arial", 16),
            fg="white",
            bg="#1a1a2e"
        )
        self.question_label.pack()

        # Input entry
        self.input_entry = tk.Entry(root, width=20, font=("Arial", 14))
        self.input_entry.pack(pady=10)
        self.input_entry.bind("<Return>", self.check_answer)

        # Result label
        self.result_label = tk.Label(
            root,
            text="Score: 0",
            font=("Arial", 14),
            fg="#00ff00",
            bg="#1a1a2e"
        )
        self.result_label.pack(pady=10)

        # New question
        self.new_question()

    def new_question(self):
        # Random math question (addition or multiplication)
        op = random.choice(["add", "multiply"])
        if op == "add":
            a, b = random.randint(1, 50), random.randint(1, 50)
            self.question = f"{a} + {b} = ?"
            self.answer = a + b
        else:
            a, b = random.randint(1, 12), random.randint(1, 12)
            self.question = f"{a} × {b} = ?"
            self.answer = a * b
        self.question_label.configure(text=f"Mission: {self.question}")
        self.input_entry.delete(0, tk.END)
        self.user_input = ""

    def check_answer(self, event=None):
        try:
            user_answer = int(self.input_entry.get())
            if user_answer == self.answer:
                self.score += 10
                self.jet_x += 50
                self.canvas.move(self.jet, 50, 0)
                self.result_label.configure(text=f"Score: {self.score} | Correct! Jet launched!")
                if engine:
                    engine.say("Correct! Jet launched!")
                    engine.runAndWait()
                self.new_question()
            else:
                self.result_label.configure(text=f"Score: {self.score} | Wrong! Try again.")
                if engine:
                    engine.say("Wrong! Try again.")
                    engine.runAndWait()
        except ValueError:
            messagebox.showerror("Error", "Enter a number!")
            if engine:
                engine.say("Error! Enter a number!")
                engine.runAndWait()

if __name__ == "__main__":
    root = tk.Tk()
    app = MathMissionGame(root)
    root.mainloop()
