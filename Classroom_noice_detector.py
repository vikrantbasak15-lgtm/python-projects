"""
advanced_noise_detector.py

Advanced AI Classroom Noise Level Detector (offline)

Features:
- Microphone selector
- Live dB-ish meter
- Live plot of recent audio levels
- Save recordings (WAV)
- Trend detection (becoming louder / steady / quieter)
- ML classifier (quiet / discussion / chaos) using local features
- CSV logging of detections
- Offline, no API required

Run:
  pip install sounddevice soundfile numpy matplotlib scipy scikit-learn
  python advanced_noise_detector.py
"""

import sounddevice as sd
import numpy as np
import soundfile as sf
import queue
import threading
import time
import datetime
import os
import csv
from collections import deque

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# plotting
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# ML
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

# signal processing
from scipy.signal import windows

# -----------------------
# Settings
# -----------------------
SAMPLE_RATE = 22050    # common rate
FRAME_DURATION = 0.3   # seconds per analysis frame
FRAME_SAMPLES = int(SAMPLE_RATE * FRAME_DURATION)
PLOT_SECONDS = 30      # how many seconds to show in the graph
PLOT_POINTS = int(PLOT_SECONDS / FRAME_DURATION)

SILENT_THRESHOLD = 0.02   # heuristics for initial labeling (RMS)
LOUD_THRESHOLD = 0.18

LOG_CSV = "noise_log.csv"
RECORDINGS_DIR = "recordings"
os.makedirs(RECORDINGS_DIR, exist_ok=True)

# -----------------------
# Feature extraction
# -----------------------
def rms(arr):
    return np.sqrt(np.mean(arr**2))

def zcr(arr):
    # zero-crossing rate
    return ((arr[:-1] * arr[1:]) < 0).sum() / len(arr)

def spectral_centroid(arr, sr=SAMPLE_RATE):
    mag = np.abs(np.fft.rfft(arr))
    freqs = np.fft.rfftfreq(len(arr), 1/sr)
    if mag.sum() == 0:
        return 0.0
    return np.sum(freqs * mag) / np.sum(mag)

def spectral_bandwidth(arr, sr=SAMPLE_RATE):
    mag = np.abs(np.fft.rfft(arr))
    freqs = np.fft.rfftfreq(len(arr), 1/sr)
    if mag.sum() == 0:
        return 0.0
    centroid = spectral_centroid(arr, sr)
    return np.sqrt(np.sum(((freqs - centroid)**2) * mag) / np.sum(mag))

def compute_features(frame):
    # frame is 1D numpy float32
    f = {}
    f['rms'] = rms(frame)
    f['zcr'] = zcr(frame)
    f['centroid'] = spectral_centroid(frame)
    f['bandwidth'] = spectral_bandwidth(frame)
    return f

# -----------------------
# Simple heuristic labeler (for initial training)
# -----------------------
def heuristic_label(rms_val):
    if rms_val < SILENT_THRESHOLD:
        return 0  # quiet
    elif rms_val < LOUD_THRESHOLD:
        return 1  # discussion
    else:
        return 2  # chaos

LABEL_NAMES = {0:"quiet", 1:"discussion", 2:"chaos"}

# -----------------------
# Recorder & processing thread
# -----------------------
class AudioProcessor:
    def __init__(self, device=None, samplerate=SAMPLE_RATE, channels=1):
        self.device = device
        self.samplerate = samplerate
        self.channels = channels
        self.stream = None
        self.q = queue.Queue()
        self.running = False
        self.buffer = deque(maxlen=int(10 * samplerate))  # rolling raw audio buffer
        self.frame_queue = queue.Queue()  # frames for saving if requested

    def start(self):
        self.running = True
        self.stream = sd.InputStream(device=self.device, channels=self.channels,
                                     samplerate=self.samplerate, callback=self._callback,
                                     blocksize=FRAME_SAMPLES)
        self.stream.start()

    def stop(self):
        self.running = False
        if self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass
            self.stream = None

    def _callback(self, indata, frames, time_info, status):
        if status:
            print("Stream status:", status)
        data = indata[:,0].copy().astype(np.float32)
        # push to raw buffer
        self.buffer.extend(data.tolist())
        # accumulate frames for processing: when buffer >= FRAME_SAMPLES produce a frame
        if len(self.buffer) >= FRAME_SAMPLES:
            # pop newest FRAME_SAMPLES
            arr = np.array([self.buffer.popleft() for _ in range(FRAME_SAMPLES)], dtype=np.float32)
            # apply window
            arr = arr * windows.hann(len(arr))
            # put into processing queue
            self.q.put(arr)
            # also queue for potential recording
            self.frame_queue.put(arr.copy())

# -----------------------
# Trend detector
# -----------------------
def detect_trend(values):
    # values: deque of recent rms values
    # compute simple linear slope
    if len(values) < 5:
        return "steady"
    x = np.arange(len(values))
    y = np.array(values)
    # linear regression slope
    A = np.vstack([x, np.ones(len(x))]).T
    m, c = np.linalg.lstsq(A, y, rcond=None)[0]
    if m > 0.0008:
        return "becoming louder"
    if m < -0.0008:
        return "getting quieter"
    return "steady"

