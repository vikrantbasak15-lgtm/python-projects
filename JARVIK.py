# JarvikUltra_TextOnly_GUI.py - Dark Mode, Expanded Text Commands, NO Voice/Speech Components
#
# PREREQUISITE: You MUST install the required libraries before running:
# pip install pyqt5 pymupdf python-dateutil
#
# To Run: python JarvikUltra_TextOnly_GUI.py

import sys
import os
import textwrap
import pathlib
import shutil
import logging
import io
import contextlib
import traceback
import math
import re

from datetime import datetime, timedelta
from dateutil import parser 

from PyQt5 import QtWidgets, QtCore, QtGui

# --- 1. DARK MODE STYLESHEET (UNCHANGED) ---

DARK_MODE_STYLESHEET = """
QWidget {
    background-color: #2b2b2b;
    color: #ffffff;
    font-size: 10pt;
}

QMainWindow, QTabWidget, QTabBar::tab, QGroupBox {
    background-color: #212121;
}

QTabWidget::pane {
    border: 1px solid #555555;
}

QTabBar::tab {
    background: #3c3c3c;
    border: 1px solid #555555;
    border-bottom-color: #212121;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    padding: 6px;
    min-width: 100px;
}

QTabBar::tab:selected, QTabBar::tab:hover {
    background: #4a4a4a;
}

QTextEdit, QLineEdit {
    background-color: #3c3c3c;
    border: 1px solid #555555;
    padding: 4px;
    color: #ffffff;
}

QPushButton {
    background-color: #555555;
    border: 1px solid #666666;
    border-radius: 4px;
    padding: 5px 15px;
    min-height: 24px;
}

QPushButton:hover {
    background-color: #666666;
}

QPushButton:pressed {
    background-color: #777777;
}

QPushButton:disabled {
    background-color: #3c3c3c;
    color: #888888;
    border: 1px solid #444444;
}

QSpinBox {
    background-color: #3c3c3c;
    border: 1px solid #555555;
    padding: 4px;
}

QMessageBox {
    background-color: #2b2b2b;
    color: #ffffff;
}
"""

# --- 2. CORE UTILITIES AND EXTERNAL LIBRARIES SETUP (REMOVED SPEECH/TTS LIBS) ---

def setup_logger():
    logger = logging.getLogger('jarvik')
    logger.setLevel(logging.DEBUG)
    if not logger.handlers:
        ch = logging.StreamHandler()
        fmt = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        ch.setFormatter(fmt)
        logger.addHandler(ch)
    return logger

logger = setup_logger()

try:
    import fitz 
except ImportError:
    fitz = None
    logger.warning("PyMuPDF (fitz) not installed. PDF features disabled.")


def create_sample_pdf_placeholder():
    import tempfile
    temp_dir = pathlib.Path(tempfile.gettempdir())
    pdf_path = temp_dir / "jarvik_sample.pdf"
    
    try:
        # Check if reportlab is available (optional dependency check)
        import importlib
        rl_pages = importlib.import_module('reportlab.lib.pagesizes')
        canvas = importlib.import_module('reportlab.pdfgen.canvas')
        letter = getattr(rl_pages, 'letter')
        
        c = canvas.Canvas(str(pdf_path), pagesize=letter)
        c.setFont('Helvetica', 12)
        c.drawString(72, 720, "Jarvik Ultra - Sample PDF")
        c.drawString(72, 700, "This is a dynamically generated example PDF for the GUI.")
        c.save()
        return str(pdf_path)
    except Exception:
        # fallback to a simple text-based placeholder file
        if not pdf_path.exists():
            pdf_path.write_text("Jarvik Ultra - Sample PDF\nThis is a text-based placeholder.")
        return str(pdf_path)


# --- 3. MODULES LOGIC (UNCHANGED) ---

