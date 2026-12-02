"""Invalidate stale Windows pixels in a canvas and its embedded controls."""
import sys

if sys.platform == 'win32':
    import ctypes
    from ctypes import wintypes
    _redraw = ctypes.WinDLL('user32', use_last_error=True).RedrawWindow
    _redraw.argtypes = (wintypes.HWND, ctypes.c_void_p, wintypes.HRGN, wintypes.UINT)
    _redraw.restype = wintypes.BOOL


def repaint_viewport(canvas):
    if sys.platform == 'win32' and canvas.winfo_exists() and canvas.winfo_viewable():
        # Repaint the viewport AND embedded native entry/frame/canvas windows.
        # No background erase: avoid adding a blank flash during the repaint.
        flags = 0x0001 | 0x0080 | 0x0100  # INVALIDATE | ALLCHILDREN | UPDATENOW
        return bool(_redraw(canvas.winfo_id(), None, None, flags))
    return False
