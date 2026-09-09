"""
Password Manager (AES-encrypted vault) - single file

Features:
 - Create/Open encrypted vault files (.vault)
 - Add / Edit / Delete entries (name, username, password, notes)
 - Generate secure passwords
 - Copy username/password to clipboard
 - Change master password (re-encrypts vault)
 - Export/Import vault JSON (decrypted/encrypted)
 - Uses PBKDF2 (salted) to derive key from master password and Fernet for AES+HMAC

Dependencies:
pip install cryptography pyperclip
"""

import json
import os
import sys
import time
import base64
import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox, scrolledtext
from datetime import datetime
import secrets
import pyperclip

# cryptography imports
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
from cryptography.fernet import Fernet

# ---------- Config ----------
MAGIC = b"PMV1"            # file header
SALT_SIZE = 16             # bytes
KDF_ITERS = 300_000       # PBKDF2 rounds (good balance)
VAULT_EXT = ".vault"
AUTO_SAVE = True
# ---------------------------

# ---------- Crypto helpers ----------
def derive_key(password: str, salt: bytes) -> bytes:
    """
    Derive a key suitable for Fernet (32 urlsafe bytes) from a password and salt.
    """
    password_bytes = password.encode("utf-8")
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=KDF_ITERS,
        backend=default_backend()
    )
    key = kdf.derive(password_bytes)
    return base64.urlsafe_b64encode(key)  # Fernet expects base64 urlsafe key

def encrypt_vault_json(vault_dict: dict, password: str) -> bytes:
    """
    Returns bytes to write to disk: MAGIC + salt + ciphertext
    """
    salt = os.urandom(SALT_SIZE)
    key = derive_key(password, salt)
    f = Fernet(key)
    plaintext = json.dumps(vault_dict, ensure_ascii=False).encode("utf-8")
    token = f.encrypt(plaintext)
    return MAGIC + salt + token

def decrypt_vault_bytes(data: bytes, password: str) -> dict:
    """
    Given vault bytes (MAGIC + salt + token) and password, return dict.
    Raises Exception on bad password or corrupted file.
    """
    if not data.startswith(MAGIC):
        raise ValueError("Not a valid vault file (MAGIC mismatch).")
    salt = data[len(MAGIC): len(MAGIC) + SALT_SIZE]
    token = data[len(MAGIC) + SALT_SIZE:]
    key = derive_key(password, salt)
    f = Fernet(key)
    plaintext = f.decrypt(token)  # may raise InvalidToken
    return json.loads(plaintext.decode("utf-8"))

# ---------- Vault structure ----------
def new_empty_vault():
    return {
        "meta": {
            "created": datetime.utcnow().isoformat() + "Z",
            "version": 1
        },
        "entries": []  # each entry: id, name, username, password, notes, created, updated
    }

def make_entry(name, username, password, notes=""):
    return {
        "id": secrets.token_hex(8),
        "name": name,
        "username": username,
        "password": password,
        "notes": notes,
        "created": datetime.utcnow().isoformat() + "Z",
        "updated": datetime.utcnow().isoformat() + "Z"
    }

# ---------- Password generator ----------
def generate_password(length=16, use_upper=True, use_digits=True, use_symbols=True):
    alphabet = list("abcdefghijklmnopqrstuvwxyz")
    if use_upper:
        alphabet += list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    if use_digits:
        alphabet += list("0123456789")
    if use_symbols:
        alphabet += list("!@#$%^&*()-_=+[]{};:,.<>?")
    if not alphabet:
        alphabet = list("abcdefghijklmnopqrstuvwxyz")
    # ensure at least one char from each requested set for strength
    while True:
        pwd = ''.join(secrets.choice(alphabet) for _ in range(max(4, length)))
        # quick checks
        if use_upper and not any(c.isupper() for c in pwd): continue
        if use_digits and not any(c.isdigit() for c in pwd): continue
        if use_symbols and not any(c in "!@#$%^&*()-_=+[]{};:,.<>?" for c in pwd): continue
        return pwd

# ---------- Simple storage helpers ----------
def save_vault_file(path, vault_dict, password):
    data = encrypt_vault_json(vault_dict, password)
    with open(path, "wb") as f:
        f.write(data)

def load_vault_file(path, password):
    with open(path, "rb") as f:
        data = f.read()
    return decrypt_vault_bytes(data, password)

