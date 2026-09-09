# 🕶️ Hacker Console Simulator — Jarvik Edition
# 👨💻 By Vikrant Basak
# 💡 Offline fake hacking console with typewriter effect & sound
# 📦 pip install playsound

import tkinter as tk
import random
import time
from playsound import playsound
import threading

# === Setup window ===

root = tk.Tk()
root.title("🕶️ Hacker Console — Jarvik Edition")
root.geometry("1000x600")
root.config(bg="black")

# === Console text widget ===

console = tk.Text(
    root,
    bg="black",
    fg="#00FF41",
    insertbackground="#00FF41",
    font=("Consolas", 14),
    relief=tk.FLAT,
)
console.pack(fill=tk.BOTH, expand=True)

# Disable direct editing
console.config(state=tk.DISABLED)

# === Typewriter sound in background ===
def play_typing_sound():
    try:
        # Use a local file in the same folder, e.g. "beep-07.wav"
        playsound("beep-07.wav", block=False)
    except Exception:
        pass  # ignore sound errors

# === Type text with animation ===
def type_text(text, delay=0.02, new_line=True):
    console.config(state=tk.NORMAL)
    for char in text:
        console.insert(tk.END, char)
        console.see(tk.END)
        root.update_idletasks()
        play_typing_sound()
        time.sleep(delay)
    if new_line:
        console.insert(tk.END, "\n")
        console.see(tk.END)
    console.config(state=tk.DISABLED)

# === Fake progress bar ===
def fake_progress(task="Processing Data"):
    type_text(f"[+] {task}...")
    for i in range(0, 101, random.randint(3, 8)):
        console.config(state=tk.NORMAL)
        console.insert(tk.END, f"\r[{task}] Progress: {i}% ")
        console.see(tk.END)
        console.config(state=tk.DISABLED)
        root.update()
        time.sleep(0.05)
    console.insert(tk.END, "\n")

# === Fake hacking script ===
def start_hacking():
    console.config(state=tk.NORMAL)
    console.delete("1.0", tk.END)
    console.config(state=tk.DISABLED)

    intro_lines = [
        "Initializing Jarvik Secure Terminal...",
        "Connecting to encrypted network node...",
        "Establishing secure channel [AES-256]",
        "Bypassing firewall protocols...",
        "Accessing core database...",
        "Connection established ✅",
        "",
    ]

    for line in intro_lines:
        type_text(line, delay=0.05)

    # Simulated fake logs
    for i in range(5):
        ip = f"192.168.{random.randint(10,255)}.{random.randint(1,255)}"
        type_text(f"Scanning host: {ip}")
        fake_progress("Data sync")
        time.sleep(0.5)

    type_text("\n[+] Extracting credentials...")
    for user in ["root", "admin", "guest", "sys32"]:
        password = "".join(random.choice("abcdef1234567890") for _ in range(10))
        type_text(f" >> {user}: {password}", delay=0.03)
        time.sleep(0.2)

    type_text("\n[+] Deploying reverse proxy injection...")
    fake_progress("Proxy setup")
    time.sleep(0.5)

    type_text("[+] Downloading AI-core from Node X23...")
    fake_progress("AI-core sync")

    type_text("\n💀 HACK COMPLETE 💀")
    type_text("Session terminated. Logging out...\n")
    type_text(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    type_text("System ready for next command...")

# === Start thread to avoid freezing UI ===
def start_thread():
    threading.Thread(target=start_hacking, daemon=True).start()

# === Button ===
start_button = tk.Button(
    root,
    text="▶ START SIMULATION",
    command=start_thread,
    font=("Consolas", 14, "bold"),
    bg="#00FF41",
    fg="black",
    relief="flat",
    padx=20,
    pady=10,
)
start_button.pack(pady=10)

root.mainloop()
