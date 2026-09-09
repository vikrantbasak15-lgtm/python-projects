import tkinter as tk
from tkinter import messagebox


# --- Emotion and color mapping ---
moods = {
    "happy": {"color": "#facc15", "face": "😄", "desc": "Yellow = Happiness"},
    "sad": {"color": "#3b82f6", "face": "😢", "desc": "Blue = Sadness"},
    "angry": {"color": "#ef4444", "face": "😠", "desc": "Red = Anger"},
    "calm": {"color": "#22c55e", "face": "😌", "desc": "Green = Calmness"},
    "tired": {"color": "#a78bfa", "face": "🥱", "desc": "Purple = Tiredness"},
    "love": {"color": "#ec4899", "face": "😍", "desc": "Pink = Love"},
}


def detect_mood(text: str):
    """Return the first matching mood keyword found in text (or None)."""
    text = (text or "").lower()
    for mood in moods:
        if mood in text:
            return mood
    return None


def create_gui():
    """Create and return the main Tk root and widget references.

    Returns (root, entry_widget, mood_label, info_label)
    """
    root = tk.Tk()
    root.title("🎨 AI Mood Color App")
    root.geometry("800x500")
    root.config(bg="#0f172a")

    # Title
    title = tk.Label(root, text="🎨 Jarvik AI Mood Color App", font=("Consolas", 24, "bold"), fg="#00e0ff", bg="#0f172a")
    title.pack(pady=20)

    desc = tk.Label(root, text="Type how you feel below and press Analyze", font=("Consolas", 16), fg="#38bdf8", bg="#0f172a")
    desc.pack(pady=8)

    # Entry box (multi-line)
    entry = tk.Text(root, height=4, width=70, font=("Arial", 14))
    entry.pack(pady=10)

    # Buttons
    button_frame = tk.Frame(root, bg="#0f172a")
    analyze_btn = tk.Button(button_frame, text="Analyze", font=("Arial", 12, "bold"), bg="#06b6d4", fg="#000", padx=10, pady=6)
    clear_btn = tk.Button(button_frame, text="Clear", font=("Arial", 12), bg="#334155", fg="#fff", padx=10, pady=6)
    analyze_btn.pack(side=tk.LEFT, padx=6)
    clear_btn.pack(side=tk.LEFT, padx=6)
    button_frame.pack(pady=10)

    # Result labels
    mood_label = tk.Label(root, text="", font=("Arial", 20, "bold"), fg="#fff", bg="#0f172a")
    mood_label.pack(pady=10)

    info_label = tk.Label(root, text="", font=("Arial", 14), fg="#cbd5e1", bg="#0f172a")
    info_label.pack(pady=6)

    # Hook up actions
    def on_analyze():
        text = entry.get("1.0", tk.END).strip()
        if not text:
            messagebox.showinfo("Empty", "Please type something about how you feel.")
            return
        mood = detect_mood(text)
        if mood:
            data = moods[mood]
            color = data["color"]
            face = data["face"]
            desc_text = data["desc"]

            root.config(bg=color)
            title.config(bg=color)
            desc.config(bg=color)
            button_frame.config(bg=color)
            mood_label.config(text=f"{face} You seem {mood}!", bg=color)
            info_label.config(text=desc_text, bg=color)
        else:
            # Reset to default background
            root.config(bg="#0f172a")
            title.config(bg="#0f172a")
            desc.config(bg="#0f172a")
            button_frame.config(bg="#0f172a")
            mood_label.config(text="🤖 I couldn't detect your mood.", bg="#0f172a")
            info_label.config(text="Try words like happy, sad, angry, calm, tired, love...", bg="#0f172a")

    def on_clear():
        entry.delete("1.0", tk.END)
        root.config(bg="#0f172a")
        title.config(bg="#0f172a")
        desc.config(bg="#0f172a")
        button_frame.config(bg="#0f172a")
        mood_label.config(text="", bg="#0f172a")
        info_label.config(text="", bg="#0f172a")

    analyze_btn.config(command=on_analyze)
    clear_btn.config(command=on_clear)

    # Allow Enter/Ctrl+Enter shortcuts
    def on_enter(event):
        on_analyze()
        return "break"

    entry.bind("<Control-Return>", on_analyze)
    return root, entry, mood_label, info_label


def main():
    root, entry, mood_label, info_label = create_gui()
    try:
        root.mainloop()
    except Exception as e:
        print("GUI error:", e)


if __name__ == '__main__':
    main()
