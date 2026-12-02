"""Passcode Vault artwork and native window icon."""
from functools import lru_cache
from pathlib import Path
import math
import time
import tkinter as tk

from . import runtime  # Initialize interpreter-specific dependencies before PIL.
from PIL import Image, ImageDraw, ImageTk

ICON_PATH = Path(__file__).resolve().parent.parent / 'assets' / 'passcode-vault.ico'


@lru_cache(maxsize=4)
def brand_mark(size=256):
    """A simple lock silhouette stays recognizable at title-bar sizes."""
    scale = 4
    canvas = Image.new('RGBA', (size * scale, size * scale))
    d = ImageDraw.Draw(canvas)
    def box(values):
        return tuple(round(v * size * scale / 256) for v in values)
    d.rounded_rectangle(box((3, 3, 253, 253)), radius=round(size*scale*.24), fill='#122b2a')
    d.rounded_rectangle(box((17, 17, 239, 239)), radius=round(size*scale*.20), outline='#4a8d7b', width=max(1, round(size*scale*.018)))
    d.arc(box((79, 48, 177, 153)), 180, 360, fill='#b7f4dc', width=round(size*scale*.055))
    for x in (86, 170):
        d.line(box((x, 99, x, 118)), fill='#b7f4dc', width=round(size*scale*.055))
    d.rounded_rectangle(box((61, 111, 195, 205)), radius=round(size*scale*.055), fill='#b7f4dc')
    d.ellipse(box((117, 139, 139, 161)), fill='#173e35')
    d.rounded_rectangle(box((123, 151, 133, 178)), radius=round(size*scale*.008), fill='#173e35')
    return canvas.resize((size, size), Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def vault_artwork():
    """Decode the pre-rendered artwork once; no startup blur or drawing pass."""
    with Image.open(ICON_PATH.parent / 'vault-artwork.png') as image:
        return image.convert('RGBA')


def apply_window_icon(window):
    window.iconbitmap(default=str(ICON_PATH))
    window.iconbitmap(str(ICON_PATH))


class VaultArtwork(tk.Canvas):
    """Static high-resolution artwork with lightweight orbiting particles."""
    PARTICLES = ((500, 155, 9, 3.4), (500, 85, 9, 2.2),
                 (417, -50, -13, 3.8), (417, 130, -13, 2.5),
                 (333, 40, 17, 2.8), (333, 220, 17, 2.0))

    def __init__(self, parent):
        super().__init__(parent, width=340, height=340, bg='#122222',
                         highlightthickness=0, bd=0)
        self._art_size = 0
        self._animation_job = None
        self._resize_job = None
        self._pending_size = 340
        self._started = time.monotonic()
        self._background = self.create_image(0, 0, anchor='nw')
        self.particle_items = []
        for particle in self.PARTICLES:
            trail = [self.create_oval(0, 0, 0, 0, fill=color, outline='')
                     for color in ('#24493e', '#326050', '#4b8b73', '#75bda0', '#b7f4dc')]
            self.particle_items.append(trail)
        parent.bind('<Configure>', self.fit, add='+')
        # Show the usable login controls before decoding/resizing decoration.
        self._resize_job = self.after(80, self._render_size)
        self._animate()

    def fit(self, event):
        scale = self.master._get_widget_scaling()
        size = max(round(160*scale), round(min(event.width*.88, event.height*.60, 620*scale)))
        if abs(size-self._pending_size) < 2:
            return
        self._pending_size = size
        if self._resize_job is not None:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(40, self._render_size)

    def _render_size(self):
        self._resize_job = None
        size = self._pending_size
        self._art_size = size
        self.configure(width=size, height=size)
        self.background_image = ImageTk.PhotoImage(
            vault_artwork().resize((size,size), Image.Resampling.LANCZOS), master=self)
        self.itemconfigure(self._background, image=self.background_image)
        self._position_particles()

    def _position_particles(self):
        size = self._art_size
        factor = size/1200
        center = size/2
        elapsed = time.monotonic()-self._started
        for (radius, phase, speed, dot), trail in zip(self.PARTICLES, self.particle_items):
            angle = phase+elapsed*speed
            for i, item in enumerate(trail):
                offset = (4-i)*2.3*(1 if speed > 0 else -1)
                radians = math.radians(angle-offset)
                x = center+math.cos(radians)*radius*factor
                y = center+math.sin(radians)*radius*factor
                r = max(.7, dot*factor*(.35+.1625*i))
                self.coords(item, x-r, y-r, x+r, y+r)

    def _animate(self):
        self._animation_job = None
        # Only coordinates change each frame; the large artwork isn't redrawn.
        visible = self.winfo_viewable()
        if visible:
            self._position_particles()
        self._animation_job = self.after(33 if visible else 150, self._animate)

    def stop_animation(self):
        for name in ('_animation_job', '_resize_job'):
            job = getattr(self, name)
            if job is not None:
                self.after_cancel(job)
                setattr(self, name, None)

    def destroy(self):
        self.stop_animation()
        super().destroy()
