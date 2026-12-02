"""Lightweight, sharp login cards: one native canvas per record."""
from collections import OrderedDict
import tkinter as tk
import tkinter.font as tkfont
from . import runtime  # Initialize interpreter-specific dependencies before PIL.
from PIL import Image, ImageDraw, ImageTk
from .theme import PANEL, TEXT, MUTED, ACCENT


class LoginCard(tk.Canvas):
    def __init__(self, parent, app, entry, selected=False):
        self.app = app
        self.entry = entry
        self.scale = parent._get_widget_scaling()
        self.selected = selected
        self.hovered = False
        self.fill = '#233a39' if selected else '#1b2434'
        self.border = '#4f8c78' if selected else '#263146'
        self._items = None
        self._draw_state = None
        super().__init__(parent, height=round(76*self.scale), width=1,
                         bg=PANEL, highlightthickness=0, bd=0, cursor='hand2')
        self.bind('<Configure>', self.draw)
        self.bind('<Enter>', lambda e: self.hover(True))
        self.bind('<Leave>', lambda e: self.hover(False))
        self.bind('<Button-1>', lambda e: app.select_login(entry['id']))
        if not hasattr(app, 'card_backgrounds'):
            app.card_backgrounds = OrderedDict()
            app.card_fonts = {size: tkfont.Font(root=app, family='Segoe UI', size=-round(size*self.scale),
                weight='bold' if size == 14 else 'normal') for size in (12,14,18,22)}

    def hover(self, value):
        if self.hovered == value:
            return
        self.hovered = value
        self.draw()

    def configure(self, cnf=None, **kwargs):
        if 'fg_color' in kwargs or 'border_color' in kwargs:
            self.fill = kwargs.pop('fg_color', self.fill)
            self.border = kwargs.pop('border_color', self.border)
            self.selected = self.fill == '#233a39'
            self.draw()
        if cnf is not None or kwargs:
            return super().configure(cnf, **kwargs)

    config = configure

    def cget(self, name):
        if name == 'fg_color':
            return self.fill
        if name == 'border_color':
            return self.border
        return super().cget(name)

    def truncate(self, value, size, width):
        font = self.app.card_fonts[size]
        if font.measure(value) <= width:
            return value
        low, high = 0, len(value)
        while low < high:
            mid = (low+high+1)//2
            if font.measure(value[:mid]+'…') <= width:
                low = mid
            else:
                high = mid-1
        return value[:low]+'…'

    def draw(self, event=None):
        width, height = self.winfo_width(), self.winfo_height()
        if width < 10:
            return
        s = self.scale
        fill = self.fill if self.selected or not self.hovered else '#243145'
        key = (width, height, fill, self.border)
        if key == self._draw_state:
            return
        self._draw_state = key
        cache = self.app.card_backgrounds
        if key not in cache:
            factor = 2
            image = Image.new('RGB', (width*factor, height*factor), PANEL)
            d = ImageDraw.Draw(image)
            d.rounded_rectangle((1,1,width*factor-2,height*factor-2), radius=round(12*s*factor),
                                fill=fill, outline=self.border, width=round(s*factor))
            d.rounded_rectangle((round(14*s*factor),round(17*s*factor),round(56*s*factor),round(59*s*factor)),
                                radius=round(10*s*factor), fill='#304e49' if self.selected else '#29394b')
            cache[key] = ImageTk.PhotoImage(image.resize((width,height), Image.Resampling.LANCZOS), master=self.app)
            if len(cache)>16:
                cache.popitem(last=False)
        self.background_image = cache[key]
        if self._items is None:
            self._items = (
                self.create_image(0, 0, anchor='nw'),
                self.create_text(0, 0, fill=ACCENT, font=self.app.card_fonts[18]),
                self.create_text(0, 0, anchor='w', fill=TEXT, font=self.app.card_fonts[14]),
                self.create_text(0, 0, anchor='w', fill=MUTED, font=self.app.card_fonts[12]),
                self.create_text(0, 0, text='›', font=self.app.card_fonts[22]),
            )
        background, badge, title, username, arrow = self._items
        # Keep the same canvas items alive. Clearing a card on Enter/Leave
        # briefly erases it during touchpad motion and looks like list blinking.
        self.itemconfigure(background, image=self.background_image)
        self.coords(badge, 35*s, 38*s)
        self.itemconfigure(badge, text=self.entry['website'][:1].upper())
        available = max(10, width-108*s)
        self.coords(title, 70*s, 27*s)
        self.itemconfigure(title, text=self.truncate(self.entry['website'], 14, available))
        self.coords(username, 70*s, 49*s)
        self.itemconfigure(username, text=self.truncate(self.entry['username'], 12, available))
        self.coords(arrow, width-20*s, 38*s)
        self.itemconfigure(arrow, fill=ACCENT if self.selected else MUTED)
