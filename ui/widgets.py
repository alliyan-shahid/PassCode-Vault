"""Widgets: focused UI behavior and layout."""
from .runtime import ctk
from .theme import BG, FIELD, LINE, TEXT, MUTED, ACCENT
from .icons import icon
from .scrolling import BoundedScrollableFrame

class Widgets:
    def label(self, parent, text, size=13, color=TEXT, **kwargs):
        kwargs.pop('justify', None)
        return ctk.CTkLabel(parent, text=text, text_color=color, font=('Segoe UI', size), anchor='w', **kwargs)

    def button(self, parent, text, command, primary=False, image=None):
        return ctk.CTkButton(parent, text=text, command=command, image=image,
            fg_color=ACCENT if primary else FIELD, text_color=BG if primary else TEXT,
            hover_color='#c5f7e1' if primary else '#303d55', corner_radius=10,
            height=42, font=('Segoe UI', 13, 'bold'), border_spacing=10)

    def field(self, parent, title, secret=False):
        self.label(parent, title, 11, MUTED).pack(anchor='w', pady=(14, 6))
        row = ctk.CTkFrame(parent, fg_color=FIELD, corner_radius=10, border_width=1, border_color=LINE)
        row.pack(fill='x')
        row.grid_columnconfigure(0, weight=1)
        entry = ctk.CTkEntry(row, fg_color=FIELD, border_width=0, height=40,
            text_color=TEXT, font=('Segoe UI', 14), show='*' if secret else '', corner_radius=0)
        if secret:
            eye = ctk.CTkButton(row, text='', width=40, height=36, fg_color='transparent',
                hover_color=LINE, corner_radius=8, command=lambda: self.set_password_visibility(entry, entry.cget('show') != ''))
            eye.grid(row=0, column=1, padx=(0, 6), pady=6)
            entry.eye_control = eye
            self.set_password_visibility(entry, False)
        entry.grid(row=0, column=0, sticky='ew', padx=8, pady=4)
        def focus_field(event):
            row.configure(border_color=ACCENT)
        def reveal_from_keyboard(event):
            container = row.master
            while container is not None:
                if isinstance(container, BoundedScrollableFrame):
                    container.ensure_visible(row)
                    break
                container = container.master
        entry.bind('<FocusIn>', focus_field)
        entry.bind('<KeyRelease-Tab>', reveal_from_keyboard)
        entry.bind('<KeyRelease-ISO_Left_Tab>', reveal_from_keyboard)
        entry.bind('<FocusOut>', lambda e: row.configure(border_color=LINE))
        return entry

    def set_password_visibility(self, entry, visible):
        entry.configure(show='' if visible else '*')
        entry.eye_control.configure(image=icon('eye-off' if visible else 'eye', ACCENT if visible else MUTED))

