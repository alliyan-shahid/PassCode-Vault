"""Reusable high-resolution icon artwork, cached independently of Tk roots."""
from functools import lru_cache
from .runtime import ctk
from PIL import Image, ImageDraw
from .theme import TEXT

@lru_cache(maxsize=64)
def _draw_icon(name, color=TEXT, size=20):
    """Draw at 4x resolution; CTkImage maintains crispness on scaled displays."""
    scale = 4
    image = Image.new('RGBA', (size * scale, size * scale))
    d = ImageDraw.Draw(image)
    def coords(points):
        return [int(v * size * scale / 24) for v in points]
    def line(points, width=1.7):
        d.line(coords(points), fill=color, width=max(1, int(width * size * scale / 24)), joint='curve')
    if name in ('eye', 'eye-off'):
        d.ellipse(coords((3, 6, 21, 18)), outline=color, width=2*scale)
        d.ellipse(coords((9, 9, 15, 15)), outline=color, width=scale)
        if name == 'eye-off':
            line((3, 21, 21, 3), 2)
    elif name == 'lock':
        d.arc(coords((7, 2, 17, 15)), 180, 360, fill=color, width=2*scale)
        d.rounded_rectangle(coords((4, 10, 20, 22)), radius=2*scale, outline=color, width=2*scale)
        line((12, 14, 12, 18), 2)
    elif name == 'plus':
        line((12, 4, 12, 20), 2)
        line((4, 12, 20, 12), 2)
    elif name == 'grid':
        for x, y in ((3, 3), (14, 3), (3, 14), (14, 14)):
            d.rounded_rectangle(coords((x, y, x+7, y+7)), radius=scale, outline=color, width=scale*2)
    elif name == 'key':
        d.ellipse(coords((2, 3, 13, 14)), outline=color, width=scale*2)
        line((11, 12, 21, 22, 23, 20, 20, 17, 18, 19), 2)
    elif name == 'copy':
        d.rounded_rectangle(coords((8, 8, 21, 22)), radius=scale, outline=color, width=scale*2)
        line((15, 5, 15, 2, 2, 2, 2, 16, 5, 16), 2)
    elif name == 'reset':
        d.arc(coords((4, 4, 20, 20)), 205, 355, fill=color, width=round(2*size*scale/24))
        d.arc(coords((4, 4, 20, 20)), 25, 175, fill=color, width=round(2*size*scale/24))
        line((16, 8, 20, 12, 23, 8), 2)
        line((1, 16, 4, 12, 8, 16), 2)
    elif name == 'arrow':
        line((4, 12, 20, 12, 14, 6), 2)
        line((20, 12, 14, 18), 2)
    return image
def icon(name, color=TEXT, size=20):
    image = _draw_icon(name, color, size)
    return ctk.CTkImage(image, image, size=(size, size))