# -----------------------
# ML Classifier wrapper
# -----------------------
class MLClassifier:
    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=60, random_state=42)
        self.trained = False

    def initial_train(self, X, y):
        if len(X) < 10:
            return
        self.model.fit(X, y)
        self.trained = True

    def predict(self, feat_vector):
        if not self.trained:
            # fall back to heuristic
            return heuristic_label(feat_vector[0])
        return int(self.model.predict([feat_vector])[0])

    def retrain(self, X, y):
        self.initial_train(X, y)

# -----------------------
# GUI App
# -----------------------
class NoiseApp:
    def __init__(self, master):
        self.master = master
        master.title("Advanced Classroom Noise Detector")
        master.geometry("1000x640")

        # top controls
        topfrm = ttk.Frame(master, padding=8)
        topfrm.pack(fill="x")
        ttk.Label(topfrm, text="Microphone:").pack(side="left")
        self.device_combo = ttk.Combobox(topfrm, values=self.list_input_devices(), state="readonly", width=60)
        self.device_combo.pack(side="left", padx=8)
        if self.device_combo['values']:
            self.device_combo.current(0)

        ttk.Button(topfrm, text="Start", command=self.start).pack(side="left", padx=6)
        ttk.Button(topfrm, text="Stop", command=self.stop).pack(side="left", padx=6)
        ttk.Button(topfrm, text="Save Recording", command=self.save_recording).pack(side="left", padx=6)
        ttk.Button(topfrm, text="Retrain Classifier (manual labels)", command=self.manual_retrain).pack(side="left", padx=6)

        ttk.Label(topfrm, text="Log CSV:").pack(side="left", padx=(20,4))
        self.log_label = ttk.Label(topfrm, text=LOG_CSV)
        self.log_label.pack(side="left")

        # middle: meter + stats
        midfrm = ttk.Frame(master, padding=8)
        midfrm.pack(fill="x")
        self.level_label = tk.Label(midfrm, text="--- dB", font=("Arial", 34))
        self.level_label.pack(side="left", padx=16)

        self.status_label = tk.Label(midfrm, text="Status: idle", font=("Arial", 16))
        self.status_label.pack(side="left", padx=18)

        # trend label
        self.trend_label = tk.Label(midfrm, text="Trend: -", font=("Arial", 14))
        self.trend_label.pack(side="left", padx=18)

        # classifier label
        self.class_label = tk.Label(midfrm, text="Class: -", font=("Arial", 14))
        self.class_label.pack(side="left", padx=18)

        # plot area
        fig = Figure(figsize=(10,4), dpi=100)
        self.ax = fig.add_subplot(111)
        self.ax.set_title("Noise level (approx RMS over time)")
        self.ax.set_ylim(0, 0.4)
        self.ax.set_xlabel("Time (frames)")
        self.ax.set_ylabel("RMS")
        self.line, = self.ax.plot([], [], lw=1)

        canvas = FigureCanvasTkAgg(fig, master)
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)
        self.canvas = canvas

        # internals
        self.processor = None
        self.running = False
        self.rms_deque = deque(maxlen=PLOT_POINTS)
        self.time_deque = deque(maxlen=PLOT_POINTS)
        self.feature_history = []  # list of feature vectors
        self.label_history = []    # heuristic labels for training
        self.csv_lock = threading.Lock()

        self.ml = MLClassifier()

        # try initial training using rule labels (collect small batch)
        self.collect_initial_data = True
        self.initial_collect_count = 50
        self.collected = 0

        # background thread to consume frames
        self.bg_thread = None

    def list_input_devices(self):
        devs = sd.query_devices()
        inp = []
        for i,d in enumerate(devs):
            if d['max_input_channels'] > 0:
                inp.append(f"{i}: {d['name']}")
        return inp

    def start(self):
        if self.running:
            return
        sel = self.device_combo.get()
        if not sel:
            messagebox.showwarning("No device", "Select a microphone device first.")
            return
        dev_index = int(sel.split(":",1)[0])
        self.processor = AudioProcessor(device=dev_index, samplerate=SAMPLE_RATE)
        try:
            self.processor.start()
        except Exception as e:
            messagebox.showerror("Failed to start", str(e))
            return
        self.running = True
        self.status_label.config(text="Status: listening")
        # reset buffers
        self.rms_deque.clear()
        self.time_deque.clear()
        self.feature_history.clear()
        self.label_history.clear()
        self.collected = 0
        self.bg_thread = threading.Thread(target=self._background_loop, daemon=True)
        self.bg_thread.start()

    def stop(self):
        if not self.running:
            return
        self.running = False
        if self.processor:
            self.processor.stop()
        self.status_label.config(text="Status: stopped")
        # try to train if we have collected some data
        if self.collect_initial_data and len(self.feature_history) >= 20:
            X = np.array(self.feature_history)
            y = np.array(self.label_history)
            self.ml.initial_train(X,y)
            self.status_label.config(text="Status: stopped (classifier trained)")

    def _background_loop(self):
        while self.running:
            try:
                frame = self.processor.q.get(timeout=1.0)
            except queue.Empty:
                continue
            # compute features
            feats = compute_features(frame)
            rms_val = feats['rms']
            self.feature_history.append([feats['rms'], feats['zcr'], feats['centroid'], feats['bandwidth']])
            label = heuristic_label(feats['rms'])
            self.label_history.append(label)

            # add to plot data
            self.rms_deque.append(rms_val)
            self.time_deque.append(time.time())

            # update trend / classifier / UI
            trend = detect_trend(self.rms_deque)
            pred = self.ml.predict([feats['rms'], feats['zcr'], feats['centroid'], feats['bandwidth']]) if self.ml.trained else label

            # update plot and labels on main thread
            self.master.after(0, self.update_ui, rms_val, trend, pred)

            # CSV logging (non-blocking)
            threading.Thread(target=self.log_csv_line, args=(time.time(), rms_val, pred, trend), daemon=True).start()

            # initial collection & training
            if self.collect_initial_data:
                self.collected += 1
                if self.collected >= self.initial_collect_count:
                    X = np.array(self.feature_history)
                    y = np.array(self.label_history)
                    try:
                        self.ml.initial_train(X, y)
                        self.master.after(0, lambda: self.status_label.config(text="Classifier trained (auto)."))
                        self.collect_initial_data = False
                    except Exception as e:
                        print("ML train failed:", e)

        # clean stop
        if self.processor:
            self.processor.stop()

    def update_ui(self, rms_val, trend, pred):
        self.level_label.config(text=f"{rms_val:.3f}")
        color = "#00cc00" if pred==0 else ("#ffcc00" if pred==1 else "#ff3333")
        self.level_label.config(fg=color)
        self.trend_label.config(text=f"Trend: {trend}")
        self.class_label.config(text=f"Class: {LABEL_NAMES.get(pred,'-')}")
        # update plot
        ys = list(self.rms_deque)
        xs = np.arange(len(ys))
        self.line.set_data(xs, ys)
        # adjust y-limit mildly
        if ys:
            ymax = max(0.4, max(ys)*1.5)
            self.ax.set_ylim(0, ymax)
        self.ax.set_xlim(0, PLOT_POINTS)
        self.canvas.draw()

    def log_csv_line(self, ts, rms_val, pred, trend):
        with self.csv_lock:
            write_header = not os.path.exists(LOG_CSV)
            with open(LOG_CSV, "a", newline="") as f:
                w = csv.writer(f)
                if write_header:
                    w.writerow(["timestamp", "rms", "pred_label", "pred_name", "trend"])
                w.writerow([datetime.datetime.fromtimestamp(ts).isoformat(), f"{rms_val:.6f}", pred, LABEL_NAMES.get(pred,"-"), trend])

    def save_recording(self):
        if not self.processor:
            messagebox.showwarning("Not running", "Start listening before saving a recording.")
            return
        # gather frames from frame_queue into one file (a few seconds)
        frames = []
        while not self.processor.frame_queue.empty():
            try:
                frames.append(self.processor.frame_queue.get_nowait())
            except queue.Empty:
                break
        if not frames:
            messagebox.showwarning("No data", "No audio frames available to save.")
            return
        data = np.concatenate(frames, axis=0)
        # ask filename
        default_name = datetime.datetime.now().strftime("rec_%Y%m%d_%H%M%S.wav")
        path = filedialog.asksaveasfilename(defaultextension=".wav", initialfile=default_name, filetypes=[("WAV file","*.wav")], initialdir=RECORDINGS_DIR)
        if not path:
            return
        try:
            sf.write(path, data, SAMPLE_RATE)
            messagebox.showinfo("Saved", f"Recording saved to {path}")
        except Exception as e:
            messagebox.showerror("Save failed", str(e))

    def manual_retrain(self):
        # Allow user to label recent frames manually: simple dialog to label as quiet/discussion/chaos
        if not self.feature_history:
            messagebox.showwarning("No data", "No feature history available to retrain.")
            return
        def do_retrain(label):
            y = [label] * len(self.feature_history)
            X = np.array(self.feature_history)
            try:
                self.ml.retrain(X, y)
                messagebox.showinfo("Retrained", "Classifier retrained with manual labels.")
            except Exception as e:
                messagebox.showerror("Fail", str(e))
            dlg.destroy()

        dlg = tk.Toplevel(self.master)
        dlg.title("Manual Retrain")
        ttk.Label(dlg, text="Label all collected frames as:").pack(padx=8, pady=8)
        ttk.Button(dlg, text="Quiet", command=lambda: do_retrain(0)).pack(fill="x", padx=12, pady=4)
        ttk.Button(dlg, text="Discussion", command=lambda: do_retrain(1)).pack(fill="x", padx=12, pady=4)
        ttk.Button(dlg, text="Chaos", command=lambda: do_retrain(2)).pack(fill="x", padx=12, pady=4)

# -----------------------
# Run App
# -----------------------
def main():
    root = tk.Tk()
    app = NoiseApp(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (app.stop(), root.destroy()))
    root.mainloop()

if __name__ == "__main__":
    main()
