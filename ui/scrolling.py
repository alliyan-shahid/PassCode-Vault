"""Animated wheel scrolling with bounded targets and cancellable easing."""
import math
import sys
import time
from .runtime import ctk
from .painting import repaint_viewport
from .windows_input import block_legacy_pan


class BoundedScrollableFrame(ctk.CTkScrollableFrame):
    FRAME_MS = 16
    EASING_SECONDS = .055

    def __init__(self, *args, **kwargs):
        auto_hide = kwargs.pop('auto_hide', False)
        self._global_bindings = []
        self._local_bindings = []
        self._wheel_tag = f'VaultWheel{id(self)}'
        self._scroll_job = None
        self._scroll_target = None
        self._scroll_last = None
        self._scroll_axis = 'y'
        self._scroll_extent = 0
        self._scroll_direction = 0
        self._precision_until = 0
        self._pixel_remainder = 0
        self._precise_last = None
        self._repaint_job = None
        super().__init__(*args, **kwargs)
        self._scrollbar.configure(command=self._scroll_from_bar)
        # CTkScrollbar has its own wheel binding, bypassing the frame's
        # boundary checks. Route wheel input on the thumb through one path.
        sequences = ('<Button-4>', '<Button-5>') if sys.platform.startswith('linux') else ('<MouseWheel>',)
        for sequence in sequences:
            self._scrollbar._canvas.bind(sequence, self._scrollbar_wheel)
            binding = self._root().bind_class(self._wheel_tag, sequence, self._owned_wheel)
            self._local_bindings.append((sequence, binding))
        if auto_hide:
            self._scrollbar_visible = True
            self._bar_colors = (self._scrollbar.cget('button_color'),
                                self._scrollbar.cget('button_hover_color'))
            command = 'xscrollcommand' if self._orientation == 'horizontal' else 'yscrollcommand'
            self._parent_canvas.configure(**{command: self._update_scrollbar})

    def bind_all(self, sequence=None, func=None, add=None):
        binding = super().bind_all(sequence, func, add)
        if func is not None and binding:
            self._global_bindings.append((sequence, binding))
        return binding

    def _update_scrollbar(self, first, last):
        self._scrollbar.set(first, last)
        # Visibility follows content geometry, never rounded scroll fractions.
        # Keep its gutter allocated so reaching an edge cannot resize the form.
        visible = self.winfo_reqheight() > self._parent_canvas.winfo_height()+2
        if visible != self._scrollbar_visible:
            self._scrollbar_visible = visible
            if visible:
                self._scrollbar.configure(button_color=self._bar_colors[0],
                    button_hover_color=self._bar_colors[1])
            else:
                background = self._parent_canvas.cget('bg')
                self._scrollbar.configure(button_color=background,
                    button_hover_color=background)

    def stop_scrolling(self, reset_precision=True):
        if self._scroll_job is not None:
            self.after_cancel(self._scroll_job)
            self._scroll_job = None
        self._scroll_target = None
        self._scroll_last = None
        if reset_precision:
            self._pixel_remainder = 0
            self._precise_last = None

    def _scroll_from_bar(self, *args):
        self.request_repaint()
        self.stop_scrolling()
        view = self._parent_canvas.xview if self._orientation == 'horizontal' else self._parent_canvas.yview
        first, last = view()
        if args and args[0] == 'scroll':
            distance = float(args[1])
            if (distance < 0 and first <= 0) or (distance > 0 and last >= 1):
                return
        elif args and args[0] == 'moveto':
            position = min(max(0, 1-(last-first)), max(0, float(args[1])))
            if abs(position-first) < 1e-9:
                return
            args = ('moveto', position)
        view(*args)

    def request_repaint(self):
        if sys.platform == 'win32' and self._repaint_job is None:
            self._repaint_job = self.after(0, self._repaint_viewport)

    def _repaint_viewport(self):
        self._repaint_job = None
        repaint_viewport(self._parent_canvas)

    def stop_repainting(self):
        if self._repaint_job is not None:
            self.after_cancel(self._repaint_job)
            self._repaint_job = None

    def _scrollbar_wheel(self, event):
        self._mouse_wheel_all(event)
        return 'break'

    def capture_wheel_events(self):
        """Give each panel exclusive wheel ownership, including native entries."""
        pending = [self._parent_frame]
        while pending:
            widget = pending.pop()
            block_legacy_pan(widget)
            tags = widget.bindtags()
            if self._wheel_tag not in tags:
                widget.bindtags((self._wheel_tag, *tags))
            pending.extend(widget.winfo_children())

    def _owned_wheel(self, event):
        self._mouse_wheel_all(event, owned=True)
        activity = getattr(self._root(), 'activity', None)
        if activity:
            activity(event)
        # At an edge, consuming the event is just as important as not moving.
        # It must not fall through to native/class/global wheel handlers.
        return 'break'

    def scroll_to_top(self):
        self.stop_scrolling()
        self.update_idletasks()
        self._parent_canvas.yview_moveto(0)

    def ensure_visible(self, widget):
        """Keyboard focus reveals the field without scrolling another panel."""
        self.stop_scrolling()
        self.update_idletasks()
        canvas = self._parent_canvas
        margin = round(12*self._get_widget_scaling())
        top = widget.winfo_rooty()-canvas.winfo_rooty()
        bottom = top+widget.winfo_height()
        delta = top-margin if top < margin else bottom-canvas.winfo_height()+margin if bottom > canvas.winfo_height()-margin else 0
        bounds = canvas.bbox('all')
        if delta and bounds:
            extent = max(1, bounds[3]-bounds[1])
            first, last = canvas.yview()
            canvas.yview_moveto(min(max(0, 1-(last-first)), max(0, first+delta/extent)))

    def _metrics(self):
        canvas = self._parent_canvas
        bounds = canvas.bbox('all')
        if not bounds:
            return 0, 1, 1
        if self._scroll_axis == 'x':
            first, last = canvas.xview()
            extent = bounds[2]-bounds[0]
        else:
            first, last = canvas.yview()
            extent = bounds[3]-bounds[1]
        return first, last, max(1, extent)

    def _scroll_precision(self, pixels):
        """Touchpads already provide a smooth event stream and OS momentum."""
        self.stop_scrolling(reset_precision=False)
        first, last, extent = self._metrics()
        current = first*extent
        maximum = max(0, (1-(last-first))*extent)
        if self._precise_last is not None and abs(current-self._precise_last) > 1:
            self._pixel_remainder = 0
        if (pixels < 0 and current <= 0) or (pixels > 0 and current >= maximum):
            self.stop_scrolling()
            return
        target = min(maximum, max(0, current+pixels+self._pixel_remainder))
        position = round(target)
        if abs(position-current) >= .5:
            move = self._parent_canvas.xview_moveto if self._scroll_axis == 'x' else self._parent_canvas.yview_moveto
            move(position/extent)
        actual = self._metrics()[0]*extent
        self._pixel_remainder = target-actual if 0 < target < maximum else 0
        self._precise_last = actual

    def _mouse_wheel_all(self, event, owned=False):
        over_scrollbar = event.widget in (self._scrollbar, self._scrollbar._canvas)
        if not owned and not over_scrollbar and not self._check_if_valid_scroll(event.widget):
            return
        self.request_repaint()
        # Tk 8.6 marks horizontal touchpad events with Shift in event.state;
        # no physical Shift key press occurs, so _shift_pressed alone is wrong.
        horizontal = self._shift_pressed or bool(getattr(event, 'state', 0) & 0x1)
        axis = 'x' if horizontal else 'y'
        expected_axis = 'x' if self._orientation == 'horizontal' else 'y'
        if axis != expected_axis:
            return
        if axis != self._scroll_axis:
            self.stop_scrolling()
            self._scroll_axis = axis
        if sys.platform.startswith('linux'):
            delta = 1 if getattr(event, 'num', None) == 4 else -1
        else:
            delta = getattr(event, 'delta', 0)
        if not delta:
            return
        first, last, extent = self._metrics()
        if self._scroll_last is not None and (abs(first-self._scroll_last)*extent > 2 or extent != self._scroll_extent):
            self.stop_scrolling()
        direction = -1 if delta > 0 else 1
        if (direction < 0 and first <= 0) or (direction > 0 and last >= 1):
            self.stop_scrolling()
            return
        scale = self._get_widget_scaling()
        if sys.platform.startswith('win'):
            pixels = -delta/120 * 64*scale
        elif sys.platform == 'darwin':
            pixels = -delta * 3*scale
        else:
            pixels = direction * 64*scale
        now = time.monotonic()
        precision = sys.platform == 'darwin' or (sys.platform.startswith('win') and abs(delta) % 120 != 0)
        if precision:
            self._precision_until = now+.3
        if precision or now < self._precision_until:
            self._scroll_precision(pixels)
            return
        # Reverse immediately; don't finish the previous direction first.
        start = first if self._scroll_target is None or direction != self._scroll_direction else self._scroll_target
        maximum = max(0, 1-(last-first))
        backlog = 256*scale/extent
        target = min(maximum, max(0, min(first+backlog, max(first-backlog, start+pixels/extent))))
        # Reaching an edge is a hard stop, never an animated tail. The thumb
        # can already look flush with the top while a few content pixels remain.
        if (direction < 0 and target <= 0) or (direction > 0 and target >= maximum):
            self.stop_scrolling()
            move = self._parent_canvas.xview_moveto if axis == 'x' else self._parent_canvas.yview_moveto
            if abs(first-target)*extent >= .5:
                move(target)
            return
        self._scroll_target = target
        self._scroll_extent = extent
        self._scroll_direction = direction
        self._scroll_last = first
        if self._scroll_job is None:
            self._scroll_time = time.monotonic()-self.FRAME_MS/1000
            self._animate_scroll()

    def _animate_scroll(self):
        self._scroll_job = None
        if self._scroll_target is None:
            return
        first, last, extent = self._metrics()
        # A new search, resize or external scrollbar movement owns the view.
        if extent != self._scroll_extent or abs(first-self._scroll_last)*extent > 2:
            self.stop_scrolling()
            return
        now = time.monotonic()
        elapsed = min(.05, max(.001, now-self._scroll_time))
        self._scroll_time = now
        target = min(max(0, 1-(last-first)), self._scroll_target)
        remaining = (target-first)*extent
        finished = abs(remaining) <= 2
        step = remaining*(1-math.exp(-elapsed/self.EASING_SECONDS))
        # Guarantee pixel progress; rounding must not leave a timer running
        # forever when the eased movement becomes smaller than a canvas pixel.
        if not finished and abs(step) < 1:
            step = math.copysign(1, remaining)
        position = target if finished else first+step/extent
        view = self._parent_canvas.xview_moveto if self._scroll_axis == 'x' else self._parent_canvas.yview_moveto
        view(position)
        self.request_repaint()
        self._scroll_last = self._metrics()[0]
        if finished:
            self.stop_scrolling()
        else:
            self._scroll_job = self.after(self.FRAME_MS, self._animate_scroll)

    def destroy(self):
        self.stop_scrolling()
        self.stop_repainting()
        # Remove only this panel's handlers. Reopening the vault must not
        # accumulate wheel callbacks, and other panels keep their bindings.
        root = self._root()
        for sequence, binding in self._local_bindings:
            root._unbind(('bind', self._wheel_tag, sequence), binding)
        self._local_bindings.clear()
        for sequence, binding in self._global_bindings:
            root._unbind(('bind', 'all', sequence), binding)
        self._global_bindings.clear()
        super().destroy()
