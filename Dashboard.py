"""
AI Jarvik Desktop Core 2.0
Futuristic desktop environment simulator with:
- Simulated Weather
- Live CPU & RAM stats
- Notes
- Voice AI replies
- Holographic Clock
Author: Vikrant-inspired Project
"""

import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import time
import random
import os
import math
from datetime import datetime

# Optional modules
try:
    import psutil
    PSUTIL_OK = True
except Exception:
    PSUTIL_OK = False

try:
    import pyttsx3
    TTS_OK = True
except Exception:
    TTS_OK = False

# --- Theme Colors ---
BG = "#041018"
PANEL = "#06222a"
CARD = "#072530"
TEXT = "#cfeff6"
NEON = "#00ffd5"
ACCENT = "#00a6ff"
WARNING = "#ff8a65"

NOTES_FILE = "jarvik_notes.txt"

# --- Speak Function ---
def speak_text(text):
    if not TTS_OK:
        messagebox.showinfo("Voice Unavailable", "pyttsx3 not installed.\nRun: pip install pyttsx3")
        return
    def _s():
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 170)
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            print("TTS error:", e)
    threading.Thread(target=_s, daemon=True).start()


# ===============================
# MAIN APP
# ===============================
class JarvikApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Jarvik Desktop Core 2.0")
        self.root.geometry("1100x680")
        self.root.configure(bg=BG)
        self.running = True

        # Header
        self.header = tk.Frame(root, bg=BG)
        self.header.pack(fill=tk.X, pady=8)
        tk.Label(self.header, text="JARVIK DESKTOP CORE 2.0", bg=BG, fg=NEON,
                 font=("Orbitron", 20, "bold")).pack(side=tk.LEFT, padx=10)
        self.status = tk.Label(self.header, text="Status: Online", bg=BG, fg=ACCENT,
                               font=("Consolas", 11))
        self.status.pack(side=tk.RIGHT, padx=10)

        # Sidebar
        self.sidebar = tk.Frame(root, bg=PANEL, width=220)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=8)
        self.sidebar.pack_propagate(False)

        # Main Panel
        self.main = tk.Frame(root, bg=BG)
        self.main.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        # Navigation Buttons
        self.build_nav()
        self.build_panels()
        self.bind_keys()

        # Start threads
        self.update_weather()
        self.update_stats()
        self.update_clock()

        self.show_weather()

    # Sidebar
    def build_nav(self):
        style = {"font": ("Consolas", 11, "bold"), "bg": PANEL, "fg": TEXT, "bd": 0, "activebackground": CARD}
        tk.Label(self.sidebar, text="Modules", bg=PANEL, fg=NEON, font=("Consolas", 14, "bold")).pack(pady=(10, 6))
        tk.Button(self.sidebar, text="☀ Weather", command=self.show_weather, **style).pack(fill=tk.X, padx=12, pady=6)
        tk.Button(self.sidebar, text="⚙ System Stats", command=self.show_stats, **style).pack(fill=tk.X, padx=12, pady=6)
        tk.Button(self.sidebar, text="📝 Notes", command=self.show_notes, **style).pack(fill=tk.X, padx=12, pady=6)
        tk.Button(self.sidebar, text="💬 Voice AI", command=self.show_voice, **style).pack(fill=tk.X, padx=12, pady=6)
        tk.Button(self.sidebar, text="⏰ Clock", command=self.show_clock, **style).pack(fill=tk.X, padx=12, pady=6)
        tk.Label(self.sidebar, text="", bg=PANEL).pack(expand=True)
        tk.Label(self.sidebar, text="Vikrant • Jarvik 2.0", bg=PANEL, fg=ACCENT,
                 font=("Consolas", 9)).pack(side=tk.BOTTOM, pady=8)

    # Build Panels
    def build_panels(self):
        self.frames = {}

        # --- WEATHER ---
        f1 = tk.Frame(self.main, bg=BG)
        self.frames['weather'] = f1
        card = tk.Frame(f1, bg=CARD)
        card.pack(padx=20, pady=20, fill=tk.BOTH, expand=True)
        tk.Label(card, text="Simulated Weather", bg=CARD, fg=NEON, font=("Consolas", 16, "bold")).pack(pady=10)
        self.weather_lbl = tk.Label(card, text="", bg=CARD, fg=TEXT, font=("Consolas", 12))
        self.weather_lbl.pack(pady=10)
        self.canvas = tk.Canvas(card, width=150, height=100, bg=CARD, highlightthickness=0)
        self.canvas.pack(pady=10)
        tk.Button(card, text="Refresh Weather", bg=ACCENT, fg=BG, command=self.update_weather,
                  font=("Consolas", 10, "bold")).pack(pady=6)

        # --- STATS ---
        f2 = tk.Frame(self.main, bg=BG)
        self.frames['stats'] = f2
        card2 = tk.Frame(f2, bg=CARD)
        card2.pack(padx=20, pady=20, fill=tk.BOTH, expand=True)
        tk.Label(card2, text="System Stats", bg=CARD, fg=NEON, font=("Consolas", 16, "bold")).pack(pady=10)
        self.cpu_lbl = tk.Label(card2, text="CPU: --%", bg=CARD, fg=TEXT, font=("Consolas", 14))
        self.cpu_lbl.pack(pady=6)
        self.ram_lbl = tk.Label(card2, text="RAM: --%", bg=CARD, fg=TEXT, font=("Consolas", 14))
        self.ram_lbl.pack(pady=6)
        self.top_lbl = tk.Label(card2, text="Top Process: --", bg=CARD, fg=TEXT, font=("Consolas", 12))
        self.top_lbl.pack(pady=6)
        if not PSUTIL_OK:
            tk.Label(card2, text="psutil not installed", bg=CARD, fg=WARNING, font=("Consolas", 10)).pack(pady=6)

        # --- NOTES ---
        f3 = tk.Frame(self.main, bg=BG)
        self.frames['notes'] = f3
        card3 = tk.Frame(f3, bg=CARD)
        card3.pack(padx=20, pady=20, fill=tk.BOTH, expand=True)
        tk.Label(card3, text="Notes", bg=CARD, fg=NEON, font=("Consolas", 16, "bold")).pack(pady=10)
        self.notes_box = scrolledtext.ScrolledText(card3, bg="#051a1e", fg=TEXT,
                                                   font=("Consolas", 12), insertbackground=NEON)
        self.notes_box.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        tk.Button(card3, text="💾 Save Notes", command=self.save_notes, bg=ACCENT, fg=BG,
                  font=("Consolas", 10, "bold")).pack(side=tk.LEFT, padx=20, pady=8)
        tk.Button(card3, text="📂 Load Notes", command=self.load_notes, bg=ACCENT, fg=BG,
                  font=("Consolas", 10, "bold")).pack(side=tk.LEFT, pady=8)

        # --- VOICE AI ---
        f4 = tk.Frame(self.main, bg=BG)
        self.frames['voice'] = f4
        card4 = tk.Frame(f4, bg=CARD)
        card4.pack(padx=20, pady=20, fill=tk.BOTH, expand=True)
        tk.Label(card4, text="Voice AI", bg=CARD, fg=NEON, font=("Consolas", 16, "bold")).pack(pady=10)
        self.voice_in = tk.Entry(card4, bg="#051a1e", fg=TEXT, font=("Consolas", 12), width=50, insertbackground=NEON)
        self.voice_in.pack(pady=8)
        tk.Button(card4, text="Speak Reply", bg=ACCENT, fg=BG, command=self.voice_speak,
                  font=("Consolas", 10, "bold")).pack(pady=6)
        self.voice_out = scrolledtext.ScrolledText(card4, height=10, bg="#051a1e", fg=TEXT,
                                                   font=("Consolas", 11), insertbackground=NEON)
        self.voice_out.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        # --- CLOCK ---
        f5 = tk.Frame(self.main, bg=BG)
        self.frames['clock'] = f5
        card5 = tk.Frame(f5, bg=CARD)
        card5.pack(padx=20, pady=20, fill=tk.BOTH, expand=True)
        tk.Label(card5, text="Holographic Clock", bg=CARD, fg=NEON, font=("Consolas", 16, "bold")).pack(pady=10)
        self.clock_lbl = tk.Label(card5, text="", bg=CARD, fg=NEON, font=("Orbitron", 48, "bold"))
        self.clock_lbl.pack(pady=20)
        self.date_lbl = tk.Label(card5, text="", bg=CARD, fg=TEXT, font=("Consolas", 12))
        self.date_lbl.pack()

    # ===============================
    # PANEL SWITCHERS
    # ===============================
    def hide_all(self):
        for f in self.frames.values():
            f.pack_forget()

    def show_weather(self):
        self.hide_all()
        self.frames['weather'].pack(fill=tk.BOTH, expand=True)
        self.status.config(text="Status: Weather Module Active")

    def show_stats(self):
        self.hide_all()
        self.frames['stats'].pack(fill=tk.BOTH, expand=True)
        self.status.config(text="Status: System Stats Module Active")

    def show_notes(self):
        self.hide_all()
        self.frames['notes'].pack(fill=tk.BOTH, expand=True)
        self.status.config(text="Status: Notes Module Active")

    def show_voice(self):
        self.hide_all()
        self.frames['voice'].pack(fill=tk.BOTH, expand=True)
        self.status.config(text="Status: Voice AI Module Active")

    def show_clock(self):
        self.hide_all()
        self.frames['clock'].pack(fill=tk.BOTH, expand=True)
        self.status.config(text="Status: Clock Module Active")

    # ===============================
    # WEATHER MODULE
    # ===============================
    def update_weather(self):
        conditions = ["Sunny", "Cloudy", "Rainy", "Thunder", "Foggy"]
        cond = random.choice(conditions)
        temp = random.randint(18, 35)
        hum = random.randint(40, 90)
        wind = random.randint(0, 25)
        text = f"Condition: {cond}\nTemperature: {temp}°C\nHumidity: {hum}%\nWind: {wind} km/h"
        self.weather_lbl.config(text=text)

        # simple animation icon
        self.canvas.delete("all")
        cx, cy = 75, 50
        if cond == "Sunny":
            self.canvas.create_oval(cx-20, cy-20, cx+20, cy+20, fill="#ffd166", outline="")
            for a in range(0, 360, 45):
                rad = math.radians(a)
                x1, y1 = cx + 25 * math.cos(rad), cy + 25 * math.sin(rad)
                x2, y2 = cx + 35 * math.cos(rad), cy + 35 * math.sin(rad)
                self.canvas.create_line(x1, y1, x2, y2, fill="#ffd166", width=2)
        elif cond == "Cloudy":
            self.canvas.create_oval(cx-25, cy-10, cx+25, cy+15, fill="#dbeafe", outline="")
        elif cond == "Rainy":
            self.canvas.create_oval(cx-20, cy-10, cx+20, cy+10, fill="#cfd8dc", outline="")
            for _ in range(5):
                x = random.randint(40, 110)
                y = random.randint(50, 90)
                self.canvas.create_line(x, y, x+2, y+8, fill="#8ecae6")
        elif cond == "Thunder":
            self.canvas.create_polygon(cx, cy-20, cx+10, cy, cx-5, cy, fill="#ffcc00", outline="")
        else:
            self.canvas.create_text(cx, cy, text=cond, fill=NEON, font=("Consolas", 10, "bold"))

        if self.running:
            self.root.after(6000, self.update_weather)

    # ===============================
    # SYSTEM STATS MODULE
    # ===============================
    def update_stats(self):
        if PSUTIL_OK:
            try:
                cpu = psutil.cpu_percent()
                ram = psutil.virtual_memory().percent
                self.cpu_lbl.config(text=f"CPU: {cpu}%")
                self.ram_lbl.config(text=f"RAM: {ram}%")
                procs = [(p.info['cpu_percent'], p.info['name']) for p in psutil.process_iter(['cpu_percent','name'])]
                top = max(procs, key=lambda x: x[0])[1] if procs else "N/A"
                self.top_lbl.config(text=f"Top Process: {top}")
            except Exception:
                pass
        if self.running:
            self.root.after(1500, self.update_stats)

    # ===============================
    # NOTES MODULE
    # ===============================
    def save_notes(self):
        data = self.notes_box.get("1.0", tk.END)
        with open(NOTES_FILE, "w", encoding="utf-8") as f:
            f.write(data)
        messagebox.showinfo("Saved", f"Notes saved to {NOTES_FILE}")

    def load_notes(self):
        if not os.path.exists(NOTES_FILE):
            messagebox.showinfo("No File", "No saved notes found.")
            return
        with open(NOTES_FILE, "r", encoding="utf-8") as f:
            data = f.read()
        self.notes_box.delete("1.0", tk.END)
        self.notes_box.insert(tk.END, data)
        messagebox.showinfo("Loaded", "Notes loaded successfully.")

    # ===============================
    # VOICE AI MODULE
    # ===============================
    def voice_speak(self):
        text = self.voice_in.get().strip()
        if not text:
            messagebox.showwarning("Empty", "Type something first.")
            return
        reply = self.make_reply(text)
        self.voice_out.insert(tk.END, f"> {text}\nJarvik: {reply}\n\n")
        self.voice_out.see(tk.END)
        speak_text(reply)

    def make_reply(self, msg):
        t = msg.lower()
        if "hello" in t:
            return "Hello Vikrant! I'm active and ready."
        if "time" in t:
            return datetime.now().strftime("Current time is %H:%M:%S.")
        if "date" in t:
            return datetime.now().strftime("Today is %A, %d %B %Y.")
        if "weather" in t:
            return "Simulated weather shows pleasant conditions."
        if "cpu" in t or "ram" in t:
            if PSUTIL_OK:
                return f"CPU at {psutil.cpu_percent()}% and RAM at {psutil.virtual_memory().percent}%."
            else:
                return "System stats unavailable."
        return "I'm here, processing your request."

    # ===============================
    # CLOCK MODULE
    # ===============================
    def update_clock(self):
        now = datetime.now()
        t = now.strftime("%H:%M:%S")
        d = now.strftime("%A, %d %B %Y")
        pulse = (math.sin(time.time() * 2) + 1) / 2
        g = int(160 + pulse * 95)
        color = f"#{0:02x}{g:02x}{200:02x}"
        self.clock_lbl.config(text=t, fg=color)
        self.date_lbl.config(text=d)
        if self.running:
            self.root.after(300, self.update_clock)

    # ===============================
    # Shortcuts
    # ===============================
    def bind_keys(self):
        self.root.bind("<Control-1>", lambda e: self.show_weather())
        self.root.bind("<Control-2>", lambda e: self.show_stats())
        self.root.bind("<Control-3>", lambda e: self.show_notes())
        self.root.bind("<Control-4>", lambda e: self.show_voice())
        self.root.bind("<Control-5>", lambda e: self.show_clock())


# ===============================
# Run App
# ===============================
if __name__ == "__main__":
    root = tk.Tk()
    app = JarvikApp(root)
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()
