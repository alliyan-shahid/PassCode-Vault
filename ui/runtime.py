"""Load UI dependencies compatible with the active Python interpreter."""
import sys
import ctypes
import importlib.util
from importlib.machinery import EXTENSION_SUFFIXES
import contextlib
import io
from pathlib import Path
_vendor = Path(__file__).resolve().parent.parent / '.vendor'
_version_vendor = _vendor / sys.implementation.cache_tag
# Prefer the active environment. Native extensions must match its Python ABI.
if _version_vendor.is_dir():
    sys.path.append(str(_version_vendor))
elif any((_vendor / 'PIL' / ('_imaging' + suffix)).is_file()
         for suffix in EXTENSION_SUFFIXES):
    sys.path.append(str(_vendor))
# Some Windows environments reject file-based private fonts. Load the shapes
# font from memory instead so rounded controls retain their antialiased edges.
_font_handle = None
if sys.platform == 'win32':
    spec = importlib.util.find_spec('customtkinter')
    if spec and spec.origin:
        font_path = Path(spec.origin).parent / 'assets/fonts/CustomTkinter_shapes_font.otf'
        if font_path.exists():
            _font_bytes = ctypes.create_string_buffer(font_path.read_bytes())
            _font_count = ctypes.c_uint32()
            _load_font = ctypes.windll.gdi32.AddFontMemResourceEx
            _load_font.restype = ctypes.c_void_p
            _font_handle = _load_font(_font_bytes, len(_font_bytes), None, ctypes.byref(_font_count))
_font_messages = io.StringIO()
with contextlib.redirect_stderr(_font_messages):
    import customtkinter as ctk
if _font_handle:
    from customtkinter.windows.widgets.core_rendering import DrawEngine
    DrawEngine.preferred_drawing_method = 'font_shapes'
elif sys.stderr is not None:
    sys.stderr.write(_font_messages.getvalue())


ctk.set_appearance_mode('dark')
