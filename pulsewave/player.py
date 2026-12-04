import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import os
import random
import ctypes

from .config import (
    BG, SIDEBAR, PANEL, PANEL2, TEXT, MUTED, PURPLE, CYAN, ORANGE, PINK, FONT,
    WINDOWS_AUDIO_AVAILABLE, time_text,
)
from .widgets import PulseSlider


class PulsewavePlayer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PULSEWAVE | Music Player")
        self.geometry("1380x860")
        self.minsize(1120, 720)
        self.configure(bg=BG)

        self.tracks = [
            self.track("Midnight City", "M83", "Hurry Up, We're Dreaming", 244, "Electronic", "#5941A9", True),
            self.track("After Dark", "Mr.Kitty", "Time", 257, "Synthwave", "#263F70"),
            self.track("Sunset Lover", "Petit Biscuit", "Presence", 215, "Electronic", "#C46C64", True),
            self.track("The Less I Know The Better", "Tame Impala", "Currents", 216, "Indie", "#A34F77"),
            self.track("Space Song", "Beach House", "Depression Cherry", 320, "Dream Pop", "#354F86", True),
            self.track("Resonance", "HOME", "Odyssey", 212, "Synthwave", "#397F91"),
        ]
        self.playlists = {
            "Night Drives": [0, 1, 5],
            "Focus Mode": [4, 5, 1],
            "Chill / Unwind": [2, 3, 4],
        }
        self.recent = []
        self.current_index = 0
        self.position = 0.0
        self.duration = self.tracks[0]["duration"]
        self.is_playing = False
        self.shuffle = False
        self.repeat = False
        self.seek_drag = False
        self.volume = 72
        self.search_text = ""
        self.toast_job = None
        self.audio_started_at = None
        self.audio_start_position = 0.0
        self.mci_alias = "pulsewave_audio"
        self.mci_open = False
        self.winmm = ctypes.WinDLL("winmm") if WINDOWS_AUDIO_AVAILABLE else None
        if self.winmm:
            self.winmm.mciSendStringW.argtypes = [
                ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_wchar),
                ctypes.c_uint, ctypes.c_void_p
            ]
            self.winmm.mciSendStringW.restype = ctypes.c_uint
            self.winmm.mciGetErrorStringW.argtypes = [
                ctypes.c_uint, ctypes.POINTER(ctypes.c_wchar), ctypes.c_uint
            ]
            self.winmm.mciGetErrorStringW.restype = ctypes.c_int
        self._layout()
        self.show_home()
        self._load_track(0, False)
        self.after(250, self._tick)

    def track(self, title, artist, album, duration, genre, color, liked=False):
        return {"title": title, "artist": artist, "album": album,
                "duration": duration, "genre": genre, "color": color,
                "liked": liked, "path": None}

    # ---------------- Main layout ----------------
    def _layout(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.sidebar = tk.Frame(self, bg=SIDEBAR, width=225)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        self.main = tk.Frame(self, bg=BG)
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.grid_rowconfigure(1, weight=1)
        self.main.grid_columnconfigure(0, weight=1)

        self._sidebar()
        self._header()
        self._player_bar()

    def _sidebar(self):
        brand = tk.Frame(self.sidebar, bg=SIDEBAR)
        brand.pack(fill="x", padx=22, pady=(25, 4))
        logo = tk.Canvas(brand, width=39, height=39, bg=SIDEBAR, highlightthickness=0)
        logo.pack(side="left")
        logo.create_oval(3, 3, 36, 36, outline=PURPLE, width=2)
        logo.create_arc(9, 9, 30, 30, start=35, extent=290, style="arc", outline=CYAN, width=3)
        logo.create_oval(16, 16, 23, 23, fill=PURPLE, outline="")
        tk.Label(brand, text="PULSEWAVE", bg=SIDEBAR, fg=TEXT, font=(FONT, 22, "bold")).pack(side="left", padx=8)
        tk.Label(self.sidebar, text="YOUR SOUND. YOUR SPACE.", bg=SIDEBAR, fg=PURPLE,
                 font=(FONT, 8, "bold")).pack(anchor="w", padx=25, pady=(3, 28))

        self.nav = {}
        self._side_heading("WORKSPACE")
        for name in ("Home", "My Library", "Discover", "Now Playing"):
            self._nav_button(name)
        self._side_heading("YOUR COLLECTION")
        for name in ("Playlists", "Liked Songs", "Recently Played"):
            self._nav_button(name)

        tk.Frame(self.sidebar, bg=SIDEBAR).pack(fill="both", expand=True)
        tk.Button(self.sidebar, text="＋   Import music", command=self.import_music,
                  bg=PURPLE, fg="white", activebackground="#7549D2", activeforeground="white",
                  relief="flat", bd=0, font=(FONT, 10, "bold"), cursor="hand2").pack(fill="x", padx=14, pady=(0, 11), ipady=10)
        engine_text = "WINDOWS AUDIO READY" if WINDOWS_AUDIO_AVAILABLE else "WINDOWS ONLY"
        tk.Label(self.sidebar, text=engine_text,
                 bg=SIDEBAR, fg=CYAN if WINDOWS_AUDIO_AVAILABLE else "#68718C",
                 font=(FONT, 8, "bold")).pack(pady=(0, 5))
        tk.Label(self.sidebar, text="DESKTOP EDITION  •  3.0", bg=SIDEBAR, fg="#626A83",
                 font=(FONT, 8)).pack(pady=(0, 16))

    def _side_heading(self, text):
        tk.Label(self.sidebar, text=text, bg=SIDEBAR, fg="#68718C",
                 font=(FONT, 8, "bold")).pack(anchor="w", padx=24, pady=(7, 9))

    def _nav_button(self, name):
        # The blank icon slot is reserved for your own PNG/SVG-style icon later.
        holder = tk.Frame(self.sidebar, bg=SIDEBAR)
        holder.pack(fill="x", padx=10, pady=2)
        icon_slot = tk.Canvas(holder, width=24, height=22, bg=SIDEBAR,
                              highlightthickness=0, bd=0)
        icon_slot.pack(side="left", padx=(13, 9))
        b = tk.Button(holder, text=name, anchor="w",
                      command=lambda n=name: self.navigate(n), bg=SIDEBAR, fg=MUTED,
                      activebackground=PANEL2, activeforeground=TEXT, relief="flat", bd=0,
                      font=(FONT, 10), cursor="hand2")
        b.pack(side="left", fill="x", expand=True, ipady=9)
        self.nav[name] = b

    def _header(self):
        header = tk.Frame(self.main, bg=BG, height=88)
        header.grid(row=0, column=0, sticky="ew", padx=28)
        header.grid_columnconfigure(1, weight=1)
        self.heading = tk.Label(header, text="Good evening.", bg=BG, fg=TEXT, font=(FONT, 23, "bold"))
        self.heading.grid(row=0, column=0, sticky="w", pady=(19, 0))
        self.subheading = tk.Label(header, text="Find the soundtrack to your moment.",
                                   bg=BG, fg=MUTED, font=(FONT, 9))
        self.subheading.grid(row=1, column=0, sticky="w", pady=(1, 13))

        search = tk.Frame(header, bg=PANEL, highlightbackground="#292E45", highlightthickness=1)
        search.grid(row=0, column=2, rowspan=2, sticky="e", pady=20)
        tk.Label(search, text="⌕", bg=PANEL, fg=MUTED, font=(FONT, 17)).pack(side="left", padx=(10, 4))
        self.search_var = tk.StringVar()
        entry = tk.Entry(search, textvariable=self.search_var, bg=PANEL, fg=TEXT,
                         insertbackground=TEXT, relief="flat", bd=0, font=(FONT, 10), width=24)
        entry.pack(side="left", padx=(0, 12), ipady=10)
        entry.bind("<KeyRelease>", self._search)
        entry.bind("<Return>", lambda e: self.show_library())

        content_area = tk.Frame(self.main, bg=BG)
        content_area.grid(row=1, column=0, sticky="nsew", padx=(28, 12), pady=(0, 13))
        content_area.grid_rowconfigure(0, weight=1)
        content_area.grid_columnconfigure(0, weight=1)

        self.content_canvas = tk.Canvas(
            content_area, bg=BG, highlightthickness=0, bd=0
        )
        self.content_scrollbar = tk.Scrollbar(
            content_area, orient="vertical", command=self.content_canvas.yview,
            bg=SIDEBAR, troughcolor=BG, activebackground=PURPLE,
            highlightthickness=0, bd=0, width=11
        )
        self.content_canvas.configure(yscrollcommand=self.content_scrollbar.set)
        self.content_canvas.grid(row=0, column=0, sticky="nsew")
        self.content_scrollbar.grid(row=0, column=1, sticky="ns")

        self.content = tk.Frame(self.content_canvas, bg=BG)
        self.content_window = self.content_canvas.create_window(
            (0, 0), window=self.content, anchor="nw"
        )
        self.content.bind("<Configure>", self._update_content_scrollregion)
        self.content_canvas.bind("<Configure>", self._resize_content_window)
        self.content_canvas.bind("<Enter>", self._bind_content_mousewheel)
        self.content_canvas.bind("<Leave>", self._unbind_content_mousewheel)

    def _player_bar(self):
        bar = tk.Frame(self, bg="#111321", height=104, highlightbackground="#292E45", highlightthickness=1)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(1, weight=1)
        bar.grid_columnconfigure(2, weight=1)
        bar.grid_columnconfigure(3, weight=1)

        self.mini_art = tk.Canvas(bar, width=57, height=57, bg="#111321", highlightthickness=0)
        self.mini_art.grid(row=0, column=0, rowspan=2, padx=(20, 10), pady=17)
        info = tk.Frame(bar, bg="#111321")
        info.grid(row=0, column=1, rowspan=2, sticky="w")
        self.now_title = tk.Label(info, text="", bg="#111321", fg=TEXT, font=(FONT, 10, "bold"))
        self.now_title.pack(anchor="w")
        self.now_artist = tk.Label(info, text="", bg="#111321", fg=MUTED, font=(FONT, 9))
        self.now_artist.pack(anchor="w", pady=(3, 0))
        self.like_btn = tk.Button(info, text="♡", command=self.toggle_current_like, bg="#111321",
                                  fg=MUTED, activebackground="#111321", activeforeground=PINK,
                                  relief="flat", bd=0, font=(FONT, 15), cursor="hand2")
        self.like_btn.pack(anchor="w")

        controls = tk.Frame(bar, bg="#111321")
        controls.grid(row=0, column=2, sticky="s", pady=(9, 0))
        self.shuffle_btn = self._icon_control(controls, "shuffle", self.toggle_shuffle)
        self.shuffle_btn.pack(side="left", padx=5)
        self._icon_control(controls, "previous", self.previous).pack(side="left", padx=5)
        self.play_btn = tk.Button(controls, text="▶", command=self.toggle_play, bg=PURPLE, fg="white",
                                  activebackground="#7549D2", activeforeground="white", relief="flat",
                                  bd=0, font=(FONT, 13, "bold"), cursor="hand2", width=4)
        self.play_btn.pack(side="left", padx=8, ipady=4)
        self._icon_control(controls, "next", self.next).pack(side="left", padx=5)
        self.repeat_btn = self._icon_control(controls, "repeat", self.toggle_repeat)
        self.repeat_btn.pack(side="left", padx=5)

        progress = tk.Frame(bar, bg="#111321")
        progress.grid(row=1, column=2, sticky="new", padx=6, pady=(0, 12))
        self.elapsed = tk.Label(progress, text="0:00", bg="#111321", fg=MUTED, font=(FONT, 8))
        self.elapsed.pack(side="left", padx=(0, 7))
        self.seek = PulseSlider(progress, self._seek_change, maximum=244,
                                width=340, height=24, accent=PURPLE)
        self.seek.pack(side="left", fill="x", expand=True)
        self.total = tk.Label(progress, text="4:04", bg="#111321", fg=MUTED, font=(FONT, 8))
        self.total.pack(side="left", padx=(7, 0))

        volume = tk.Frame(bar, bg="#111321")
        volume.grid(row=0, column=3, rowspan=2, sticky="e", padx=22)
        tk.Label(volume, text="♫", bg="#111321", fg=PINK, font=(FONT, 15, "bold")).pack(side="left", padx=(0, 5))
        self.volume_scale = PulseSlider(volume, self._volume_change, value=72,
                                        maximum=100, width=125, height=28,
                                        accent=PINK, background="#111321")
        self.volume_scale.pack(side="left")

    def _control(self, parent, text, command, color=TEXT):
        return tk.Button(parent, text=text, command=command, bg="#111321", fg=color,
                         activebackground="#111321", activeforeground=PURPLE,
                         relief="flat", bd=0, font=(FONT, 15, "bold"), cursor="hand2")

    def _icon_control(self, parent, kind, command):
        canvas = tk.Canvas(parent, width=34, height=34, bg="#111321",
                           highlightthickness=0, cursor="hand2")
        color = MUTED
        if kind == "previous":
            canvas.create_polygon(9, 17, 20, 8, 20, 26, fill=color, outline="")
            canvas.create_rectangle(7, 8, 10, 26, fill=color, outline="")
            canvas.create_polygon(20, 17, 30, 8, 30, 26, fill=color, outline="")
        elif kind == "next":
            canvas.create_polygon(25, 17, 14, 8, 14, 26, fill=color, outline="")
            canvas.create_rectangle(24, 8, 27, 26, fill=color, outline="")
            canvas.create_polygon(14, 17, 4, 8, 4, 26, fill=color, outline="")
        elif kind == "shuffle":
            canvas.create_line(5, 10, 11, 10, 22, 24, 29, 24, fill=color, width=2)
            canvas.create_line(5, 24, 11, 24, 22, 10, 29, 10, fill=color, width=2)
            canvas.create_line(24, 6, 29, 10, 24, 14, fill=color, width=2)
            canvas.create_line(24, 20, 29, 24, 24, 28, fill=color, width=2)
        elif kind == "repeat":
            canvas.create_arc(6, 7, 28, 28, start=35, extent=285, style="arc", outline=color, width=2)
            canvas.create_polygon(23, 6, 30, 9, 24, 14, fill=color, outline="")
            canvas.create_line(11, 17, 23, 17, fill=color, width=2)
        canvas.bind("<Button-1>", lambda event: command())
        canvas.bind("<Enter>", lambda event: canvas.configure(bg=PANEL2))
        canvas.bind("<Leave>", lambda event: canvas.configure(bg="#111321"))
        canvas.configure(takefocus=1)
        canvas.kind = kind
        return canvas

    # ---------------- Reusable visual components ----------------
    def button(self, parent, text, command, color=PURPLE):
        return tk.Button(parent, text=text, command=command, bg=color, fg=TEXT,
                         activebackground="#7549D2", activeforeground=TEXT,
                         relief="flat", bd=0, font=(FONT, 9, "bold"),
                         cursor="hand2", padx=14, pady=7)

    def section(self, parent, eyebrow, title):
        box = tk.Frame(parent, bg=BG)
        box.pack(fill="x", pady=(7, 0))
        tk.Label(box, text=eyebrow, bg=BG, fg=PURPLE, font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(box, text=title, bg=BG, fg=TEXT, font=(FONT, 16, "bold")).pack(anchor="w", pady=(3, 0))

    def draw_art(self, canvas, size, color):
        canvas.delete("all")
        canvas.create_rectangle(0, 0, size, size, fill=color, outline="")
        canvas.create_oval(size*.12, size*.12, size*.88, size*.88, outline="#FFFFFF", width=1)
        canvas.create_oval(size*.26, size*.26, size*.74, size*.74, outline="#FFFFFF", width=2)
        canvas.create_oval(size*.43, size*.43, size*.57, size*.57, fill="#FFFFFF", outline="")
        canvas.create_arc(size*.05, size*.15, size*.95, size*.95, start=205, extent=120,
                          style="arc", outline=CYAN, width=3)

    def _update_content_scrollregion(self, event=None):
        self.content_canvas.configure(
            scrollregion=self.content_canvas.bbox("all")
        )

    def _resize_content_window(self, event):
        self.content_canvas.itemconfigure(
            self.content_window, width=event.width
        )

    def _bind_content_mousewheel(self, event=None):
        self.bind_all("<MouseWheel>", self._on_content_mousewheel)
        self.bind_all("<Button-4>", self._on_content_mousewheel)
        self.bind_all("<Button-5>", self._on_content_mousewheel)

    def _unbind_content_mousewheel(self, event=None):
        self.unbind_all("<MouseWheel>")
        self.unbind_all("<Button-4>")
        self.unbind_all("<Button-5>")

    def _on_content_mousewheel(self, event):
        if getattr(event, "num", None) == 4:
            self.content_canvas.yview_scroll(-3, "units")
        elif getattr(event, "num", None) == 5:
            self.content_canvas.yview_scroll(3, "units")
        else:
            self.content_canvas.yview_scroll(
                int(-event.delta / 120 * 3), "units"
            )

    def clear(self):
        for widget in self.content.winfo_children():
            widget.destroy()
        self.content_canvas.yview_moveto(0)
        self.after_idle(self._update_content_scrollregion)

    def page(self, title, subtitle):
        self.heading.configure(text=title)
        self.subheading.configure(text=subtitle)

    # ---------------- Pages ----------------
    def navigate(self, name):
        for key, btn in self.nav.items():
            btn.configure(bg=PANEL2 if key == name else SIDEBAR, fg=TEXT if key == name else MUTED)
        {"Home": self.show_home, "My Library": self.show_library, "Discover": self.show_discover,
         "Now Playing": self.show_now_playing, "Playlists": self.show_playlists,
         "Liked Songs": self.show_liked, "Recently Played": self.show_recent}[name]()

    def show_home(self):
        self.clear()
        self.page("Good evening.", "Find the soundtrack to your moment.")
        hero = tk.Frame(self.content, bg="#272044", height=215, highlightbackground="#45366D", highlightthickness=1)
        hero.pack(fill="x", pady=(3, 19))
        hero.pack_propagate(False)
        left = tk.Frame(hero, bg="#272044")
        left.pack(side="left", fill="both", expand=True, padx=28, pady=22)
        tk.Label(left, text="THE PULSEWAVE EXPERIENCE", bg="#272044", fg="#C5A9FF",
                 font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(left, text="Soundtrack your\nown universe.", bg="#272044", fg=TEXT,
                 font=(FONT, 28, "bold"), justify="left").pack(anchor="w", pady=(8, 4))
        tk.Label(left, text="A little more feeling in every frequency.", bg="#272044",
                 fg="#C7C0DD", font=(FONT, 10)).pack(anchor="w")
        self.button(left, "Explore your library  →", self.show_library, "#7146D9").pack(anchor="w", pady=13, ipady=4)
        art = tk.Canvas(hero, width=175, height=175, bg="#272044", highlightthickness=0)
        art.pack(side="right", padx=30, pady=19)
        self.draw_art(art, 175, "#7250C4")

        self.section(self.content, "CURATED FOR YOU", "Made for your mood")
        cards = tk.Frame(self.content, bg=BG)
        cards.pack(fill="x", pady=(9, 17))
        moods = [("Night Drives", "Neon lights. Endless roads.", "#493B83", "◒"),
                 ("Focus Mode", "Find your frequency.", "#245B70", "⌁"),
                 ("Chill / Unwind", "Slow down and breathe.", "#75466E", "☾")]
        for name, desc, color, symbol in moods:
            card = tk.Frame(cards, bg=PANEL, highlightbackground="#292E45", highlightthickness=1, cursor="hand2")
            card.pack(side="left", fill="both", expand=True, padx=(0, 10))
            tile = tk.Canvas(card, height=78, bg=color, highlightthickness=0)
            tile.pack(fill="x", padx=9, pady=(9, 7))
            tile.create_text(24, 39, text=symbol, fill="white", font=(FONT, 30, "bold"), anchor="w")
            tk.Label(card, text=name, bg=PANEL, fg=TEXT, font=(FONT, 10, "bold")).pack(anchor="w", padx=12)
            tk.Label(card, text=desc, bg=PANEL, fg=MUTED, font=(FONT, 8)).pack(anchor="w", padx=12, pady=(3, 10))
            for w in (card, tile):
                w.bind("<Button-1>", lambda e, n=name: self.open_playlist(n))
        self.section(self.content, "YOUR LIBRARY", "Recently added")
        self.track_table(list(range(min(8, len(self.tracks)))))

    def show_library(self):
        self.clear()
        self.page("Your library", "Every track, all in one place.")
        top = tk.Frame(self.content, bg=BG)
        top.pack(fill="x", pady=(3, 12))
        self.button(top, "＋  Import tracks", self.import_music, "#7146D9").pack(side="left", ipady=4)
        tk.Label(top, text=f"{len(self.tracks)} TRACKS", bg=BG, fg=MUTED,
                 font=(FONT, 8, "bold")).pack(side="right", pady=9)
        self.track_table(list(range(len(self.tracks))))

    def show_discover(self):
        self.clear()
        self.page("Discover", "A fresh corner of the internet for your ears.")

        # Featured editorial banner
        feature = tk.Frame(self.content, bg="#202D48", height=150,
                           highlightbackground="#354767", highlightthickness=1)
        feature.pack(fill="x", pady=(3, 14))
        feature.pack_propagate(False)
        copy = tk.Frame(feature, bg="#202D48")
        copy.pack(side="left", fill="both", expand=True, padx=22, pady=17)
        tk.Label(copy, text="PULSEWAVE SELECTS  /  THIS WEEK", bg="#202D48",
                 fg=CYAN, font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(copy, text="Find your next\nrepeat obsession.", bg="#202D48",
                 fg=TEXT, font=(FONT, 22, "bold"), justify="left").pack(anchor="w", pady=(5, 3))
        tk.Label(copy, text="Hand-picked sounds from your collection.",
                 bg="#202D48", fg="#B8C4D8", font=(FONT, 9)).pack(anchor="w")
        self.button(feature, "SURPRISE ME  ✦", self.surprise_me, "#7654D8").pack(
            side="right", padx=22, pady=48, ipady=5)

        self.section(self.content, "PICK A VIBE", "Explore by mood")
        moods = [
            ("☾", "Late Night", "Dreamy • atmospheric", "#493B83", "Dream Pop"),
            ("⚡", "High Energy", "Electronic • synth", "#245B70", "Electronic"),
            ("✿", "Easy Listening", "Soft • mellow", "#75466E", "Indie"),
        ]
        mood_row = tk.Frame(self.content, bg=BG)
        mood_row.pack(fill="x", pady=(8, 15))
        for symbol, title, subtitle, color, genre in moods:
            card = tk.Frame(mood_row, bg=PANEL, highlightbackground="#292E45",
                            highlightthickness=1, cursor="hand2")
            card.pack(side="left", fill="both", expand=True, padx=(0, 9))
            art = tk.Canvas(card, height=76, bg=color, highlightthickness=0)
            art.pack(fill="x", padx=8, pady=(8, 7))
            art.create_text(24, 38, text=symbol, fill="white", font=(FONT, 27, "bold"), anchor="w")
            tk.Label(card, text=title, bg=PANEL, fg=TEXT,
                     font=(FONT, 10, "bold")).pack(anchor="w", padx=11)
            tk.Label(card, text=subtitle, bg=PANEL, fg=MUTED,
                     font=(FONT, 8)).pack(anchor="w", padx=11, pady=(2, 9))
            for widget in (card, art):
                widget.bind("<Button-1>", lambda e, g=genre: self.filter_genre(g))

        self.section(self.content, "GENRE RADAR", "Browse your sound")
        genre_row = tk.Frame(self.content, bg=BG)
        genre_row.pack(fill="x", pady=(8, 12))
        for genre, color in [("Electronic", "#473D85"), ("Synthwave", "#245B70"),
                             ("Indie", "#854D71"), ("Dream Pop", "#365C83"),
                             ("Imported", "#66523E")]:
            tk.Button(genre_row, text=genre, command=lambda g=genre: self.filter_genre(g),
                      bg=color, fg=TEXT, activebackground=PURPLE, activeforeground=TEXT,
                      relief="flat", bd=0, font=(FONT, 8, "bold"),
                      cursor="hand2", padx=12, pady=8).pack(side="left", padx=(0, 7))

        self.section(self.content, "A GOOD PLACE TO START", "Your personal discoveries")
        picks = list(range(min(6, len(self.tracks))))
        self.track_table(picks)

    def surprise_me(self):
        if self.tracks:
            self.play_track(random.randrange(len(self.tracks)))

    def show_playlists(self):
        self.clear()
        self.page("Your playlists", "Collections for every version of you.")
        for name, indices in self.playlists.items():
            row = tk.Frame(self.content, bg=PANEL, highlightbackground="#292E45", highlightthickness=1)
            row.pack(fill="x", pady=6)
            art = tk.Canvas(row, width=62, height=62, bg=PANEL, highlightthickness=0)
            art.pack(side="left", padx=12, pady=9)
            self.draw_art(art, 62, self.playlist_color(name))
            info = tk.Frame(row, bg=PANEL)
            info.pack(side="left", fill="both", expand=True, pady=12)
            tk.Label(info, text=name, bg=PANEL, fg=TEXT, font=(FONT, 11, "bold")).pack(anchor="w")
            tk.Label(info, text=f"{len(indices)} tracks  •  Personal collection", bg=PANEL,
                     fg=MUTED, font=(FONT, 8)).pack(anchor="w", pady=(4, 0))
            self.button(row, "Open playlist  →", lambda n=name: self.open_playlist(n), PANEL2).pack(side="right", padx=14, pady=13, ipady=4)
        self.button(self.content, "＋  Create playlist", self.create_playlist, "#7146D9").pack(anchor="w", pady=14, ipady=4)

    def open_playlist(self, name):
        self.clear()
        self.page(name, "A collection made for this moment.")
        color = self.playlist_color(name)
        hero = tk.Frame(self.content, bg=color, height=125)
        hero.pack(fill="x", pady=(3, 15))
        hero.pack_propagate(False)
        tk.Label(hero, text="PLAYLIST", bg=color, fg="#E4D7FF", font=(FONT, 8, "bold")).pack(anchor="w", padx=20, pady=(17, 4))
        tk.Label(hero, text=name, bg=color, fg=TEXT, font=(FONT, 23, "bold")).pack(anchor="w", padx=20)
        indices = self.playlists.get(name, [])
        tk.Label(hero, text=f"{len(indices)} tracks  •  PULSEWAVE collection", bg=color, fg="#E0D7EE",
                 font=(FONT, 8)).pack(anchor="w", padx=20)
        self.button(self.content, "▶  Play playlist", lambda: self.play_collection(indices), "#7146D9").pack(anchor="w", pady=(0, 12), ipady=4)
        self.track_table(indices)

    def show_liked(self):
        self.clear()
        self.page("Liked songs", "The tracks you want to keep close.")
        self.track_table([i for i, t in enumerate(self.tracks) if t["liked"]])

    def show_recent(self):
        self.clear()
        self.page("Recently played", "Pick up right where you left off.")
        self.track_table(self.recent)

    def playlist_color(self, name):
        return {"Night Drives": "#493B83", "Focus Mode": "#245B70",
                "Chill / Unwind": "#75466E"}.get(name, "#493B83")

    def show_now_playing(self):
        self.clear()
        self.page("Now playing", "A closer look at what's in the air.")
        t = self.tracks[self.current_index]
        wrap = tk.Frame(self.content, bg=BG)
        wrap.pack(fill="both", expand=True, pady=8)
        wrap.grid_columnconfigure(0, weight=1)
        wrap.grid_columnconfigure(1, weight=1)
        wrap.grid_rowconfigure(0, weight=1)

        art_frame = tk.Frame(wrap, bg=BG)
        art_frame.grid(row=0, column=0, sticky="nsew", padx=(5, 18), pady=8)
        self.large_art = tk.Canvas(art_frame, width=300, height=300, bg=BG, highlightthickness=0)
        self.large_art.pack(expand=True)
        self.draw_cover(self.large_art, 290, t["color"], t["title"])

        details = tk.Frame(wrap, bg=BG)
        details.grid(row=0, column=1, sticky="nsew", padx=(15, 5), pady=20)
        tk.Label(details, text="NOW PLAYING", bg=BG, fg=CYAN, font=(FONT, 9, "bold")).pack(anchor="w", pady=(10, 9))
        tk.Label(details, text=t["title"], bg=BG, fg=TEXT, font=(FONT, 25, "bold"),
                 wraplength=390, justify="left").pack(anchor="w")
        tk.Label(details, text=t["artist"] + "  •  " + t["album"], bg=BG, fg=MUTED,
                 font=(FONT, 11)).pack(anchor="w", pady=(8, 22))

        self.visualizer = tk.Canvas(details, height=145, bg=PANEL, highlightthickness=0)
        self.visualizer.pack(fill="x", pady=(0, 20))
        self._draw_visualizer()

        controls = tk.Frame(details, bg=BG)
        controls.pack(anchor="w", pady=5)
        self._icon_control(controls, "previous", self.previous).pack(side="left", padx=(0, 8))
        self.button(controls, "PLAY / PAUSE", self.toggle_play, PURPLE).pack(side="left", padx=8, ipady=5)
        self._icon_control(controls, "next", self.next).pack(side="left", padx=8)
        tk.Label(details, text="PULSEWAVE VISUALIZER  •  LIVE MOTION", bg=BG, fg="#68718C",
                 font=(FONT, 8, "bold")).pack(anchor="w", pady=(22, 0))

    def draw_cover(self, canvas, size, color, title):
        canvas.delete("all")
        canvas.create_rectangle(0, 0, size, size, fill=color, outline="")
        canvas.create_oval(size*.08, size*.08, size*.92, size*.92, outline="#FFFFFF", width=2)
        canvas.create_oval(size*.20, size*.20, size*.80, size*.80, outline="#D9D1FF", width=2)
        canvas.create_oval(size*.34, size*.34, size*.66, size*.66, outline=CYAN, width=3)
        canvas.create_oval(size*.45, size*.45, size*.55, size*.55, fill="#FFFFFF", outline="")
        canvas.create_arc(size*.03, size*.12, size*.97, size*.97, start=210, extent=115,
                          style="arc", outline="#F5B5DC", width=5)
        canvas.create_text(size/2, size*.83, text=title[:22].upper(), fill="white",
                           font=(FONT, max(8, size//27), "bold"))

    def _draw_visualizer(self):
        if not hasattr(self, "visualizer") or not self.visualizer.winfo_exists():
            return
        c = self.visualizer
        c.delete("all")
        w = max(200, c.winfo_width())
        h = max(100, c.winfo_height())
        count = 30
        gap = 5
        bw = max(3, (w - 40 - gap * (count - 1)) / count)
        phase = time.time() * (5 if self.is_playing else 1.3)
        for i in range(count):
            wave = abs(math.sin(phase + i * .48))
            envelope = .25 + .75 * abs(math.sin(i * .19 + phase * .35))
            height = (18 + wave * envelope * (h * .72 if self.is_playing else 22))
            x = 20 + i * (bw + gap)
            c.create_rectangle(x, h-height, x+bw, h, fill=CYAN if i % 4 == 0 else PURPLE,
                               outline="", width=0)
        self.after(85, self._draw_visualizer)

    # ---------------- Track table ----------------
    def track_table(self, indices):
        table = tk.Frame(self.content, bg=BG)
        table.pack(fill="x", pady=(7, 12))
        header = tk.Frame(table, bg=BG)
        header.pack(fill="x", pady=(0, 5))
        for text, width in [("#", 4), ("TITLE", 31), ("ALBUM", 23), ("GENRE", 14), ("TIME", 7)]:
            tk.Label(header, text=text, bg=BG, fg="#68718C", font=(FONT, 8, "bold"),
                     width=width, anchor="w").pack(side="left", padx=(7, 0))

        if not indices:
            tk.Label(table, text="Nothing here yet", bg=BG, fg=TEXT, font=(FONT, 15, "bold")).pack(pady=35)
            return

        for order, idx in enumerate(indices, 1):
            if idx >= len(self.tracks):
                continue
            t = self.tracks[idx]
            row = tk.Frame(table, bg=BG)
            row.pack(fill="x", pady=1)
            num = tk.Label(row, text=f"{order:02}", bg=BG, fg=MUTED, font=(FONT, 8), width=4, anchor="w")
            num.pack(side="left", padx=(7, 0), pady=5)
            cover = tk.Canvas(row, width=34, height=34, bg=BG, highlightthickness=0)
            cover.pack(side="left", padx=(0, 8), pady=3)
            self.draw_art(cover, 34, t["color"])
            info = tk.Frame(row, bg=BG, width=190)
            info.pack(side="left", padx=(0, 8), fill="y")
            info.pack_propagate(False)
            tk.Label(info, text=t["title"], bg=BG, fg=TEXT, font=(FONT, 9, "bold"),
                     anchor="w").pack(anchor="w", pady=(4, 0))
            tk.Label(info, text=t["artist"], bg=BG, fg=MUTED, font=(FONT, 8),
                     anchor="w").pack(anchor="w")
            tk.Label(row, text=t["album"], bg=BG, fg=MUTED, font=(FONT, 8),
                     width=23, anchor="w").pack(side="left", padx=(4, 0))
            tk.Label(row, text=t["genre"], bg=BG, fg=MUTED, font=(FONT, 8),
                     width=14, anchor="w").pack(side="left")
            tk.Label(row, text=time_text(t["duration"]), bg=BG, fg=MUTED,
                     font=(FONT, 8), width=7, anchor="w").pack(side="left")
            tk.Button(row, text="♥" if t["liked"] else "♡", command=lambda i=idx: self.toggle_like(i),
                      bg=BG, fg=PINK if t["liked"] else MUTED, activebackground=PANEL,
                      activeforeground=PINK, relief="flat", bd=0, font=(FONT, 12),
                      cursor="hand2").pack(side="right", padx=5)
            tk.Button(row, text="▶", command=lambda i=idx: self.play_track(i), bg=BG, fg=CYAN,
                      activebackground=PANEL, activeforeground=TEXT, relief="flat", bd=0,
                      font=(FONT, 9), cursor="hand2").pack(side="right", padx=5)
            for widget in (row, num, cover, info):
                widget.bind("<Double-Button-1>", lambda e, i=idx: self.play_track(i))
            row.bind("<Enter>", lambda e, r=row: r.configure(bg=PANEL))
            row.bind("<Leave>", lambda e, r=row: r.configure(bg=BG))

    # ---------------- Search / filters / imports ----------------
    def _search(self, event=None):
        query = self.search_var.get().strip().lower()
        if not query:
            if self.heading.cget("text") == "Search results":
                self.show_library()
            return
        self.clear()
        self.page("Search results", f"Matches for “{self.search_var.get()}”.")
        matches = []
        for i, t in enumerate(self.tracks):
            searchable = " ".join([t["title"], t["artist"], t["album"], t["genre"]]).lower()
            if query in searchable:
                matches.append(i)
        self.track_table(matches)

    def filter_genre(self, genre):
        self.clear()
        self.page(genre, "Explore tracks in this genre.")
        self.track_table([i for i, t in enumerate(self.tracks) if t["genre"] == genre])

    def import_music(self):
        paths = filedialog.askopenfilenames(title="Import music files",
            filetypes=[
                ("WAV audio (recommended)", "*.wav"),
                ("MP3 audio", "*.mp3"),
                ("Other Windows audio", "*.wma *.mid *.midi"),
                ("All files", "*.*")
            ])
        if not paths:
            return
        added = 0
        for path in paths:
            if any(t.get("path") == path for t in self.tracks):
                continue
            title = os.path.splitext(os.path.basename(path))[0]
            self.tracks.append(self.track(title, "Local import", "Your files", 210,
                                          "Imported", random.choice(["#5941A9", "#397F91", "#A34F77", "#9B694D"])))
            self.tracks[-1]["path"] = path
            added += 1
        if added:
            self.toast(f"Added {added} tracks to your library.")
        self.show_library()

    def create_playlist(self):
        name = simpledialog.askstring("Create playlist", "Enter a playlist name:", parent=self)
        if not name or not name.strip():
            return
        name = name.strip()
        if name in self.playlists:
            messagebox.showinfo("Already exists", "That playlist already exists.")
            return
        self.playlists[name] = []
        self.show_playlists()
        self.toast("Playlist created: " + name)

    # ---------------- Playback controls ----------------
    def _mci(self, command):
        if not WINDOWS_AUDIO_AVAILABLE:
            return 1
        return self.winmm.mciSendStringW(command, None, 0, None)

    def _mci_error_text(self, error):
        if not WINDOWS_AUDIO_AVAILABLE or not error:
            return "Unknown Windows audio error."
        buffer = ctypes.create_unicode_buffer(256)
        ok = self.winmm.mciGetErrorStringW(error, buffer, 256)
        if ok:
            return buffer.value
        return f"Windows Multimedia error code: {error}"

    def _mci_value(self, command):
        if not WINDOWS_AUDIO_AVAILABLE:
            return None
        buffer = ctypes.create_unicode_buffer(128)
        error = self.winmm.mciSendStringW(command, buffer, 128, None)
        if error:
            return None
        try:
            return int(buffer.value)
        except (TypeError, ValueError):
            return None

    def _stop_audio(self):
        if WINDOWS_AUDIO_AVAILABLE and self.mci_open:
            self._mci(f"stop {self.mci_alias}")
            self._mci(f"close {self.mci_alias}")
            self.mci_open = False

    def _start_audio(self, track, start_at=0):
        if not WINDOWS_AUDIO_AVAILABLE or not track.get("path"):
            return False
        path = os.path.abspath(track["path"]).replace('"', '')
        ext = os.path.splitext(path)[1].lower()
        if ext == ".wav":
            device_type = "waveaudio"
        elif ext in (".mp3", ".wma"):
            device_type = "mpegvideo"
        elif ext in (".mid", ".midi"):
            device_type = "sequencer"
        else:
            self.toast("Windows audio supports WAV, MP3, WMA and MIDI here.")
            return False

        self._stop_audio()
        error = self._mci(f'open "{path}" type {device_type} alias {self.mci_alias}')
        if error:
            detail = self._mci_error_text(error)
            messagebox.showerror(
                "PULSEWAVE audio error",
                f"Windows could not open this file:\\n\\n{os.path.basename(path)}\\n\\n"
                f"Windows says: {detail}\\n\\n"
                "Try a standard PCM WAV file. WAV is the recommended format "
                "for this version. MP3 playback depends on the Windows MCI "
                "decoder installed on your PC."
            )
            return False

        self.mci_open = True
        self._mci(f"set {self.mci_alias} time format milliseconds")
        self._mci(f"setaudio {self.mci_alias} volume to {int(self.volume * 10)}")
        if start_at > 0:
            self._mci(f"seek {self.mci_alias} to {int(start_at * 1000)}")
        error = self._mci(f"play {self.mci_alias}")
        if error:
            self._stop_audio()
            self.toast("Windows could not play this audio file.")
            return False

        length = self._mci_value(f"status {self.mci_alias} length")
        if length and length > 0:
            self.duration = length / 1000
            self.seek.configure_max(self.duration)
            self.total.configure(text=time_text(self.duration))
        return True

    def _load_track(self, index, play=True):
        if not self.tracks:
            return
        self._stop_audio()
        self.current_index = index % len(self.tracks)
        track = self.tracks[self.current_index]
        self.position = 0.0
        self.duration = track["duration"]
        self.seek.configure_max(self.duration)
        self.seek.set(0)
        self.elapsed.configure(text="0:00")
        self.total.configure(text=time_text(self.duration))
        self.now_title.configure(text=track["title"][:28])
        self.now_artist.configure(text=track["artist"])
        self.like_btn.configure(text="♥" if track["liked"] else "♡",
                                fg=PINK if track["liked"] else MUTED)
        self.draw_art(self.mini_art, 57, track["color"])
        self.is_playing = bool(play)
        self.play_btn.configure(text="❚❚" if play else "▶")
        if play:
            self.recent.insert(0, self.current_index)
            self.recent = list(dict.fromkeys(self.recent))[:15]
            if track.get("path"):
                if not self._start_audio(track):
                    self.is_playing = False
                    self.play_btn.configure(text="▶")
            else:
                self.toast("Preview mode: timeline can move. Import audio for sound.")

    def play_track(self, index):
        self._load_track(index, True)
        self.toast("Now playing: " + self.tracks[index]["title"])

    def play_collection(self, indices):
        if indices:
            self.play_track(indices[0])

    def toggle_play(self):
        track = self.tracks[self.current_index]
        if track.get("path") and WINDOWS_AUDIO_AVAILABLE:
            if self.is_playing:
                self._mci(f"pause {self.mci_alias}")
                self.is_playing = False
            else:
                if not self.mci_open:
                    self.is_playing = self._start_audio(track, self.position)
                else:
                    error = self._mci(f"resume {self.mci_alias}")
                    if error:
                        self.is_playing = self._start_audio(track, self.position)
                    else:
                        self.is_playing = True
        else:
            # Preview mode: animate the timeline even when this default entry
            # has no local audio file attached.
            self.is_playing = not self.is_playing
            if self.is_playing:
                self.toast("Preview mode: timeline is moving. Import audio for sound.")
        self.play_btn.configure(text="❚❚" if self.is_playing else "▶")

    def next(self):
        if self.shuffle and len(self.tracks) > 1:
            choices = [i for i in range(len(self.tracks)) if i != self.current_index]
            index = random.choice(choices)
        else:
            index = (self.current_index + 1) % len(self.tracks)
        self._load_track(index, True)

    def previous(self):
        if self.position > 3:
            self.position = 0
            self.seek.set(0)
            self.elapsed.configure(text="0:00")
        else:
            self._load_track((self.current_index - 1) % len(self.tracks), True)

    def toggle_shuffle(self):
        self.shuffle = not self.shuffle
        self.shuffle_btn.itemconfigure("all", fill=CYAN if self.shuffle else MUTED, outline=CYAN if self.shuffle else MUTED)
        self.toast("Shuffle " + ("enabled" if self.shuffle else "disabled"))

    def toggle_repeat(self):
        self.repeat = not self.repeat
        self.repeat_btn.itemconfigure("all", fill=CYAN if self.repeat else MUTED, outline=CYAN if self.repeat else MUTED)
        self.toast("Repeat " + ("enabled" if self.repeat else "disabled"))

    def toggle_current_like(self):
        self.toggle_like(self.current_index)

    def toggle_like(self, index):
        if index < 0 or index >= len(self.tracks):
            return
        self.tracks[index]["liked"] = not self.tracks[index]["liked"]
        if index == self.current_index:
            self.like_btn.configure(text="♥" if self.tracks[index]["liked"] else "♡",
                                    fg=PINK if self.tracks[index]["liked"] else MUTED)
        self.toast("Added to Liked Songs" if self.tracks[index]["liked"] else "Removed from Liked Songs")
        if self.heading.cget("text") == "Liked songs":
            self.show_liked()

    def _seek_change(self, value):
        self.elapsed.configure(text=time_text(float(value)))
        if not getattr(self.seek, "dragging", False):
            self.position = float(value)
            if self.mci_open:
                self._mci(f"seek {self.mci_alias} to {int(self.position * 1000)}")
                if self.is_playing:
                    self._mci(f"play {self.mci_alias}")

    def _volume_change(self, value):
        self.volume = int(float(value))
        if self.mci_open:
            self._mci(f"setaudio {self.mci_alias} volume to {self.volume * 10}")

    def _tick(self):
        if self.is_playing:
            track = self.tracks[self.current_index]
            if track.get("path") and self.mci_open:
                current_ms = self._mci_value(f"status {self.mci_alias} position")
                length_ms = self._mci_value(f"status {self.mci_alias} length")
                mode_buffer = ctypes.create_unicode_buffer(128)
                self.winmm.mciSendStringW(
                    f"status {self.mci_alias} mode", mode_buffer, 128, None
                )
                if current_ms is not None:
                    self.position = current_ms / 1000
                if length_ms and length_ms > 0:
                    self.duration = length_ms / 1000
                    self.seek.configure_max(self.duration)
                    self.total.configure(text=time_text(self.duration))
                if mode_buffer.value.lower() == "stopped":
                    if self.repeat:
                        self._start_audio(track)
                    else:
                        self.next()
            else:
                self.position += 0.25
                if self.position >= self.duration:
                    if self.repeat:
                        self.position = 0
                    else:
                        self.next()
            if not getattr(self.seek, 'dragging', False):
                self.seek.set(min(self.position, self.duration))
                self.elapsed.configure(text=time_text(self.position))
        self.after(250, self._tick)

    # ---------------- Feedback ----------------
    def toast(self, message):
        if self.toast_job:
            self.after_cancel(self.toast_job)
        if hasattr(self, "toast_label") and self.toast_label.winfo_exists():
            self.toast_label.destroy()
        self.toast_label = tk.Label(self, text=message, bg="#30264C", fg=TEXT,
                                    font=(FONT, 9, "bold"), padx=17, pady=9)
        self.toast_label.place(relx=0.5, rely=0.84, anchor="center")
        self.toast_job = self.after(2100, self.toast_label.destroy)
