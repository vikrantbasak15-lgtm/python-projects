# neon_sidebar.py
"""
Futuristic Neon Sidebar — Option B (neon UI)
Features:
 - Always on top medium-sized floating sidebar
 - CPU / RAM live meters (psutil)
 - Weather fetched automatically from Google (Selenium)
 - Quick launch (add commands), Timers, Notes (autosave)
 - Wikipedia button opens Google search scoped to wikipedia.org
 - Draggable window
Dependencies:
 pip install psutil selenium webdriver-manager pyttsx3 pillow
Requires Chrome/Chromium installed for Selenium weather scraping.
"""

import tkinter as tk
from tkinter import ttk, simpledialog, messagebox, filedialog
import threading, time, json, os, subprocess, webbrowser
from datetime import timedelta
import psutil
import math

# Selenium (for weather scrape)
# Import selenium and webdriver-manager optionally to avoid hard failure if packages are not installed.
try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.options import Options
    from webdriver_manager.chrome import ChromeDriverManager
    SELENIUM_AVAILABLE = True
except Exception:
    # Leave names defined to avoid NameError elsewhere; caller will check SELENIUM_AVAILABLE.
    webdriver = None
    By = None
    Options = None
    ChromeDriverManager = None
    SELENIUM_AVAILABLE = False

# pillow for nicer drawing if needed
from PIL import Image, ImageTk, ImageDraw, ImageFilter

# ---------- Files ----------
APP_DIR = os.path.dirname(os.path.abspath(__file__))
QUICK_FILE = os.path.join(APP_DIR, "quick_launches.json")
NOTES_FILE = os.path.join(APP_DIR, "notes.txt")

# ---------- UI sizes ----------
WIDTH = 380
HEIGHT = 640
REFRESH_SEC = 1.0

