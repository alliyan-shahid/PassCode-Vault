"""AuthView: focused UI behavior and layout."""
from .runtime import ctk
from .theme import APP_NAME, BG, PANEL, LINE, MUTED, ACCENT
from .icons import icon
from .branding import VaultArtwork

class AuthView:
    def auth_screen(self):
        self.clear_screen()
        shell = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        shell.pack(fill='both', expand=True)
        shell.grid_columnconfigure((0, 1), weight=1, uniform='auth')
        shell.grid_rowconfigure(0, weight=1)
        story = ctk.CTkFrame(shell, fg_color='#122222', corner_radius=24,
                             border_width=1, border_color='#29443c')
        story.grid(row=0, column=0, sticky='nsew', padx=(24, 12), pady=24)
        self.vault_artwork = VaultArtwork(story)
        self.vault_artwork.place(relx=.5, rely=.44, anchor='center')
        ctk.CTkLabel(story, text=APP_NAME, text_color='#e6fff3',
                     font=('Segoe UI', 30, 'bold')).place(relx=.5, rely=.79, anchor='center')
        side = ctk.CTkFrame(shell, fg_color='transparent')
        side.grid(row=0, column=1, sticky='nsew', padx=32)
        setup = not self.vault.initialized
        self.auth_card = ctk.CTkFrame(side, fg_color=PANEL, border_width=1,
            border_color=LINE, corner_radius=20, width=440, height=430 if setup else 270)
        self.auth_card.place(relx=.5, rely=.5, anchor='center')
        self.auth_card.grid_propagate(False)
        self.auth_card.grid_rowconfigure(0, weight=0)
        self.auth_card.grid_columnconfigure(0, weight=1)
        form = ctk.CTkFrame(self.auth_card, fg_color='transparent')
        form.grid(row=0, column=0, sticky='nsew', padx=28, pady=(24, 0))
        def resize_card(event):
            scale = side._get_widget_scaling()
            self.auth_card.configure(width=min(440, max(300, event.width / scale - 24)),
                height=min(430 if setup else 270, max(240, event.height / scale - 24)))
        side.bind('<Configure>', resize_card, add='+')
        self.label(form, 'Create vault' if setup else 'Unlock vault', 29).pack(anchor='w', pady=(0, 6))
        self.auth_master = self.field(form, 'VAULT PASSWORD', True)
        self.confirm = self.field(form, 'CONFIRM VAULT PASSWORD', True) if setup else None
        footer = ctk.CTkFrame(self.auth_card, fg_color='transparent')
        footer.grid(row=1, column=0, sticky='ew', padx=28, pady=(0, 22))
        self.auth_status = self.label(footer, '', 12, '#f8a8ad', wraplength=330, height=18)
        self.auth_status.pack(anchor='w', pady=8)
        self.auth_button = self.button(footer, 'Create vault' if setup else 'Unlock vault', self.authenticate, True, icon('arrow', BG))
        self.auth_button.pack(fill='x')
        self.auth_progress = ctk.CTkProgressBar(footer, height=3, corner_radius=2,
            fg_color=BG, progress_color=ACCENT, mode='indeterminate')
        self.auth_progress.set(0)
        if setup:
            self.label(footer, '12+ characters. Forgotten passwords cannot be recovered.', 12, MUTED, wraplength=350).pack(anchor='w', pady=(14, 0))
        self.auth_master.bind('<Return>', lambda e: self.authenticate())
        if self.confirm:
            self.confirm.bind('<Return>', lambda e: self.authenticate())
        # Focus after Windows/CustomTkinter finishes mapping the window and
        # applying its title bar. Early focus_set() can be lost during startup.
        password_field = self.auth_master
        def focus_password():
            self.auth_focus_job = None
            if password_field.winfo_exists() and not self.unlocked:
                password_field.focus_force()
        self.auth_focus_job = self.after(300, focus_password)