def summarize_pdf(path, pages=3):
    if fitz is None:
        return "ERROR: PyMuPDF (fitz) is required for PDF functions."
    path_obj = pathlib.Path(path)
    if not path_obj.exists():
        return f'ERROR: PDF not found: {path}'
    try:
        doc = fitz.open(path)
        n = min(len(doc), pages)
        summary_parts = [f'Reading PDF: {path}  (Total pages: {len(doc)})\n']
        for i in range(n):
            page = doc.load_page(i)
            txt = page.get_text('text')
            s = '\n'.join(textwrap.wrap(txt.strip(), 200)[:8])
            summary_parts.append(f'--- Page {i+1} summary ---\n')
            summary_parts.append(s[:1000])
        return '\n'.join(summary_parts)
    except Exception as e:
        return f"\nERROR: Could not process PDF. {e}"
        
EMBEDDED_EXAMPLE_NOTES = "this is a messy note\n - point one\npoint two about project jarvik that needs cleaning.\nwhat is outlier?\nwe need to study DS."

def clean_and_format(text):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    paras = []
    cur = ''
    for l in lines:
        if len(cur) == 0:
            cur = l
        elif len(cur) < 60 and not cur.endswith('.'):
            cur += ' ' + l
        else:
            paras.append(cur); cur = l
    if cur: paras.append(cur)
    bullets = ['- ' + textwrap.fill(p, width=80) for p in paras]
    return '\n'.join(bullets)

def generate_study_plan(exam_date_str, subjects, daily_hours=3):
    try:
        exam = parser.parse(exam_date_str)
    except Exception:
        raise ValueError("Invalid date format. Use YYYY-MM-DD.")
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    days = (exam - today).days
    if days <= 0:
        raise ValueError('Exam date must be in the future.')
    subjects = [s.strip() for s in subjects if s.strip()]
    if not subjects:
        raise ValueError('Please provide at least one subject.')
    plan = []
    day = today
    for d in range(days):
        subject_index = d % len(subjects)
        s = subjects[subject_index]
        slots = [f"{s}: {daily_hours} study hours"]
        plan.append((day.strftime('%Y-%m-%d'), slots))
        day += timedelta(days=1)
    out = 'Study Plan Summary\n' + '='*30 + '\n'
    out += f'Total days until exam: {days}\nSubjects: ' + ', '.join(subjects) + '\n\n'
    out += 'Daily plan (first 7 days preview):\n'
    for d, slots in plan[:7]:
        out += d + '\n'
        for s in slots:
            out += '  - ' + s + '\n'
    out += f'\n... and continues for {days - 7} more days.'
    return out

def run_snippet(code_snippet):
    old_stdout = sys.stdout
    buf = io.StringIO()
    global_vars = {} 
    try:
        with contextlib.redirect_stdout(buf):
            exec(code_snippet, global_vars)
    except Exception as e:
        buf.write('\n--- ERROR ---\n')
        buf.write(traceback.format_exc())
    return buf.getvalue()

def organize_downloads(folder=None):
    EXT_MAP = {
        'Images': ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp'],
        'Documents': ['.pdf', '.docx', '.doc', '.txt', '.pptx', '.xlsx'],
        'Archives': ['.zip', '.rar', '.7z', '.tar', '.gz'],
        'Code': ['.py', '.js', '.java', '.c', '.cpp', '.ipynb'],
        'Installers': ['.exe', '.msi'],
        'Audio': ['.mp3', '.wav', '.m4a'],
        'Video': ['.mp4', '.mkv', '.avi']
    }
    if folder is None:
        folder_path = pathlib.Path.home() / 'Downloads'
    else:
        folder_path = pathlib.Path(folder)
    if not folder_path.exists():
        return f'ERROR: Folder not found: {folder_path}'
    output = [f"Organizing files in: {folder_path}"]
    moved_count = 0
    for fpath in folder_path.iterdir():
        if fpath.is_dir(): continue
        ext = fpath.suffix.lower()
        moved = False
        for cat, exts in EXT_MAP.items():
            if ext in exts:
                dest = folder_path / cat
                dest.mkdir(exist_ok=True)
                shutil.move(str(fpath), str(dest / fpath.name))
                moved = True
                output.append(f'Moved {fpath.name} -> {dest.name}')
                moved_count += 1
                break
        if not moved:
            dest = folder_path / 'Others'
            dest.mkdir(exist_ok=True)
            shutil.move(str(fpath), str(dest / fpath.name))
            output.append(f'Moved {fpath.name} -> Others')
            moved_count += 1
    output.append(f"Finished organizing. Total files moved/sorted: {moved_count}")
    return '\n'.join(output)