# ---------- Helpers for persistent storage ----------
def load_quick():
    if os.path.exists(QUICK_FILE):
        try:
            with open(QUICK_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def save_quick(data):
    try:
        with open(QUICK_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print("Save quick error:", e)

def load_notes():
    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE, "r", encoding="utf-8") as f:
                return f.read()
        except:
            return ""
    return "" # Added explicit return if file doesn't exist or on error

# *** FIX 1: ADD MISSING save_notes FUNCTION ***
def save_notes(text):
    """Saves the text content to the notes file."""
    try:
        with open(NOTES_FILE, "w", encoding="utf-8") as f:
            f.write(text)
    except Exception as e:
        print("Save notes error:", e)

def fetch_weather_google(city, timeout=10):
    """
    Launch headless Chrome via webdriver-manager and fetch Google's weather widget.
    Returns dict: {'temp': '24', 'desc':'Partly cloudy', 'humidity':'62%'} or None on failure.
    """
    if not SELENIUM_AVAILABLE:
        # Selenium or webdriver-manager not installed; skip scraping and inform caller.
        print("Selenium/webdriver-manager not available; install with: pip install selenium webdriver-manager")
        return None

    driver = None # Initialize driver to None for cleanup
    try:
        chrome_options = Options()
        chrome_options.add_argument("--headless=new")  # headless
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--log-level=3")
        
        # NOTE: ChromeDriverManager().install() is deprecated. A better approach 
        # is to let Selenium manage the driver or pass the path.
        # Keeping original for minimal fix, but user should be aware.
        driver = webdriver.Chrome(ChromeDriverManager().install(), options=chrome_options)
        driver.set_page_load_timeout(timeout)
        query = f"weather {city}"
        url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
        driver.get(url)

        time.sleep(0.6)  # small wait - page often renders quickly
        # Common Google weather widget ids (may change over time)
        # temp id: wob_tm
        temp = desc = hum = None

        try:
            temp_el = driver.find_element(By.ID, "wob_tm")
            temp = temp_el.text.strip()
        except Exception:
            pass # Keep temp as None

        try:
            desc_el = driver.find_element(By.ID, "wob_dc")
            desc = desc_el.text.strip()
        except Exception:
            pass # Keep desc as None

        try:
            hum_el = driver.find_element(By.ID, "wob_hm")
            hum = hum_el.text.strip()
        except Exception:
            pass # Keep hum as None
        
        # Close driver before returning on success
        driver.quit()

        if temp is None and desc is None and hum is None:
            return None
            
        return {"temp": temp, "desc": desc, "humidity": hum}

    except Exception as e:
        # *** FIX 2: REMOVED DUPLICATE/UNREACHABLE CODE BLOCK ***
        print("Weather fetch error:", e)
        try:
            if driver:
                driver.quit()
        except:
            pass
        return None

# ---------- Timer item ----------
class TimerItem:
    def __init__(self, label, total_seconds):
        self.label = label
        self.total = total_seconds
        self.remaining = total_seconds
        self.running = False
        self.last = None
        self.finished = False

    def start(self):
        if self.finished: return
        self.running = True
        self.last = time.time()

    def pause(self):
        if not self.running: return
        self._tick()
        self.running = False

    def reset(self):
        self.remaining = self.total
        self.running = False
        self.finished = False

    def _tick(self):
        if not self.running: return
        now = time.time()
        dt = now - (self.last or now)
        self.remaining -= dt
        self.last = now
        if self.remaining <= 0:
            self.remaining = 0
            self.running = False
            self.finished = True

    def update(self):
        self._tick()

    def display(self):
        return str(timedelta(seconds=int(max(0,self.remaining))))

# ---------- Neon UI App ----------
class NeonSidebar:
    def __init__(self, root):
        self.root = root
        root.title("Neon Assistant")
        root.geometry(f"{WIDTH}x{HEIGHT}+20+120")
        root.resizable(False, False)
        root.attributes("-topmost", True)

        # allow dragging
        self._drag_data = {"x":0,"y":0}
        root.bind("<ButtonPress-1>", self._on_press)
        root.bind("<B1-Motion>", self._on_drag)

        # main frames
        self.canvas_bg = tk.Canvas(root, width=WIDTH, height=HEIGHT, highlightthickness=0)
        self.canvas_bg.place(x=0,y=0)
        self._draw_neon_gradient()
        
        container = tk.Frame(root, bg="#061018")
        container.place(x=8,y=8, width=WIDTH-16, height=HEIGHT-16)

        # top bar
        top = tk.Frame(container, bg="#041218")
        top.pack(fill="x")
        tk.Label(top, text="  NEON ASSISTANT", bg="#041218", fg="#7ef8d6", font=("Consolas",12,"bold")).pack(side="left", padx=6, pady=6)
        tk.Button(top, text="Reload Weather", command=self.reload_weather, bg="#10282b", fg="white").pack(side="right", padx=6, pady=6)
        tk.Button(top, text="Wiki?", command=self.ask_wiki, bg="#081a1b", fg="white").pack(side="right", padx=6, pady=6)

        # columns
        columns = tk.Frame(container, bg="#061018")
        columns.pack(fill="both", expand=True, pady=(6,0))

        left_col = tk.Frame(columns, bg="#061018")
        left_col.pack(side="left", fill="y", padx=(6,8))

        right_col = tk.Frame(columns, bg="#061018")
        right_col.pack(side="right", fill="both", expand=True, padx=(8,6))

        # LEFT: Stats + weather + quick launch
        self._build_stats_section(left_col)
        self._build_weather_section(left_col)
        self._build_quick_section(left_col)

        # RIGHT: Timers + Notes
        self._build_timers_section(right_col)
        self._build_notes_section(right_col)

        # load quick launches & notes
        self.quick_data = load_quick()
        self._populate_quick()
        self._load_notes()

        # timers
        self.timers = []

        # start background updater
        self.running = True
        self._updater_thread = threading.Thread(target=self._updater, daemon=True)
        self._updater_thread.start()

        # initial weather: ask for city once
        self.city = None
        self.root.after(700, self._ask_city_once)

    def _draw_neon_gradient(self):
        # simple gradient image using pillow then set as canvas background
        w,h = WIDTH, HEIGHT
        img = Image.new("RGBA",(w,h),(5,8,12,255))
        draw = ImageDraw.Draw(img)
        for i in range(w):
            a = int(6 + (i/w)*60)
            draw.line([(i,0),(i,h)], fill=(6+a,12+a,20+a,200))
        # subtle glow strip
        glow = Image.new("RGBA",(w,h),(0,0,0,0))
        gd = ImageDraw.Draw(glow)
        gd.rectangle([6,6,w-6,64], fill=(18,40,60,60))
        img = Image.alpha_composite(img, glow)
        tkimg = ImageTk.PhotoImage(img)
        self.canvas_bg.create_image(0,0, anchor="nw", image=tkimg)
        # To keep reference:
        self._bg_img = tkimg

    # ---------- UI builders ----------
    def _build_stats_section(self, parent):
        card = tk.Frame(parent, bg="#07131a")
        card.pack(pady=(0,8), fill="x")
        tk.Label(card, text="SYSTEM", bg="#07131a", fg="#8affd9", font=("Consolas",10,"bold")).pack(anchor="w", padx=6, pady=6)
        self.cpu_var = tk.DoubleVar()
        self.ram_var = tk.DoubleVar()
        # Progressbar styles are generally set via Ttk Style, but simple usage is fine
        self.cpu_bar = ttk.Progressbar(card, orient="horizontal", length=240, mode="determinate", variable=self.cpu_var)
        self.cpu_bar.pack(padx=6, pady=(0,4))
        self.cpu_label = tk.Label(card, text="CPU: --%", bg="#07131a", fg="#cfeee6")
        self.cpu_label.pack(anchor="w", padx=6)
        self.ram_bar = ttk.Progressbar(card, orient="horizontal", length=240, mode="determinate", variable=self.ram_var)
        self.ram_bar.pack(padx=6, pady=(6,4))
        self.ram_label = tk.Label(card, text="RAM: --%", bg="#07131a", fg="#cfeee6")
        self.ram_label.pack(anchor="w", padx=6, pady=(0,6))

    def _build_weather_section(self, parent):
        card = tk.Frame(parent, bg="#07131a")
        card.pack(pady=(0,8), fill="x")
        tk.Label(card, text="WEATHER (Google)", bg="#07131a", fg="#8affd9", font=("Consolas",10,"bold")).pack(anchor="w", padx=6, pady=6)
        self.city_label = tk.Label(card, text="City: (set)", bg="#07131a", fg="#dff7f0")
        self.city_label.pack(anchor="w", padx=6)
        self.temp_label = tk.Label(card, text="— °C", bg="#07131a", fg="#9ef0d9", font=("Consolas",16,"bold"))
        self.temp_label.pack(anchor="w", padx=6, pady=(4,0))
        self.desc_label = tk.Label(card, text="(no data)", bg="#07131a", fg="#bfe6dd")
        self.desc_label.pack(anchor="w", padx=6, pady=(0,4))
        self.hum_label = tk.Label(card, text="Humidity: --", bg="#07131a", fg="#bfe6dd")
        self.hum_label.pack(anchor="w", padx=6, pady=(0,6))

    def _build_quick_section(self, parent):
        card = tk.Frame(parent, bg="#07131a")
        card.pack(pady=(0,8), fill="x")
        tk.Label(card, text="QUICK LAUNCH", bg="#07131a", fg="#8affd9", font=("Consolas",10,"bold")).pack(anchor="w", padx=6, pady=6)
        self.quick_frame = tk.Frame(card, bg="#07131a")
        self.quick_frame.pack(fill="x", padx=6)
        tk.Button(card, text="Add Launch", command=self._add_quick, bg="#134b49", fg="white").pack(padx=6, pady=6, anchor="e")

    def _build_timers_section(self, parent):
        card = tk.Frame(parent, bg="#07131a")
        card.pack(fill="x", pady=(0,8))
        tk.Label(card, text="TIMERS", bg="#07131a", fg="#8affd9", font=("Consolas",10,"bold")).pack(anchor="w", padx=6, pady=6)
        self.timer_frame = tk.Frame(card, bg="#07131a")
        self.timer_frame.pack(fill="x", padx=6)
        tk.Button(card, text="Add Timer", command=self._add_timer, bg="#163b29", fg="white").pack(padx=6, pady=6, anchor="e")

    def _build_notes_section(self, parent):
        card = tk.Frame(parent, bg="#07131a")
        card.pack(fill="both", expand=True)
        tk.Label(card, text="NOTES", bg="#07131a", fg="#8affd9", font=("Consolas",10,"bold")).pack(anchor="w", padx=6, pady=6)
        self.notes_box = tk.Text(card, wrap="word", bg="#051117", fg="#dff7f0", insertbackground="white")
        self.notes_box.pack(fill="both", expand=True, padx=6, pady=(0,6))
        self.notes_box.bind("<<Modified>>", self._on_notes_modified)

    # ---------- Quick launch handlers ----------
    def _populate_quick(self):
        for w in self.quick_frame.winfo_children():
            w.destroy()
        self.quick_data = load_quick()
        if not self.quick_data:
            tk.Label(self.quick_frame, text="(no quick launches)", bg="#07131a", fg="#bfe6dd").pack(anchor="w")
            return
        for i, item in enumerate(self.quick_data):
            f = tk.Frame(self.quick_frame, bg="#07131a")
            f.pack(fill="x", pady=2)
            tk.Label(f, text=item.get("name", item.get("cmd")), bg="#07131a", fg="#eafff7").pack(side="left")
            tk.Button(f, text="Run", command=lambda c=item.get("cmd"): self._run_cmd(c), bg="#0f6b5f", fg="white").pack(side="right", padx=2)
            tk.Button(f, text="Del", command=lambda idx=i: self._del_quick(idx), bg="#5b2f2f", fg="white").pack(side="right", padx=2)

    def _add_quick(self):
        cmd = simpledialog.askstring("Quick Launch", "Enter command or path (example: notepad.exe):")
        if not cmd: return
        name = simpledialog.askstring("Label", "Optional label:", initialvalue=cmd)
        self.quick_data.append({"cmd": cmd, "name": name})
        save_quick(self.quick_data)
        self._populate_quick()

    def _del_quick(self, idx):
        if 0 <= idx < len(self.quick_data):
            self.quick_data.pop(idx)
            save_quick(self.quick_data)
            self._populate_quick()

    def _run_cmd(self, cmd):
        try:
            if os.name == "nt":
                # try startfile for shortcuts/folders
                try:
                    os.startfile(cmd)
                except Exception:
                    subprocess.Popen(cmd, shell=True)
            else:
                subprocess.Popen(cmd, shell=True)
        except Exception as e:
            messagebox.showerror("Run failed", str(e))

    # ---------- Timer handlers ----------
    def _add_timer(self):
        label = simpledialog.askstring("Timer", "Label (e.g. Study):")
        if label is None: return
        minutes = simpledialog.askinteger("Minutes", "Minutes:", initialvalue=10, minvalue=0)
        if minutes is None: return
        seconds = simpledialog.askinteger("Seconds", "Seconds:", initialvalue=0, minvalue=0)
        total = minutes*60 + seconds
        if total <= 0:
            messagebox.showinfo("Invalid", "Timer must be > 0")
            return
        t = TimerItem(label, total)
        self.timers.append(t)
        self._refresh_timers_ui()

    def _start_timer(self, idx):
        if 0 <= idx < len(self.timers):
            self.timers[idx].start()
            self._refresh_timers_ui()

    def _pause_timer(self, idx):
        if 0 <= idx < len(self.timers):
            self.timers[idx].pause()
            self._refresh_timers_ui()

    def _reset_timer(self, idx):
        if 0 <= idx < len(self.timers):
            self.timers[idx].reset()
            self._refresh_timers_ui()

    def _del_timer(self, idx):
        if 0 <= idx < len(self.timers):
            self.timers.pop(idx)
            self._refresh_timers_ui()

    def _clear_timers(self):
        self.timers.clear()
        self._refresh_timers_ui()

    def _refresh_timers_ui(self):
        for w in self.timer_frame.winfo_children():
            w.destroy()
        if not self.timers:
            tk.Label(self.timer_frame, text="(no timers)", bg="#07131a", fg="#bfe6dd").pack(anchor="w")
            return
        for i, t in enumerate(self.timers):
            row = tk.Frame(self.timer_frame, bg="#07131a")
            row.pack(fill="x", pady=2)
            # Highlight finished timers
            fg_color = "#eafff7"
            if t.finished:
                fg_color = "#ff8a8a"  # Red/pink for finished
            elif t.running:
                fg_color = "#8affd9" # Greenish for running

            lbl = tk.Label(row, text=f"{t.label} — {t.display()}", bg="#07131a", fg=fg_color)
            lbl.pack(side="left", fill="x", expand=True)
            
            btns = tk.Frame(row, bg="#07131a")
            btns.pack(side="right")
            if not t.running and not t.finished:
                tk.Button(btns, text="Start", command=lambda ix=i: self._start_timer(ix), bg="#2b7a44", fg="white").pack(side="left", padx=2)
            elif t.running:
                tk.Button(btns, text="Pause", command=lambda ix=i: self._pause_timer(ix), bg="#6a5b1a", fg="white").pack(side="left", padx=2)
            else: # Finished
                tk.Button(btns, text="Done", state=tk.DISABLED, bg="#333333", fg="white").pack(side="left", padx=2)

            tk.Button(btns, text="Reset", command=lambda ix=i: self._reset_timer(ix), bg="#163b5a", fg="white").pack(side="left", padx=2)
            tk.Button(btns, text="Del", command=lambda ix=i: self._del_timer(ix), bg="#633434", fg="white").pack(side="left", padx=2)

    # ---------- Notes ----------
    def _load_notes(self):
        text = load_notes()
        self.notes_box.delete("1.0", "end")
        self.notes_box.insert("1.0", text)

    def _on_notes_modified(self, event=None):
        # debounce
        self.notes_box.edit_modified(False)
        self.root.after(1200, self._autosave_notes)

    def _autosave_notes(self):
        text = self.notes_box.get("1.0", "end").rstrip()
        # save_notes is now defined globally
        save_notes(text)

    # ---------- weather / wiki ----------
    def _ask_city_once(self):
        if not self.city:
            c = simpledialog.askstring("City", "Enter city for weather (leave blank to disable auto weather):")
            if c:
                self.city = c.strip()
                self.city_label.config(text=f"City: {self.city}")
                # fetch initial weather in background
                threading.Thread(target=self._fetch_and_update_weather, daemon=True).start()
            else:
                self.city = None
                self.city_label.config(text="City: (disabled)")

    def reload_weather(self):
        if not self.city:
            self._ask_city_once()
            return
        threading.Thread(target=self._fetch_and_update_weather, daemon=True).start()

    def _fetch_and_update_weather(self):
        # set temporary UI
        self.temp_label.config(text="... °C")
        self.desc_label.config(text="Fetching weather...")
        self.hum_label.config(text="")
        res = fetch_weather_google(self.city)
        
        # Unbind click event before setting new text
        self.desc_label.unbind("<Button-1>") 

        if not res:
            # fallback: open google search in browser so user can see
            self.temp_label.config(text="— °C")
            # Bind click event to open search URL
            self.desc_label.config(text="No data. Click to open Google.")
            self.desc_label.bind("<Button-1>", lambda e: webbrowser.open(f"https://www.google.com/search?q=weather+{self.city}"))
            return
            
        t = res.get("temp", "—")
        d = res.get("desc", "")
        h = res.get("humidity", "")
        self.temp_label.config(text=f"{t} °C")
        self.desc_label.config(text=d or "")
        self.hum_label.config(text=f"Humidity: {h}" if h else "")

    def ask_wiki(self):
        topic = simpledialog.askstring("Wikipedia search", "What would you like to search on Wikipedia?")
        if not topic:
            return
        # open google search limited to wikipedia
        q = f"site:wikipedia.org {topic}"
        webbrowser.open(f"https://www.google.com/search?q={q.replace(' ', '+')}")

    # ---------- updater: stats + timers ----------
    def _updater(self):
        while self.running:
            try:
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent
                # update UI on main thread
                self.root.after(0, self._update_stats_ui, cpu, ram)
                # timers
                for t in self.timers:
                    t.update()
                # Use after_idle or after(0, ...) to schedule UI update on main thread
                self.root.after(0, self._refresh_timers_ui) 
                time.sleep(REFRESH_SEC)
            except Exception as e:
                print("Updater error:", e)
                time.sleep(1)

    def _update_stats_ui(self, cpu, ram):
        self.cpu_var.set(cpu)
        self.ram_var.set(ram)
        self.cpu_label.config(text=f"CPU: {cpu:.0f}%")
        self.ram_label.config(text=f"RAM: {ram:.0f}%")

    # ---------- drag helpers ----------
    def _on_press(self, event):
        self._drag_data["x"] = event.x_root - self.root.winfo_x()
        self._drag_data["y"] = event.y_root - self.root.winfo_y()

    def _on_drag(self, event):
        x = event.x_root - self._drag_data["x"]
        y = event.y_root - self._drag_data["y"]
        self.root.geometry(f"+{x}+{y}")

    # ---------- shutdown ----------
    def close(self):
        self.running = False
        self._autosave_notes()
        try:
            self.root.destroy()
        except:
            pass

# ---------- run ----------
if __name__ == "__main__":
    root = tk.Tk()
    app = NeonSidebar(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()