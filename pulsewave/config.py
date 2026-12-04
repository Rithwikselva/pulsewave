import sys

WINDOWS_AUDIO_AVAILABLE = sys.platform == "win32"

BG = "#090A12"
SIDEBAR = "#10121D"
PANEL = "#151827"
PANEL2 = "#20243A"
TEXT = "#F4F5FC"
MUTED = "#9299B2"
PURPLE = "#9B6BFF"
CYAN = "#53D6D0"
ORANGE = "#F2B36D"
PINK = "#F178B6"
FONT = "Segoe UI"


def time_text(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"
