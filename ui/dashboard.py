"""DashboardView: focused UI behavior and layout."""
import tkinter as tk
from .runtime import ctk
from .theme import BG, PANEL, LINE, MUTED, ACCENT
from .icons import icon
from .sidebar import Sidebar
from .scrolling import BoundedScrollableFrame

class DashboardView:
    def dashboard(self):
        self.clear_screen()
        self.records = []
        self.filter_mode = 'All logins'
        self.selected_id = None
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.sidebar = Sidebar(self)
        self.sidebar.grid(row=0, column=0, sticky='nsew')
        content = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        content.grid(row=0, column=1, sticky='nsew', padx=28, pady=(24, 8))
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(2, weight=1)
        header = ctk.CTkFrame(content, fg_color='transparent')
        header.grid(row=0, column=0, sticky='ew', pady=(0, 20))
        self.label(header, 'Vault', 30).pack(side='left')
        self.button(header, 'New login', self.new_entry, True, icon('plus', BG, 18)).pack(side='right')
        stats = ctk.CTkFrame(content, fg_color='transparent')
        stats.grid(row=1, column=0, sticky='ew', pady=(0, 22))
        stats.grid_columnconfigure((0, 1), weight=1, uniform='stats')
        self.stat_values = []
        for i, title in enumerate(('SAVED LOGINS', 'REUSED PASSWORDS')):
            card = ctk.CTkFrame(stats, fg_color=PANEL, corner_radius=14, border_width=1, border_color=LINE)
            card.grid(row=0, column=i, sticky='ew', padx=(0 if i==0 else 8, 0))
            heading = ctk.CTkFrame(card, fg_color='transparent')
            heading.pack(fill='x', padx=18, pady=(14, 2))
            ctk.CTkLabel(heading, text='', image=icon('grid' if i == 0 else 'key', ACCENT, 16)).pack(side='left', padx=(0, 8))
            self.label(heading, title, 10, MUTED).pack(side='left')
            value = self.label(card, '0', 23)
            value.pack(anchor='w', padx=18, pady=(0, 16))
            self.stat_values.append(value)
        body = ctk.CTkFrame(content, fg_color='transparent')
        body.grid(row=2, column=0, sticky='nsew')
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)
        library = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        library.grid(row=0, column=0, sticky='nsew', padx=(0, 18))
        self.search = tk.StringVar()
        search = ctk.CTkEntry(library, textvariable=self.search, placeholder_text='Search website or username...', height=44,
            fg_color=BG, border_color=LINE, border_width=1, corner_radius=10, font=('Segoe UI', 13))
        search.pack(fill='x', padx=18, pady=(18, 8))
        self.search_entry = search
        self.search.trace_add('write', lambda *_: self.schedule_search())
        self.count_label = self.label(library, '', 11, MUTED)
        self.count_label.pack(anchor='w', padx=20, pady=(2, 8))
        self.login_list = BoundedScrollableFrame(library, fg_color='transparent', corner_radius=0)
        self.login_list.pack(fill='both', expand=True, padx=8, pady=(0, 12))
        editor = ctk.CTkFrame(body, width=340, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        editor.grid(row=0, column=1, sticky='nsew')
        editor.grid_propagate(False)
        editor.grid_columnconfigure(0, weight=1)
        editor.grid_rowconfigure(1, weight=1)
        heading = ctk.CTkFrame(editor, fg_color='transparent')
        heading.grid(row=0, column=0, sticky='ew', padx=22, pady=(18, 0))
        self.editor_title = self.label(heading, 'New login', 22)
        self.editor_title.pack(anchor='w')
        ctk.CTkFrame(heading, height=1, fg_color=LINE).pack(fill='x', pady=(12, 0))
        self.editor_form = BoundedScrollableFrame(editor, fg_color=PANEL, corner_radius=0,
            auto_hide=True, scrollbar_button_color='#3f5063', scrollbar_button_hover_color='#60758a')
        self.editor_form.grid(row=1, column=0, sticky='nsew', padx=12, pady=(0, 0))
        form = ctk.CTkFrame(self.editor_form, fg_color='transparent')
        form.pack(fill='x', padx=(6, 8), pady=(0, 18))
        self.website = self.field(form, 'WEBSITE / APP')
        self.username = self.field(form, 'EMAIL / USERNAME')
        self.password = self.field(form, 'PASSWORD', True)
        actions = ctk.CTkFrame(form, fg_color='transparent')
        actions.pack(fill='x', pady=(10, 0))
        actions.grid_columnconfigure((0, 1), weight=1, uniform='password_actions')
        copy = self.button(actions, 'Copy', self.copy_password, image=icon('copy', MUTED, 16))
        copy.configure(width=0)
        copy.grid(row=0, column=0, sticky='ew', padx=(0, 6))
        generate = self.button(actions, 'Generate', self.generate)
        generate.configure(width=0)
        generate.grid(row=0, column=1, sticky='ew', padx=(6, 0))
        self.notes = self.field(form, 'NOTES (OPTIONAL)')
        self.editor_form.capture_wheel_events()
        footer = ctk.CTkFrame(editor, fg_color='transparent')
        footer.grid(row=2, column=0, sticky='ew', padx=20, pady=(12, 16))
        self.save_button = self.button(footer, 'Save login', self.save_entry, True)
        self.save_button.pack(fill='x', pady=(0, 6))
        self.delete_button = self.button(footer, 'Delete login', self.delete_entry)
        self.delete_button.configure(fg_color='transparent', text_color='#e6a0aa', hover_color='#382332')
        self.delete_button.pack(fill='x')
        self.status = self.label(content, '', 10, MUTED, height=14)
        self.status.grid(row=3, column=0, sticky='w', pady=(4, 0))
        self.bind('<Control-f>', lambda e: self.search_entry.focus_set() if self.unlocked else None)
        self.new_entry(force=True)
        self.refresh()

