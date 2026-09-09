# 🧭 Smart Compass App — Jarvik Edition
# 🔧 By Vikrant Basak
# 💡 Fully offline, keyboard-controlled compass simulator for PC

import tkinter as tk
import math

# === Compass Class ===
class SmartCompass:
    def __init__(self, master):
        self.master = master
        self.master.title("🧭 Smart Compass — Vikrant Basak Edition")
        self.master.geometry("600x600")
        self.master.config(bg="#0b0c10")

        self.angle = 0  # current rotation angle

        # Title
        tk.Label(master, text="🧭 SMART COMPASS", font=("Consolas", 22, "bold"), fg="#00ffff", bg="#0b0c10").pack(pady=10)

        # Canvas for compass
        self.canvas = tk.Canvas(master, width=400, height=400, bg="#1f2833", highlightthickness=0)
        self.canvas.pack(pady=20)

        # Create compass circle
        self.center_x, self.center_y = 200, 200
        self.radius = 150
        self.canvas.create_oval(self.center_x - self.radius, self.center_y - self.radius,
                                self.center_x + self.radius, self.center_y + self.radius,
                                outline="#45f3ff", width=3)

        # Create direction labels
        dirs = [("N", 0, -self.radius + 25), ("E", self.radius - 25, 0),
                ("S", 0, self.radius - 25), ("W", -self.radius + 25, 0)]
        for d, x, y in dirs:
            self.canvas.create_text(self.center_x + x, self.center_y + y, text=d,
                                    fill="#00ffff", font=("Consolas", 16, "bold"))

        # Create needle
        self.needle = self.canvas.create_line(
            self.center_x, self.center_y,
            self.center_x, self.center_y - self.radius + 30,
            width=4, fill="#ff0033"
        )

        # Angle display
        self.angle_label = tk.Label(master, text="Angle: 0° (North)", font=("Consolas", 16),
                                    fg="#45f3ff", bg="#0b0c10")
        self.angle_label.pack(pady=10)

        # Bind arrow keys
        master.bind("<Left>", self.rotate_left)
        master.bind("<Right>", self.rotate_right)

        # Footer
        tk.Label(master, text="← Rotate Left | → Rotate Right", font=("Consolas", 12),
                 fg="#00ffff", bg="#0b0c10").pack(side="bottom", pady=10)

        self.update_needle()

    # === Needle rotation ===
    def update_needle(self):
        angle_rad = math.radians(self.angle)
        x = self.center_x + (self.radius - 30) * math.sin(angle_rad)
        y = self.center_y - (self.radius - 30) * math.cos(angle_rad)
        self.canvas.coords(self.needle, self.center_x, self.center_y, x, y)

        # Determine direction name
        dir_name = self.get_direction_name(self.angle)
        self.angle_label.config(text=f"Angle: {self.angle}° ({dir_name})")

    # === Direction logic ===
    def get_direction_name(self, angle):
        dirs = ["North", "North-East", "East", "South-East",
                "South", "South-West", "West", "North-West"]
        index = int(((angle + 22.5) % 360) // 45)
        return dirs[index]

    def rotate_left(self, event=None):
        self.angle = (self.angle - 5) % 360
        self.update_needle()

    def rotate_right(self, event=None):
        self.angle = (self.angle + 5) % 360
        self.update_needle()


# === Run App ===
if __name__ == "__main__":
    root = tk.Tk()
    app = SmartCompass(root)
    root.mainloop()
