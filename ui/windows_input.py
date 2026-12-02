"""Keep Windows legacy pan gestures from moving native Tk child surfaces."""
import sys

if sys.platform == 'win32':
    import ctypes
    from ctypes import wintypes

    class GestureConfig(ctypes.Structure):
        _fields_ = [('dwID', wintypes.DWORD), ('dwWant', wintypes.DWORD), ('dwBlock', wintypes.DWORD)]

    _user32 = ctypes.WinDLL('user32', use_last_error=True)
    _set_gesture_config = _user32.SetGestureConfig
    _set_gesture_config.argtypes = (wintypes.HWND, wintypes.DWORD, wintypes.UINT,
                                   ctypes.POINTER(GestureConfig), wintypes.UINT)
    _set_gesture_config.restype = wintypes.BOOL


def block_legacy_pan(widget):
    """Application-window policy only; wheel/precision-wheel scrolling remains."""
    if sys.platform != 'win32':
        return False
    if getattr(widget, '_vault_pan_blocked', False):
        return True
    config = GestureConfig(4, 0, 1)  # GID_PAN: block GC_PAN, including legacy inertia.
    applied = bool(_set_gesture_config(widget.winfo_id(), 0, 1,
                                      ctypes.byref(config), ctypes.sizeof(config)))
    widget._vault_pan_blocked = applied
    return applied
