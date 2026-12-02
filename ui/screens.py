"""Compose the application screens and shared controls."""
from .theme import BG
from .widgets import Widgets
from .auth import AuthView
from .dashboard import DashboardView
from .logins import LoginList


class VaultScreens(AuthView, DashboardView, LoginList, Widgets):
    def style_ui(self):
        self.configure(fg_color=BG)
        self.geometry('1280x840')
        self.minsize(1050, 700)
        self.filter_mode = 'All logins'
        self.records = []
        self.search_job = None
        self.auth_focus_job = None

    def clear_screen(self):
        if self.auth_focus_job:
            self.after_cancel(self.auth_focus_job)
            self.auth_focus_job = None
        if self.search_job:
            self.after_cancel(self.search_job)
            self.search_job = None
        for child in self.winfo_children():
            child.destroy()
        self.dialog = None

