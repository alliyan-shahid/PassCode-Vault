"""Vault password change and authenticated reset dialogs."""
from tkinter import messagebox
import sqlite3
from .runtime import ctk
from .theme import PANEL
from .branding import apply_window_icon


class MasterPasswordDialog(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        apply_window_icon(self)
        self.app = app
        self.title('Change vault password')
        self.geometry('500x530')
        self.resizable(False, False)
        self.configure(fg_color=PANEL)
        self.transient(app)
        form = ctk.CTkFrame(self, fg_color='transparent')
        form.pack(fill='both', expand=True, padx=28, pady=24)
        app.label(form, 'Change vault password', 22).pack(anchor='w')
        self.current = app.field(form, 'CURRENT VAULT PASSWORD', True)
        self.new = app.field(form, 'NEW VAULT PASSWORD (12+ CHARACTERS)', True)
        self.confirm = app.field(form, 'CONFIRM NEW PASSWORD', True)
        self.error = app.label(form, '', 12, '#ffada8', wraplength=410)
        self.error.pack(pady=10)
        app.button(form, 'Update password', self.submit, True).pack(fill='x', pady=8)
        app.button(form, 'Cancel', self.destroy).pack(fill='x')
        self.grab_set()
        self.current.focus_set()

    def submit(self):
        if not self.app.unlocked:
            return
        try:
            if self.new.get() != self.confirm.get():
                raise ValueError('New passwords do not match.')
            self.app.vault.change_master(self.current.get(), self.new.get())
        except ValueError as exc:
            self.error.configure(text=str(exc))
            return
        self.app.status.configure(text='Vault password updated.')
        self.destroy()
        self.app.show_backup_warning()


class ResetVaultDialog(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        apply_window_icon(self)
        self.app = app
        self.title('Reset vault')
        self.geometry('480x390')
        self.resizable(False, False)
        self.configure(fg_color=PANEL)
        self.transient(app)
        form = ctk.CTkFrame(self, fg_color='transparent')
        form.pack(fill='both', expand=True, padx=28, pady=24)
        app.label(form, 'Reset vault', 24).pack(anchor='w')
        app.label(form, 'All saved logins and the vault password will be deleted.\nYou will set up a new vault. This cannot be undone.',
                  12, '#dca3aa', wraplength=420).pack(anchor='w', pady=(10, 4))
        self.current = app.field(form, 'CURRENT VAULT PASSWORD', True)
        self.error = app.label(form, '', 12, '#ffada8', wraplength=420)
        self.error.pack(anchor='w', pady=10)
        reset = app.button(form, 'Reset vault', self.submit)
        reset.configure(fg_color='#713a45', hover_color='#8a4350', text_color='#fff0f2')
        reset.pack(fill='x', pady=(0, 8))
        app.button(form, 'Cancel', self.destroy).pack(fill='x')
        self.current.bind('<Return>', lambda event: self.submit())
        self.grab_set()
        self.current.focus_set()

    def submit(self):
        if not self.app.unlocked:
            return
        password = self.current.get()
        if not password:
            self.error.configure(text='Enter your current vault password.')
            return
        confirmed = messagebox.askyesno('Permanently reset vault?',
            'Delete every saved login and the vault password?\nThis cannot be undone.',
            parent=self, icon='warning', default='no')
        if not confirmed or not self.app.unlocked or not self.winfo_exists():
            return
        try:
            self.app.vault.reset(password)
        except ValueError as exc:
            self.error.configure(text=str(exc))
            self.current.delete(0, 'end')
            return
        except sqlite3.Error:
            self.error.configure(text='Reset failed. Your vault was not cleared. Try again.')
            return
        self.current.delete(0, 'end')
        self.app.failed_attempts = 0
        self.app.retry_at = 0
        self.app.lock()
        self.app.show_backup_warning()
