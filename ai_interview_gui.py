import tkinter as tk
from tkinter import messagebox, scrolledtext
import random
import json
import os
import nltk

# Download NLTK stopwords if first time
try:
    nltk.data.find("tokenizers/punkt")
except:
    nltk.download("punkt")
try:
    nltk.data.find("corpora/stopwords")
except:
    nltk.download("stopwords")

from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize

STOPWORDS = set(stopwords.words("english"))

# ----------------------
# INTERVIEW QUESTIONS
# ----------------------
QUESTIONS = [
    "Tell me about yourself.",
    "Why should we hire you?",
    "What are your strengths?",
    "What are your weaknesses?",
    "Where do you see yourself in 5 years?",
    "Tell me about a challenge you faced and how you solved it.",
    "Why do you want this job?",
    "How do you handle stress?",
]

# ----------------------
# SCORING LOGIC
# ----------------------
def score_answer(ans):
    words = word_tokenize(ans.lower())
    filtered = [w for w in words if w not in STOPWORDS]

    length_score = min(len(filtered), 20) * 2       # max 40
    clarity_score = 30 if len(ans.split(".")) > 1 else 10
    keyword_score = 0

    keywords = ["team", "project", "experience", "skill", "learn", "improve", "challenge"]
    for k in keywords:
        if k in ans.lower():
            keyword_score += 5

    total = min(length_score + clarity_score + keyword_score, 100)
    return total

# ----------------------
# SAVE INTERVIEW RESULTS
# ----------------------
def save_result(question, answer, score):
    data = {"question": question, "answer": answer, "score": score}

    if not os.path.exists("interview_history.json"):
        with open("interview_history.json", "w") as f:
            json.dump([data], f, indent=4)
    else:
        with open("interview_history.json", "r") as f:
            arr = json.load(f)
        arr.append(data)
        with open("interview_history.json", "w") as f:
            json.dump(arr, f, indent=4)

# ----------------------
# GUI SYSTEM
# ----------------------
class InterviewApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Interview Bot (Offline)")
        self.root.geometry("700x500")

        self.current_question = random.choice(QUESTIONS)

        title = tk.Label(root, text="AI Interview Bot", font=("Arial", 18, "bold"))
        title.pack(pady=10)

        self.q_label = tk.Label(root, text="Question: " + self.current_question, font=("Arial", 14))
        self.q_label.pack(pady=10)

        self.answer_box = scrolledtext.ScrolledText(root, width=70, height=10, font=("Arial", 12))
        self.answer_box.pack(pady=10)

        self.submit_btn = tk.Button(root, text="Submit Answer", font=("Arial", 14), command=self.submit_answer)
        self.submit_btn.pack(pady=10)

        self.score_label = tk.Label(root, text="", font=("Arial", 14, "bold"))
        self.score_label.pack(pady=10)

        self.next_btn = tk.Button(root, text="Next Question", font=("Arial", 14), command=self.next_question)
        self.next_btn.pack(pady=10)

    def submit_answer(self):
        ans = self.answer_box.get("1.0", tk.END).strip()
        if ans == "":
            messagebox.showwarning("Error", "Please type an answer!")
            return

        score = score_answer(ans)
        save_result(self.current_question, ans, score)

        self.score_label.config(text=f"Score: {score}/100")

    def next_question(self):
        self.answer_box.delete("1.0", tk.END)
        self.current_question = random.choice(QUESTIONS)
        self.q_label.config(text="Question: " + self.current_question)
        self.score_label.config(text="")


# ----------------------
# RUN APP
# ----------------------
root = tk.Tk()
app = InterviewApp(root)
root.mainloop()