# --- 4. COMMAND LOGIC (MODIFIED FOR TEXT-ONLY) ---

def process_command(text, window_instance):
    text = text.lower()
    
    # 1. New Basic Commands (No Tab Switching)
    if any(keyword in text for keyword in ["hello", "hi", "hey", "greetings"]) and "jarvik" in text:
        return "GREETING: Hello! I'm Jarvik Ultra. Ready for your next command."
    
    elif "what time is it" in text or "what is the time" in text:
        now = datetime.now()
        return f"TIME: The current time is {now.strftime('%I:%M %p')}."
        
    elif "what is today's date" in text or "what is the date" in text:
        today = datetime.now()
        return f"DATE: Today's date is {today.strftime('%A, %B %d, %Y')}."
        
    elif "clear log" in text or "clear output" in text or "clear screen" in text:
        return "SYSTEM_COMMAND: CLEAR_LOG"

    # 2. Execution Commands (With Tab Switching)
    
    elif "summarize pdf" in text:
        path = window_instance.pdf_path_input.text()
        result = summarize_pdf(path)
        window_instance.tab_widget.setCurrentIndex(0) 
        return f"EXECUTING: Summarize PDF. Result:\n{result}"
    
    elif "clean my notes" in text:
        notes_text = window_instance.notes_input_area.toPlainText() or EMBEDDED_EXAMPLE_NOTES
        result = clean_and_format(notes_text)
        window_instance.tab_widget.setCurrentIndex(1) 
        return f"EXECUTING: Clean Notes. Result:\n{result}"
        
    elif "organize files" in text or "clean my folder" in text:
        folder = window_instance.file_folder_input.text().strip() or None
        result = organize_downloads(folder)
        window_instance.tab_widget.setCurrentIndex(3) 
        return f"EXECUTING: File Organizer. Result:\n{result}"

    elif "run code" in text or "execute code" in text:
        snippet = window_instance.code_input_area.toPlainText().strip() or "print('No snippet found.')"
        result = run_snippet(snippet)
        window_instance.tab_widget.setCurrentIndex(3) 
        return f"EXECUTING: Run Snippet. Output:\n{result}"

    # 3. Help Command
    elif "what can you do" in text or "help me" in text:
        return (
            "ASSISTANT HELP: I can summarize PDF, clean notes, generate a study plan, organize files, and run code snippets. "
            "I can also tell you the time and date. Try asking for help on a specific module."
        )
        
    else:
        return f"I didn't recognize that command. Try 'What can you do?'"


# --- 5. GUI IMPLEMENTATION (Class JarvikWindow - REMOVED VOICE/TTS) ---

class JarvikWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Jarvik Ultra - Text-Only Desktop Assistant')
        self.setGeometry(100, 100, 1000, 700)
        
        self.setStyleSheet(DARK_MODE_STYLESHEET)
        
        # No voice/TTS threads or workers needed
        
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QtWidgets.QVBoxLayout(central_widget)
        
        header_label = QtWidgets.QLabel("🤖 Jarvik Ultra - Text-Only Edition")
        header_label.setFont(QtGui.QFont('Arial', 16, QtGui.QFont.Bold))
        header_label.setAlignment(QtCore.Qt.AlignCenter)
        main_layout.addWidget(header_label)
        
        self.tab_widget = QtWidgets.QTabWidget()
        main_layout.addWidget(self.tab_widget)
        
        self._setup_pdf_tab()
        self._setup_notes_tab()
        self._setup_scheduler_tab()
        self._setup_tools_tab()
        self._setup_command_tab() # Renamed and simplified tab
        
        self.statusBar().showMessage("Text Assistant Ready.")
        logger.info("GUI started.")

    # Removed: speak, _initialize_tts_props, closeEvent

    # --- Tab Setups (Minimized for brevity) ---
    def _setup_pdf_tab(self):
        tab = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(tab)
        input_group = QtWidgets.QGroupBox("PDF File Selection")
        input_layout = QtWidgets.QHBoxLayout(input_group)
        self.pdf_path_input = QtWidgets.QLineEdit(create_sample_pdf_placeholder())
        input_layout.addWidget(self.pdf_path_input)
        browse_btn = QtWidgets.QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_pdf)
        input_layout.addWidget(browse_btn)
        summarize_btn = QtWidgets.QPushButton("Summarize (First 3 Pages)")
        summarize_btn.clicked.connect(self._run_pdf_summarizer)
        input_layout.addWidget(summarize_btn)
        layout.addWidget(input_group)
        output_group = QtWidgets.QGroupBox("Summary Output")
        output_layout = QtWidgets.QVBoxLayout(output_group)
        self.pdf_output_area = QtWidgets.QTextEdit()
        self.pdf_output_area.setReadOnly(True)
        output_layout.addWidget(self.pdf_output_area)
        layout.addWidget(output_group)
        self.tab_widget.addTab(tab, "📚 PDF Reader")
        
    def _browse_pdf(self):
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Select PDF File", "", "PDF Files (*.pdf);*All Files (*.*)")
        if file_path: self.pdf_path_input.setText(file_path)

    def _run_pdf_summarizer(self):
        path = self.pdf_path_input.text()
        self.pdf_output_area.clear()
        self.statusBar().showMessage(f"Processing PDF: {path}...")
        output = summarize_pdf(path)
        self.pdf_output_area.setText(output)
        self.statusBar().showMessage("PDF summary complete." if "ERROR" not in output else "PDF summary failed.")

    def _setup_notes_tab(self):
        tab = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(tab)
        input_group = QtWidgets.QGroupBox("Paste Messy Notes / Text")
        input_layout = QtWidgets.QVBoxLayout(input_group)
        load_example_btn = QtWidgets.QPushButton("Load Example Notes")
        load_example_btn.clicked.connect(self._load_example_notes)
        input_layout.addWidget(load_example_btn)
        self.notes_input_area = QtWidgets.QTextEdit()
        input_layout.addWidget(self.notes_input_area)
        clean_btn = QtWidgets.QPushButton("🧹 Clean and Format Notes")
        clean_btn.clicked.connect(self._run_notes_cleaner)
        input_layout.addWidget(clean_btn)
        layout.addWidget(input_group)
        output_group = QtWidgets.QGroupBox("Cleaned / Formatted Notes")
        output_layout = QtWidgets.QVBoxLayout(output_group)
        self.notes_output_area = QtWidgets.QTextEdit()
        self.notes_output_area.setReadOnly(True)
        output_layout.addWidget(self.notes_output_area)
        copy_btn = QtWidgets.QPushButton("📋 Copy to Clipboard")
        copy_btn.clicked.connect(self._copy_notes_output)
        output_layout.addWidget(copy_btn)
        layout.addWidget(output_group)
        self.tab_widget.addTab(tab, "📝 Notes Cleaner")

    def _load_example_notes(self):
        self.notes_input_area.setText(EMBEDDED_EXAMPLE_NOTES)
        self.statusBar().showMessage("Example notes loaded.")

    def _run_notes_cleaner(self):
        input_text = self.notes_input_area.toPlainText()
        if not input_text.strip():
            self.notes_output_area.setText("Please paste notes into the input area first.")
            return
        self.statusBar().showMessage("Cleaning and formatting notes...")
        try:
            cleaned_text = clean_and_format(input_text)
            self.notes_output_area.setText(cleaned_text)
            self.statusBar().showMessage("Notes cleaning complete.")
        except Exception as e:
            self.notes_output_area.setText(f"Error cleaning notes: {e}")
            self.statusBar().showMessage("Notes cleaning failed.")

    def _copy_notes_output(self):
        text = self.notes_output_area.toPlainText()
        if text:
            QtWidgets.QApplication.clipboard().setText(text)
            self.statusBar().showMessage("Cleaned notes copied to clipboard.")
        else:
            self.statusBar().showMessage("Nothing to copy.")

    def _setup_scheduler_tab(self):
        tab = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(tab)
        input_group = QtWidgets.QGroupBox("Study Plan Generator")
        form_layout = QtWidgets.QFormLayout(input_group)
        self.exam_date_input = QtWidgets.QLineEdit("2025-12-20")
        self.subjects_input = QtWidgets.QLineEdit("Math, Physics, Chemistry")
        self.daily_hours_input = QtWidgets.QSpinBox()
        self.daily_hours_input.setRange(1, 10)
        self.daily_hours_input.setValue(3)
        form_layout.addRow("Exam Date (YYYY-MM-DD):", self.exam_date_input)
        form_layout.addRow("Subjects (comma-separated):", self.subjects_input)
        form_layout.addRow("Daily Study Hours:", self.daily_hours_input)
        generate_btn = QtWidgets.QPushButton("📅 Generate Study Plan")
        generate_btn.clicked.connect(self._run_scheduler)
        form_layout.addRow(generate_btn)
        layout.addWidget(input_group)
        output_group = QtWidgets.QGroupBox("Generated Plan")
        output_layout = QtWidgets.QVBoxLayout(output_group)
        self.plan_output_area = QtWidgets.QTextEdit()
        self.plan_output_area.setReadOnly(True)
        output_layout.addWidget(self.plan_output_area)
        layout.addWidget(output_group)
        self.tab_widget.addTab(tab, "📅 Study Scheduler")

    def _run_scheduler(self):
        exam_date_str = self.exam_date_input.text()
        subjects_str = self.subjects_input.text()
        daily_hours = self.daily_hours_input.value()
        if not exam_date_str or not subjects_str:
            self.plan_output_area.setText("Please enter an exam date and subjects.")
            return
        self.statusBar().showMessage("Generating study plan...")
        try:
            subjects = [s.strip() for s in subjects_str.split(',') if s.strip()]
            plan = generate_study_plan(exam_date_str, subjects, daily_hours)
            self.plan_output_area.setText(plan)
            self.statusBar().showMessage("Study plan generated successfully.")
        except Exception as e:
            self.plan_output_area.setText(f"Failed to generate plan: {e}")
            self.statusBar().showMessage("Study plan generation failed.")

    def _setup_tools_tab(self):
        tab = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(tab)
        file_group = QtWidgets.QGroupBox("📂 File Organizer")
        file_layout = QtWidgets.QHBoxLayout(file_group)
        self.file_folder_input = QtWidgets.QLineEdit()
        self.file_folder_input.setPlaceholderText(f"Folder to organize (Leave blank for {pathlib.Path.home() / 'Downloads'})")
        file_layout.addWidget(self.file_folder_input)
        browse_folder_btn = QtWidgets.QPushButton("Browse Folder...")
        browse_folder_btn.clicked.connect(self._browse_folder)
        file_layout.addWidget(browse_folder_btn)
        organize_btn = QtWidgets.QPushButton("⚡ Organize Folder")
        organize_btn.clicked.connect(self._run_file_organizer)
        file_layout.addWidget(organize_btn)
        layout.addWidget(file_group)
        code_group = QtWidgets.QGroupBox("💻 Code Helper (Python Snippet)")
        code_layout = QtWidgets.QVBoxLayout(code_group)
        self.code_input_area = QtWidgets.QTextEdit()
        self.code_input_area.setPlaceholderText("Enter Python code snippet here (e.g., 'print(5 + 5)')")
        self.code_input_area.setFixedHeight(80)
        run_code_btn = QtWidgets.QPushButton("▶️ Run Snippet")
        run_code_btn.clicked.connect(self._run_code_helper)
        self.code_output_area = QtWidgets.QTextEdit()
        self.code_output_area.setReadOnly(True)
        self.code_output_area.setPlaceholderText("Code output will appear here.")
        self.code_output_area.setFixedHeight(80)
        code_layout.addWidget(self.code_input_area)
        code_layout.addWidget(run_code_btn)
        code_layout.addWidget(self.code_output_area)
        layout.addWidget(code_group)
        layout.addStretch(1)
        self.tab_widget.addTab(tab, "🛠️ Utility Tools")

    def _browse_folder(self):
        folder_path = QtWidgets.QFileDialog.getExistingDirectory(self, "Select Folder to Organize", str(pathlib.Path.home()))
        if folder_path: self.file_folder_input.setText(folder_path)

    def _run_file_organizer(self):
        folder = self.file_folder_input.text().strip() or None
        self.statusBar().showMessage(f"Organizing folder: {folder or 'Downloads'}...")
        output = organize_downloads(folder)
        msg = QtWidgets.QMessageBox()
        msg.setWindowTitle("File Organizer Result")
        msg.setText("File organization complete.")
        msg.setDetailedText(output)
        msg.setIcon(QtWidgets.QMessageBox.Information)
        msg.setStyleSheet(DARK_MODE_STYLESHEET)
        msg.exec_()
        self.statusBar().showMessage("File organization finished.")

    def _run_code_helper(self):
        code_snippet = self.code_input_area.toPlainText().strip()
        if not code_snippet:
            self.code_output_area.setText("Please enter a snippet.")
            return
        self.statusBar().showMessage("Running Python snippet...")
        try:
            result = run_snippet(code_snippet)
            self.code_output_area.setText(result)
            self.statusBar().showMessage("Snippet execution complete.")
        except Exception as e:
            self.code_output_area.setText(f"Internal Error: {e}")
            self.statusBar().showMessage("Snippet execution failed.")
            
    # --- COMMAND TAB SETUP (SIMPLIFIED VOICE/TEXT TAB) ---
    def _setup_command_tab(self):
        tab = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(tab)
        
        text_group = QtWidgets.QGroupBox("⌨️ Command Input")
        text_layout = QtWidgets.QHBoxLayout(text_group)
        self.command_text_input = QtWidgets.QLineEdit()
        self.command_text_input.setPlaceholderText("Type a command, e.g., 'Hi Jarvik' or 'What time is it?'")
        self.command_text_input.returnPressed.connect(self._process_command) 
        text_layout.addWidget(self.command_text_input)
        
        self.process_btn = QtWidgets.QPushButton("Execute Command")
        self.process_btn.clicked.connect(self._process_command)
        text_layout.addWidget(self.process_btn)
        
        layout.addWidget(text_group)
        
        output_group = QtWidgets.QGroupBox("Assistant Log")
        output_layout = QtWidgets.QVBoxLayout(output_group)
        
        self.log_area = QtWidgets.QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setText("Text Assistant Ready. Type 'What can you do?' for command help.")
        output_layout.addWidget(self.log_area)
        
        layout.addWidget(output_group)
        self.tab_widget.addTab(tab, "💬 Commands & Log")

    def _log(self, message):
        """Appends a timestamped message to the log area."""
        timestamp = datetime.now().strftime("[%H:%M:%S]")
        self.log_area.append(f"{timestamp} {message}")
        self.log_area.verticalScrollBar().setValue(self.log_area.verticalScrollBar().maximum())

    def _clear_log(self):
        """Helper method to clear the log output."""
        self.log_area.clear()
        self._log("Log cleared by command.")
        self.statusBar().showMessage("Log cleared.")

    # Slot for text input feature
    def _process_command(self):
        text = self.command_text_input.text().strip()
        if not text:
            self.statusBar().showMessage("Please type a command first.")
            return
            
        self._log(f"YOU TYPED: {text}")
        
        # Process the command
        response = process_command(text, self)

        # SPECIAL HANDLER for CLEAR_LOG
        if response == "SYSTEM_COMMAND: CLEAR_LOG":
            self._clear_log()
            self.command_text_input.clear()
            return
        
        # Display the result
        self._log(f"ASSISTANT: {response}")
        
        self.command_text_input.clear()


# --- 6. MAIN EXECUTION ---

def main():
    """Initializes and runs the PyQt5 application."""
    app = QtWidgets.QApplication(sys.argv)
    
    w = JarvikWindow()
    w.show()
    
    if fitz is None:
        QtWidgets.QMessageBox.warning(
            w,
            "Missing Dependency",
            "PyMuPDF (fitz) is required for PDF functions and is not installed. PDF Reader tab will not work."
        )
        
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()