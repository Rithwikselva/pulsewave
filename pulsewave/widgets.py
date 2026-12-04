import tkinter as tk

from .config import PURPLE


class PulseSlider(tk.Canvas):
    def __init__(self, parent, command, value=0, maximum=100, width=300,
                 height=24, accent=PURPLE, background="#111321"):
        super().__init__(parent, width=width, height=height, bg=background,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.command = command
        self.maximum = maximum
        self.value = value
        self.accent = accent
        self.background = background
        self.dragging = False
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._move)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Configure>", lambda e: self.draw())
        self.draw()

    def set(self, value, notify=False):
        self.value = max(0, min(self.maximum, float(value)))
        self.draw()
        if notify:
            self.command(self.value)

    def get(self):
        return self.value

    def configure_max(self, maximum):
        self.maximum = max(1, float(maximum))
        self.value = min(self.value, self.maximum)
        self.draw()

    def _value_from_x(self, x):
        width = max(1, self.winfo_width() - 20)
        return max(0, min(self.maximum, (x - 10) / width * self.maximum))

    def _press(self, event):
        self.dragging = True
        self.set(self._value_from_x(event.x), True)

    def _move(self, event):
        if self.dragging:
            self.set(self._value_from_x(event.x), True)

    def _release(self, event):
        self.dragging = False
        self.set(self._value_from_x(event.x), True)

    def draw(self):
        self.delete("all")
        w = max(50, self.winfo_width())
        h = max(20, self.winfo_height())
        left, right = 10, w - 10
        cy = h / 2
        ratio = self.value / self.maximum if self.maximum else 0
        knob = left + (right - left) * ratio
        self.create_line(left, cy, right, cy, fill="#34394E", width=5, capstyle="round")
        self.create_line(left, cy, knob, cy, fill=self.accent, width=5, capstyle="round")
        self.create_oval(knob - 7, cy - 7, knob + 7, cy + 7,
                         fill="#FFFFFF", outline=self.accent, width=3)
        self.create_oval(knob - 2, cy - 2, knob + 2, cy + 2,
                         fill=self.accent, outline="")
