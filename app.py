"""Application controller: authentication, credential actions and session lifecycle."""
from concurrent.futures import ThreadPoolExecutor
import sqlite3
import time
import tkinter as tk
from tkinter import messagebox
from ui.screens import VaultScreens
from ui.runtime import ctk
from ui.theme import APP_NAME, BG, AUTO_LOCK_SECONDS, CLIPBOARD_SECONDS
from ui.dialogs import MasterPasswordDialog, ResetVaultDialog
from ui.branding import apply_window_icon
from generate_password import PasswordGenerator
from vault import Vault
from paths import DATABASE_PATH
from diagnostics import record_error

class App(VaultScreens, ctk.CTk):
    def __init__(self, db_path=None):
        super().__init__()
        self.title(APP_NAME)
        apply_window_icon(self)
        self.configure(fg_color=BG)
        self.vault = Vault(db_path or DATABASE_PATH)
        self.unlocked = False
        self.selected_id = None
        self.clip_value = None
        self.clip_job = None
        self.last_activity = time.monotonic()
        self.failed_attempts = 0
        self.retry_at = 0
        self.dialog = None
        self.auth_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='vault-auth')
        self.auth_future = None
        self.auth_poll = None
        self.session_version = 0
        self.style_ui()
        self.bind_all('<KeyPress>', self.activity, add='+')
        self.bind_all('<ButtonPress>', self.activity, add='+')
        self.bind_all('<MouseWheel>', self.activity, add='+')
        self.bind('<Control-l>', lambda e: self.lock())
        self.bind('<Control-s>', lambda e: self.editor_shortcut(self.save_entry))
        self.bind('<Control-n>', lambda e: self.editor_shortcut(self.new_entry))
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.auth_screen()
        self.after(1000, self.check_idle)

    def authenticate(self):
        if self.auth_future is not None:
            return
        if time.monotonic() < self.retry_at:
            self.auth_status.configure(text='Please wait a few seconds before trying again.')
            return
        try:
            password = self.auth_master.get()
            if not self.vault.initialized:
                if password != self.confirm.get():
                    raise ValueError('The passwords do not match.')
            salt, verifier, creating = self.vault.authentication_challenge(password)
        except (ValueError, OSError) as exc:
            self.auth_status.configure(text=str(exc))
            return
        self.auth_button.configure(state='disabled', text='Opening vaultâ€¦')
        self.auth_status.configure(text='')
        self.auth_progress.pack(fill='x', pady=(12, 0))
        self.auth_progress.start()
        self.auth_future = self.auth_executor.submit(Vault.derive_session, password, salt, verifier)
        self.auth_poll = self.after(20, lambda: self.finish_authentication(salt, creating, self.session_version))

    def finish_authentication(self, salt, creating, version):
        self.auth_poll = None
        if version != self.session_version or self.auth_future is None:
            return
        if not self.auth_future.done():
            self.auth_poll = self.after(20, lambda: self.finish_authentication(salt, creating, version))
            return
        future, self.auth_future = self.auth_future, None
        self.auth_progress.stop()
        self.auth_progress.pack_forget()
        self.auth_progress.set(0)
        self.auth_button.configure(state='normal', text='Create vault' if creating else 'Unlock vault')
        try:
            self.vault.finish_session(future.result(), salt, creating)
        except (ValueError, OSError) as exc:
            self.failed_attempts += 1
            self.retry_at = time.monotonic() + min(30, 2 ** min(self.failed_attempts, 5))
            self.auth_status.configure(text=str(exc))
            self.auth_master.delete(0, 'end')
            return
        self.unlocked = True
        self.failed_attempts = 0
        self.last_activity = time.monotonic()
        self.dashboard()
        self.vault.ensure_backup()
        self.show_backup_warning()

    def cancel_authentication(self):
        self.session_version += 1
        if self.auth_poll:
            self.after_cancel(self.auth_poll)
            self.auth_poll = None
        if self.auth_future:
            self.auth_future.cancel()
            self.auth_future = None

    def save_entry(self):
        if not self.unlocked:
            return False
        try:
            entry_id = self.vault.save(self.website.get(), self.username.get(), self.password.get(), self.notes.get(), self.selected_id)
            self.refresh()
            self.load_login(entry_id)
            self.status.configure(text='Login saved securely.')
            self.show_backup_warning()
            return True
        except ValueError as exc:
            messagebox.showerror('Cannot save', str(exc), parent=self)
            return False

    def delete_entry(self):
        if self.selected_id is not None and messagebox.askyesno('Delete login?', 'Permanently delete this saved login?', parent=self):
            if not self.unlocked:
                return
            self.vault.delete(self.selected_id)
            self.new_entry(force=True)
            self.refresh()
            self.status.configure(text='Login deleted.')
            self.show_backup_warning()

    def generate(self):
        self.password.delete(0, 'end')
        self.password.insert(0, PasswordGenerator().generate_password())
        self.status.configure(text='Password generated.')

    def copy_password(self):
        if not self.password.get():
            return
        self.clear_clipboard()
        self.clipboard_clear()
        self.clip_value = self.password.get()
        self.clipboard_append(self.clip_value)
        self.clip_job = self.after(CLIPBOARD_SECONDS * 1000, self.clear_clipboard)
        self.status.configure(text='Password copied. Clipboard clears in 30 seconds.')

    def clear_clipboard(self):
        if self.clip_job:
            self.after_cancel(self.clip_job)
            self.clip_job = None
        if self.clip_value is not None:
            try:
                if self.clipboard_get() == self.clip_value:
                    self.clipboard_clear()
            except tk.TclError:
                pass
        self.clip_value = None

    def change_password(self):
        if self.dialog and self.dialog.winfo_exists():
            self.dialog.focus_set()
            return
        self.dialog = MasterPasswordDialog(self)

    def show_backup_warning(self):
        if self.vault.backup_warning:
            messagebox.showwarning('Local backup needs attention', self.vault.backup_warning, parent=self)

    def reset_vault(self):
        if not self.unlocked:
            return
        if self.dialog and self.dialog.winfo_exists():
            self.dialog.focus_set()
            return
        self.dialog = ResetVaultDialog(self)

    def activity(self, event=None):
        self.last_activity = time.monotonic()

    def editor_shortcut(self, action):
        if self.unlocked and self.grab_current() is None:
            action()
        return 'break'

    def check_idle(self):
        if self.unlocked and time.monotonic() - self.last_activity >= AUTO_LOCK_SECONDS:
            self.lock()
        self.after(1000, self.check_idle)

    def lock(self):
        self.cancel_authentication()
        self.clear_clipboard()
        self.unlocked = False
        self.selected_id = None
        self.editor_snapshot = None
        self.vault.lock()
        self.records = []
        self.records_by_id = {}
        self.password_counts = {}
        self.search_index = {}
        if hasattr(self, 'card_backgrounds'):
            self.card_backgrounds.clear()
        self.auth_screen()

    def close(self):
        if not self.confirm_editor_change():
            return
        self.cancel_authentication()
        self.auth_executor.shutdown(wait=False, cancel_futures=True)
        self.clear_clipboard()
        self.vault.close()
        self.destroy()

    def report_callback_exception(self, exc_type, exc_value, traceback):
        from cryptography.fernet import InvalidToken
        record_error('UI action failed', exc_value, traceback)
        if isinstance(exc_value, InvalidToken):
            self.lock()
            messagebox.showerror('Vault integrity error', 'A saved record could not be decrypted. Restore a known good backup of vault.db.', parent=self)
        elif isinstance(exc_value, sqlite3.Error):
            messagebox.showerror('Database error', 'Could not complete the database operation. Check available disk space and file permissions.', parent=self)
        else:
            messagebox.showerror('Action could not finish',
                'An unexpected error was recorded in passcode-vault.log. Restart the app before continuing. Your database has not been replaced.', parent=self)
