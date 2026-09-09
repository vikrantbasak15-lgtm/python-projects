import tkinter as tk
from tkinter import ttk
import math
import string

def password_strength(password):
    lower = any(c.islower() for c in password)
    upper = any(c.isupper() for c in password)
    digits = any(c.isdigit() for c in password)
    symbols = any(c in string.punctuation for c in password)

    pool = 0
    if lower: pool += 26
    if upper: pool += 26
    if digits: pool += 10
    if symbols: pool += len(string.punctuation)

    length = len(password)
    entropy = length * math.log2(pool) if pool else 0

    attempts_per_second = 1e9
    crack_time = 2 ** entropy / attempts_per_second

    if entropy < 28:
        strength = "Very Weak"
        score = 20
    elif entropy < 35:
        strength = "Weak"
        score = 40
    elif entropy < 59:
        strength = "Medium"
        score = 60
    elif entropy < 80:
        strength = "Strong"
        score = 80
    else:
        strength = "Very Strong"
        score = 100

    return (strength, score, entropy, crack_time, lower, upper, digits, symbols)


def format_crack_time(seconds):
    if seconds < 1:
        return "Instant"
    if seconds < 60:
        return f"{seconds:.2f} sec"
    minutes = seconds / 60
    if minutes < 60:
        return f"{minutes:.2f} min"
    hours = minutes / 60
    if hours < 24:
        return f"{hours:.2f} hours"
    days = hours / 24
    if days < 365:
        return f"{days:.2f} days"
    years = days / 365
    return f"{years:.2f} years"


def check_password(event=None):
    pwd = entry.get()
    strength, score, entropy, crack_time, lower, upper, digits, symbols = password_strength(pwd)

    lbl_strength_value.config(text=strength)
    strength_bar['value'] = score
    lbl_entropy_value.config(text=f"{entropy:.2f} bits")
    lbl_crack_value.config(text=format_crack_time(crack_time))

    chk_lower.config(text="✔ Lowercase" if lower else "✘ Lowercase", foreground="green" if lower else "red")
    chk_upper.config(text="✔ Uppercase" if upper else "✘ Uppercase", foreground="green" if upper else "red")
    chk_digit.config(text="✔ Numbers" if digits else "✘ Numbers", foreground="green" if digits else "red")
    chk_symbol.config(text="✔ Symbols" if symbols else "✘ Symbols", foreground="green" if symbols else "red")


root = tk.Tk()
root.title("Password Strength Checker")
root.geometry("420x400")
root.configure(bg="#1a1a1a")

style = ttk.Style()
style.theme_use("clam")
style.configure("TProgressbar", troughcolor="#333", background="#00ffcc")

title = tk.Label(root, text="Password Strength Checker", bg="#1a1a1a",
                 fg="#00e6e6", font=("Segoe UI", 16, "bold"))
title.pack(pady=10)

entry = tk.Entry(root, width=35, font=("Segoe UI", 14), show="")
entry.pack(pady=10)
entry.bind("<KeyRelease>", check_password)

lbl_strength = tk.Label(root, text="Strength:", bg="#1a1a1a", fg="white", font=("Segoe UI", 12))
lbl_strength.pack()

lbl_strength_value = tk.Label(root, text="–", bg="#1a1a1a", fg="#00ffcc", font=("Segoe UI", 14, "bold"))
lbl_strength_value.pack()

strength_bar = ttk.Progressbar(root, length=250, maximum=100)
strength_bar.pack(pady=10)

info_frame = tk.Frame(root, bg="#1a1a1a")
info_frame.pack(pady=10)

lbl_entropy = tk.Label(info_frame, text="Entropy: ", bg="#1a1a1a", fg="white")
lbl_entropy.grid(row=0, column=0, sticky='w')
lbl_entropy_value = tk.Label(info_frame, text="–", bg="#1a1a1a", fg="#00ffcc")
lbl_entropy_value.grid(row=0, column=1, sticky='w')

lbl_crack = tk.Label(info_frame, text="Crack Time: ", bg="#1a1a1a", fg="white")
lbl_crack.grid(row=1, column=0, sticky='w')
lbl_crack_value = tk.Label(info_frame, text="–", bg="#1a1a1a", fg="#00ffcc")
lbl_crack_value.grid(row=1, column=1, sticky='w')

chk_lower = tk.Label(root, text="✘ Lowercase", bg="#1a1a1a", fg="red")
chk_lower.pack()
chk_upper = tk.Label(root, text="✘ Uppercase", bg="#1a1a1a", fg="red")
chk_upper.pack()
chk_digit = tk.Label(root, text="✘ Numbers", bg="#1a1a1a", fg="red")
chk_digit.pack()
chk_symbol = tk.Label(root, text="✘ Symbols", bg="#1a1a1a", fg="red")
chk_symbol.pack()

root.mainloop()