# ---------- GUI ----------
class PasswordManagerApp:
    def __init__(self, root):
        self.root = root
        root.title("Password Manager (Encrypted Vault)")
        root.geometry("950x600")
        self.vault = new_empty_vault()
        self.vault_path = None
        self.master_password = None
        self.modified = False

        self.build_ui()
        self.update_entry_list()

    def build_ui(self):
        # menu
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New Vault", command=self.new_vault)
        file_menu.add_command(label="Open Vault...", command=self.open_vault)
        file_menu.add_command(label="Save Vault", command=self.save_vault)
        file_menu.add_separator()
        file_menu.add_command(label="Change Master Password", command=self.change_master_password)
        file_menu.add_separator()
        file_menu.add_command(label="Export (decrypted JSON)...", command=self.export_json)
        file_menu.add_command(label="Import (replace vault from JSON)...", command=self.import_json)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_exit)
        menubar.add_cascade(label="File", menu=file_menu)
        self.root.config(menu=menubar)

        # top frame: search & buttons
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Search:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.update_entry_list())
        search = ttk.Entry(top, textvariable=self.search_var, width=30)
        search.pack(side="left", padx=6)
        ttk.Button(top, text="Add Entry", command=self.add_entry_dialog).pack(side="left", padx=6)
        ttk.Button(top, text="Generate Password", command=self.generate_password_dialog).pack(side="left", padx=6)
        ttk.Button(top, text="Lock Vault", command=self.lock_vault).pack(side="right", padx=6)

        main = ttk.Frame(self.root, padding=8)
        main.pack(fill="both", expand=True)

        # Left: listbox of entries
        left = ttk.Frame(main)
        left.pack(side="left", fill="y")
        self.listbox = tk.Listbox(left, width=36, activestyle="dotbox")
        self.listbox.pack(fill="y", expand=True, side="left")
        self.listbox.bind("<<ListboxSelect>>", lambda e: self.show_selected_entry())
        scrollbar = ttk.Scrollbar(left, command=self.listbox.yview)
        scrollbar.pack(side="left", fill="y")
        self.listbox.config(yscrollcommand=scrollbar.set)

        # Right: details
        right = ttk.Frame(main)
        right.pack(side="left", fill="both", expand=True, padx=12)

        # name
        ttk.Label(right, text="Name / Title:").pack(anchor="w")
        self.name_var = tk.StringVar()
        ttk.Entry(right, textvariable=self.name_var).pack(fill="x")

        ttk.Label(right, text="Username / Email:").pack(anchor="w", pady=(8,0))
        self.user_var = tk.StringVar()
        ttk.Entry(right, textvariable=self.user_var).pack(fill="x")

        ttk.Label(right, text="Password:").pack(anchor="w", pady=(8,0))
        pwfrm = ttk.Frame(right)
        pwfrm.pack(fill="x")
        self.pw_var = tk.StringVar()
        self.pw_entry = ttk.Entry(pwfrm, textvariable=self.pw_var, show="*")
        self.pw_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(pwfrm, text="Show", command=self.toggle_show_password).pack(side="left", padx=4)
        ttk.Button(pwfrm, text="Copy", command=self.copy_password).pack(side="left", padx=4)

        ttk.Label(right, text="Notes:").pack(anchor="w", pady=(8,0))
        self.notes = scrolledtext.ScrolledText(right, height=8)
        self.notes.pack(fill="both", expand=True)

        # action buttons
        btfrm = ttk.Frame(right)
        btfrm.pack(fill="x", pady=8)
        ttk.Button(btfrm, text="Save Entry", command=self.save_entry).pack(side="left")
        ttk.Button(btfrm, text="Delete Entry", command=self.delete_entry).pack(side="left", padx=6)
        ttk.Button(btfrm, text="Copy Username", command=self.copy_username).pack(side="left", padx=6)

        # status bar
        self.status_var = tk.StringVar(value="Locked — create or open a vault")
        status = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w")
        status.pack(fill="x", side="bottom")

    # ---------- UI helpers ----------
    def set_status(self, text):
        self.status_var.set(text)

    def update_entry_list(self):
        q = self.search_var.get().strip().lower()
        self.listbox.delete(0, tk.END)
        for e in self.vault["entries"]:
            if not q or q in e["name"].lower() or q in e.get("username","").lower():
                self.listbox.insert(tk.END, e["name"])

    def show_selected_entry(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        # find nth visible entry matching search
        q = self.search_var.get().strip().lower()
        visible = [e for e in self.vault["entries"] if not q or q in e["name"].lower() or q in e.get("username","").lower()]
        if idx >= len(visible):
            return
        entry = visible[idx]
        self.load_entry_to_form(entry)

    def load_entry_to_form(self, entry):
        self.current_entry_id = entry["id"]
        self.name_var.set(entry["name"])
        self.user_var.set(entry.get("username",""))
        self.pw_var.set(entry.get("password",""))
        self.notes.delete("1.0", "end")
        self.notes.insert("1.0", entry.get("notes",""))

    def clear_form(self):
        self.current_entry_id = None
        self.name_var.set("")
        self.user_var.set("")
        self.pw_var.set("")
        self.notes.delete("1.0", "end")

    # ---------- Vault actions ----------
    def new_vault(self):
        if self.modified:
            if not messagebox.askyesno("Unsaved", "Current vault modified. Continue and discard changes?"):
                return
        password = simpledialog.askstring("Master Password", "Enter master password for NEW vault:", show="*")
        if not password:
            return
        confirm = simpledialog.askstring("Confirm Password", "Confirm master password:", show="*")
        if password != confirm:
            messagebox.showerror("Mismatch", "Passwords do not match.")
            return
        self.vault = new_empty_vault()
        path = filedialog.asksaveasfilename(defaultextension=VAULT_EXT, filetypes=[("Vault file", f"*{VAULT_EXT}")], title="Save new vault as...")
        if not path:
            return
        self.vault_path = path
        self.master_password = password
        save_vault_file(path, self.vault, password)
        self.modified = False
        self.update_entry_list()
        self.set_status(f"Vault created: {os.path.basename(path)} (unlocked)")

    def open_vault(self):
        if self.modified:
            if not messagebox.askyesno("Unsaved", "Current vault modified. Continue and discard changes?"):
                return
        path = filedialog.askopenfilename(title="Open vault file", filetypes=[("Vault file", f"*{VAULT_EXT}")])
        if not path:
            return
        pw = simpledialog.askstring("Master Password", "Enter master password to open vault:", show="*")
        if pw is None:
            return
        try:
            self.vault = load_vault_file(path, pw)
            self.vault_path = path
            self.master_password = pw
            self.modified = False
            self.clear_form()
            self.update_entry_list()
            self.set_status(f"Vault opened: {os.path.basename(path)} (unlocked)")
        except Exception as e:
            messagebox.showerror("Open failed", f"Failed to open vault: {e}")
            self.set_status("Failed to open vault")

    def save_vault(self):
        if not self.vault_path or not self.master_password:
            messagebox.showwarning("No vault", "No vault open. Use New or Open first.")
            return
        try:
            save_vault_file(self.vault_path, self.vault, self.master_password)
            self.modified = False
            self.set_status(f"Saved vault: {os.path.basename(self.vault_path)}")
        except Exception as e:
            messagebox.showerror("Save failed", str(e))

    def lock_vault(self):
        # wipe in-memory secret
        self.master_password = None
        self.vault = new_empty_vault()
        self.vault_path = None
        self.modified = False
        self.clear_form()
        self.update_entry_list()
        self.set_status("Vault locked")

    def change_master_password(self):
        if not self.vault_path or not self.master_password:
            messagebox.showwarning("No vault", "Open a vault first.")
            return
        new = simpledialog.askstring("New Master Password", "Enter new master password:", show="*")
        if not new:
            return
        confirm = simpledialog.askstring("Confirm", "Confirm new password:", show="*")
        if new != confirm:
            messagebox.showerror("Mismatch", "Passwords do not match.")
            return
        # re-encrypt with new password
        try:
            save_vault_file(self.vault_path, self.vault, new)
            self.master_password = new
            self.set_status("Master password changed and vault re-encrypted")
        except Exception as e:
            messagebox.showerror("Failed", f"Failed to change master password: {e}")

    def export_json(self):
        if not self.vault:
            messagebox.showwarning("No vault", "Open a vault first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON","*.json")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.vault, f, indent=2)
        messagebox.showinfo("Exported", f"Vault exported to {path} (DECRYPTED). Keep it safe!")

    def import_json(self):
        path = filedialog.askopenfilename(title="Import vault JSON", filetypes=[("JSON","*.json")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Replace current vault (ask for confirmation)
            if not messagebox.askyesno("Replace Vault", "This will replace current vault in memory. Continue?"):
                return
            self.vault = data
            self.update_entry_list()
            self.modified = True
            self.set_status("Imported JSON into memory. Save to encrypt.")
        except Exception as e:
            messagebox.showerror("Import failed", str(e))

    # ---------- Entry actions ----------
    def add_entry_dialog(self):
        name = simpledialog.askstring("Name", "Entry name (e.g., Gmail):")
        if not name:
            return
        username = simpledialog.askstring("Username", "Username / Email (optional):") or ""
        pwd = simpledialog.askstring("Password", "Password (leave blank to generate):", show="*")
        if not pwd:
            pwd = generate_password(16)
        notes = simpledialog.askstring("Notes", "Notes (optional):") or ""
        e = make_entry(name, username, pwd, notes)
        self.vault["entries"].append(e)
        self.modified = True
        self.update_entry_list()
        self.set_status(f"Added entry: {name}")
        if AUTO_SAVE and self.vault_path and self.master_password:
            self.save_vault()

    def generate_password_dialog(self):
        length = simpledialog.askinteger("Length", "Password length:", initialvalue=16, minvalue=6, maxvalue=128)
        if not length:
            return
        pwd = generate_password(length=length)
        pyperclip.copy(pwd)
        messagebox.showinfo("Generated", f"Password generated and copied to clipboard:\n{pwd}")

    def save_entry(self):
        # if editing existing
        entry_id = getattr(self, "current_entry_id", None)
        name = self.name_var.get().strip()
        username = self.user_var.get().strip()
        password = self.pw_var.get().strip()
        notes = self.notes.get("1.0", "end").strip()
        if not name:
            messagebox.showwarning("Missing", "Name/Title required.")
            return
        if entry_id:
            # find entry
            for e in self.vault["entries"]:
                if e["id"] == entry_id:
                    e["name"] = name
                    e["username"] = username
                    e["password"] = password
                    e["notes"] = notes
                    e["updated"] = datetime.utcnow().isoformat() + "Z"
                    self.modified = True
                    self.update_entry_list()
                    self.set_status(f"Updated: {name}")
                    if AUTO_SAVE and self.vault_path and self.master_password:
                        self.save_vault()
                    return
            messagebox.showerror("Not found", "Entry not found.")
        else:
            # new entry from form
            e = make_entry(name, username, password, notes)
            self.vault["entries"].append(e)
            self.modified = True
            self.update_entry_list()
            self.set_status(f"Added: {name}")
            if AUTO_SAVE and self.vault_path and self.master_password:
                self.save_vault()

    def delete_entry(self):
        entry_id = getattr(self, "current_entry_id", None)
        if not entry_id:
            messagebox.showwarning("Select", "Select an entry first.")
            return
        if not messagebox.askyesno("Delete", "Delete selected entry? This cannot be undone."):
            return
        self.vault["entries"] = [e for e in self.vault["entries"] if e["id"] != entry_id]
        self.modified = True
        self.clear_form()
        self.update_entry_list()
        self.set_status("Entry deleted")
        if AUTO_SAVE and self.vault_path and self.master_password:
            self.save_vault()

    def copy_password(self):
        pwd = self.pw_var.get()
        if not pwd:
            messagebox.showwarning("No password", "No password in the field.")
            return
        pyperclip.copy(pwd)
        self.set_status("Password copied to clipboard (clears in 30s).")
        # schedule wipe clipboard after 30s
        self.root.after(30000, lambda: pyperclip.copy(""))

    def copy_username(self):
        u = self.user_var.get()
        if not u:
            messagebox.showwarning("No username", "No username in the field.")
            return
        pyperclip.copy(u)
        self.set_status("Username copied to clipboard (clears in 30s).")
        self.root.after(30000, lambda: pyperclip.copy(""))

    def toggle_show_password(self):
        if self.pw_entry.cget("show") == "":
            self.pw_entry.config(show="*")
        else:
            self.pw_entry.config(show="")

    def on_exit(self):
        if self.modified:
            if not messagebox.askyesno("Exit", "Vault unsaved changes. Save before exit?"):
                pass
            else:
                self.save_vault()
        self.root.destroy()

# ---------- Run ----------
if __name__ == "__main__":
    root = tk.Tk()
    app = PasswordManagerApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_exit)
    root.mainloop()
