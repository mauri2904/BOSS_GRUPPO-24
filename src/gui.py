
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk


BG = "#0B1020"
SIDE = "#11192D"
CARD = "#18243A"
CARD_2 = "#23324D"
BORDER = "#35445E"
WHITE = "#F5F7FF"
MUTED = "#A5B5D2"
PURPLE = "#8269FF"
CYAN = "#29E0CC"
PINK = "#FF77A8"
YELLOW = "#F6CA72"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class Icon(tk.Canvas):
    """Icone vettoriali disegnate direttamente nella GUI."""

    def __init__(
        self, parent, kind,
        color=CYAN, bg=CARD, size=48
    ):
        super().__init__(
            parent,
            width=size,
            height=size,
            bg=bg,
            bd=0,
            highlightthickness=0
        )

        s = size / 48

        def line(*points):
            self.create_line(
                *[v * s for v in points],
                fill=color,
                width=3 * s,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND
            )

        def box(x1, y1, x2, y2):
            self.create_rectangle(
                x1*s, y1*s, x2*s, y2*s,
                outline=color,
                width=3*s
            )

        if kind == "video":
            box(5, 9, 43, 39)
            self.create_polygon(
                19*s, 16*s, 19*s, 32*s,
                33*s, 24*s, fill=color
            )

        elif kind == "webcam":
            box(6, 14, 42, 37)
            self.create_oval(
                17*s, 18*s, 31*s, 32*s,
                outline=color, width=3*s
            )
            line(14, 14, 19, 9, 29, 9, 34, 14)

        elif kind == "mot17":
            line(
                5, 13, 18, 13, 24, 19,
                43, 19, 43, 40, 5, 40, 5, 13
            )
            line(11, 29, 37, 29)

        elif kind == "tracking":
            for pts in (
                (7, 17, 7, 7, 17, 7),
                (31, 7, 41, 7, 41, 17),
                (7, 31, 7, 41, 17, 41),
                (31, 41, 41, 41, 41, 31),
            ):
                line(*pts)

            self.create_oval(
                18*s, 18*s, 30*s, 30*s,
                outline=color, width=3*s
            )

        elif kind == "features":
            for y, knob in (
                (13, 18),
                (24, 31),
                (35, 16)
            ):
                line(7, y, 41, y)
                self.create_oval(
                    (knob-5)*s, (y-5)*s,
                    (knob+5)*s, (y+5)*s,
                    fill=bg,
                    outline=color,
                    width=3*s
                )

        elif kind == "metrics":
            line(6, 41, 43, 41)
            for x, top in (
                (10, 26),
                (22, 17),
                (34, 8)
            ):
                box(x, top, x+7, 40)

        elif kind == "spark":
            line(
                24, 5, 28, 19, 43, 24,
                28, 29, 24, 43, 20, 29,
                5, 24, 20, 19, 24, 5
            )


class BossGUI(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("BOSS 24  |  Tracking Studio")
        self.geometry("1160x740")
        self.minsize(1060, 700)
        self.configure(fg_color=BG)

        self.result = None
        self.mode = "video"
        self.video_path = None
        self.sequence_dir = None

        self.camera_id = ctk.StringVar(value="0")

        self.video_tracker = ctk.StringVar(
            value="ByteTrack"
        )

        self.mot_trackers = {
            key: ctk.BooleanVar(value=(key == "iou"))
            for key in ("iou", "deepsort", "bytetrack")
        }

        self.decorators = {
            key: ctk.BooleanVar(value=False)
            for key in ("vote", "smoothing", "border")
        }

        self.frame_steps = {
            step: ctk.BooleanVar(value=(step == 1))
            for step in (1, 2, 4, 8)
        }

        self.collect_metrics = ctk.BooleanVar(value=False)
        self.evaluate = ctk.BooleanVar(value=False)
        self.generate_plots = ctk.BooleanVar(value=False)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._sidebar()
        self._workspace()

        self._select_mode("video")
        self._show_page("source")

    def label(
        self, parent, text,
        size=13, color=WHITE,
        bold=False, **kwargs
    ):
        return ctk.CTkLabel(
            parent,
            text=text,
            text_color=color,
            font=(
                "Segoe UI",
                size,
                "bold" if bold else "normal"
            ),
            **kwargs
        )

    def panel(self, parent, color=CARD):
        return ctk.CTkFrame(
            parent,
            fg_color=color,
            corner_radius=17,
            border_width=1,
            border_color=BORDER
        )

    # ======================================
    # SIDEBAR
    # ======================================

    def _sidebar(self):
        side = ctk.CTkFrame(
            self,
            width=237,
            fg_color=SIDE,
            corner_radius=0
        )

        side.grid(
            row=0, column=0,
            sticky="nsew"
        )

        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(3, weight=1)

        brand = ctk.CTkFrame(
            side, fg_color="transparent"
        )

        brand.grid(
            row=0, column=0,
            sticky="w",
            padx=22, pady=(28, 37)
        )

        Icon(
            brand, "tracking",
            PURPLE, SIDE, 45
        ).pack(
            side="left", padx=(0, 10)
        )

        names = ctk.CTkFrame(
            brand, fg_color="transparent"
        )
        names.pack(side="left")

        self.label(
            names, "BOSS 24", 24, bold=True
        ).pack(anchor="w")

        self.label(
            names, "TRACKING STUDIO", 10, CYAN, True
        ).pack(anchor="w")

        self.label(
            side, "WORKSPACE", 11, MUTED, True
        ).grid(
            row=1, column=0,
            sticky="w",
            padx=23, pady=(0, 12)
        )

        nav = ctk.CTkFrame(
            side, fg_color="transparent"
        )
        nav.grid(
            row=2, column=0,
            sticky="ew", padx=12
        )

        self.nav_buttons = {}

        for page, title, symbol, tint in (
            ("source", "01   SORGENTE", "video", PURPLE),
            ("tracking", "02   TRACKING", "tracking", CYAN),
            ("metrics", "03   METRICHE", "metrics", PINK)
        ):
            row = ctk.CTkFrame(
                nav, fg_color="transparent"
            )
            row.pack(fill="x", pady=5)

            icon = Icon(
                row, symbol, tint, SIDE, 30
            )
            icon.pack(
                side="left", padx=(9, 4)
            )

            icon.bind(
                "<Button-1>",
                lambda _, p=page: self._show_page(p)
            )

            btn = ctk.CTkButton(
                row,
                text=title,
                height=48,
                corner_radius=11,
                anchor="w",
                fg_color="transparent",
                hover_color=CARD_2,
                text_color=WHITE,
                font=("Segoe UI", 12, "bold"),
                command=lambda p=page: self._show_page(p)
            )

            btn.pack(
                side="left",
                fill="x",
                expand=True
            )

            self.nav_buttons[page] = btn

        promo = self.panel(side, "#1C2945")
        promo.grid(
            row=4, column=0,
            sticky="ew",
            padx=15, pady=(10, 22)
        )

        Icon(
            promo, "spark",
            YELLOW, "#1C2945", 35
        ).pack(
            anchor="w", padx=15, pady=(12, 4)
        )

        self.label(
            promo, "UN'UNICA APPLICAZIONE",
            11, WHITE, True
        ).pack(anchor="w", padx=15)

        self.label(
            promo, "Video • Webcam • MOT17",
            11, MUTED
        ).pack(
            anchor="w",
            padx=15,
            pady=(3, 14)
        )

    # ======================================
    # AREA PRINCIPALE
    # ======================================

    def _workspace(self):
        main = ctk.CTkFrame(
            self,
            fg_color=BG,
            corner_radius=0
        )

        main.grid(
            row=0, column=1,
            sticky="nsew"
        )

        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(
            main, fg_color="transparent"
        )

        header.grid(
            row=0, column=0,
            sticky="ew",
            padx=27,
            pady=(22, 14)
        )

        header.grid_columnconfigure(0, weight=1)

        self.heading = self.label(
            header, "Scegli la sorgente",
            27, bold=True
        )

        self.heading.grid(
            row=0, column=0, sticky="w"
        )

        self.subtitle = self.label(
            header,
            "Configura il tracking in pochi passaggi.",
            12, MUTED
        )

        self.subtitle.grid(
            row=1, column=0, sticky="w"
        )

        self.ready_pill = ctk.CTkLabel(
            header,
            text="○  IN ATTESA",
            fg_color="#1C3044",
            text_color=MUTED,
            corner_radius=10,
            height=35,
            width=135,
            font=("Segoe UI", 11, "bold")
        )

        self.ready_pill.grid(
            row=0, column=1,
            rowspan=2, sticky="e"
        )

        host = ctk.CTkFrame(
            main, fg_color="transparent"
        )

        host.grid(
            row=1, column=0,
            sticky="nsew",
            padx=27
        )

        host.grid_rowconfigure(0, weight=1)
        host.grid_columnconfigure(0, weight=1)

        self.pages = {}

        for name in ("source", "tracking", "metrics"):
            page = ctk.CTkFrame(
                host, fg_color="transparent"
            )

            page.grid(
                row=0, column=0, sticky="nsew"
            )

            self.pages[name] = page

        self._source_page()
        self._tracking_page()
        self._metrics_page()

        footer = self.panel(main, SIDE)

        footer.grid(
            row=2, column=0,
            sticky="ew",
            padx=27,
            pady=(8, 21)
        )

        self.status = self.label(
            footer, "Seleziona un video.", 12, MUTED
        )

        self.status.pack(
            anchor="w", padx=18, pady=17
        )

    def _section(self, page, title, subtitle):
        self.label(
            page, title, 17, WHITE, True
        ).pack(anchor="w", pady=(0, 4))

        self.label(
            page, subtitle, 12, MUTED
        ).pack(anchor="w", pady=(0, 16))

    # ======================================
    # PAGINA 1 - SORGENTE
    # ======================================

    def _source_page(self):
        page = self.pages["source"]

        self._section(
            page,
            "01  DA DOVE VUOI PARTIRE?",
            "Scegli la modalità e carica la sorgente dal tuo computer."
        )

        row = ctk.CTkFrame(
            page, fg_color="transparent"
        )
        row.pack(fill="x", pady=(0, 20))

        for i in range(3):
            row.grid_columnconfigure(
                i, weight=1, uniform="source"
            )

        self.mode_cards = {}

        sources = (
            ("video", "FILE VIDEO", "MP4, AVI, MKV...", PURPLE),
            ("webcam", "WEBCAM LIVE", "Fotocamera in diretta", CYAN),
            ("mot17", "SEQUENZA MOT17", "Dataset e benchmark", PINK)
        )

        for col, (key, title, desc, tint) in enumerate(sources):

            card = self.panel(row)

            card.grid(
                row=0, column=col,
                sticky="nsew",
                padx=(
                    0 if col == 0 else 6,
                    0 if col == 2 else 6
                )
            )

            symbol = Icon(
                card, key, tint, CARD, 44
            )

            symbol.pack(
                anchor="w", padx=17, pady=(16, 5)
            )

            symbol.bind(
                "<Button-1>",
                lambda _, k=key: self._select_mode(k)
            )

            ctk.CTkButton(
                card,
                text=f"{title}\n{desc}",
                height=57,
                corner_radius=10,
                anchor="w",
                fg_color="transparent",
                hover_color=CARD_2,
                text_color=WHITE,
                font=("Segoe UI", 12, "bold"),
                command=lambda k=key: self._select_mode(k)
            ).pack(
                fill="x", padx=8, pady=(0, 9)
            )

            self.mode_cards[key] = (card, symbol)

        detail = self.panel(page, "#1C2941")
        detail.pack(fill="x", pady=(0, 19))

        self.source_details = ctk.CTkFrame(
            detail, fg_color="transparent"
        )

        self.source_details.pack(
            fill="x", padx=22, pady=20
        )

        hint = ctk.CTkFrame(
            page,
            fg_color="#153343",
            corner_radius=13
        )
        hint.pack(fill="x")

        self.label(
            hint,
            "✦  I risultati saranno salvati nella cartella BOSS 24.",
            12, CYAN
        ).pack(
            anchor="w", padx=18, pady=17
        )

    # ======================================
    # PAGINA 2 - TRACKING
    # ======================================

    def _tracking_page(self):
        page = self.pages["tracking"]

        self._section(
            page,
            "02  PERSONALIZZA IL TRACKING",
            "Seleziona il tracker e le funzionalità opzionali."
        )

        tracker_panel = self.panel(page)
        tracker_panel.pack(fill="x", pady=(0, 23))

        row = ctk.CTkFrame(
            tracker_panel, fg_color="transparent"
        )
        row.pack(
            anchor="w", padx=17, pady=(16, 7)
        )

        Icon(
            row, "tracking", CYAN, CARD, 36
        ).pack(
            side="left", padx=(0, 10)
        )

        self.label(
            row, "Algoritmi di tracking",
            16, WHITE, True
        ).pack(side="left")

        self.tracker_controls = ctk.CTkFrame(
            tracker_panel, fg_color="transparent"
        )

        self.tracker_controls.pack(
            fill="x",
            padx=20,
            pady=(7, 21)
        )

        heading = ctk.CTkFrame(
            page, fg_color="transparent"
        )
        heading.pack(fill="x", pady=(0, 11))

        Icon(
            heading, "features", PINK, BG, 35
        ).pack(
            side="left", padx=(0, 10)
        )

        self.label(
            heading, "FUNZIONALITÀ OPZIONALI",
            16, WHITE, True
        ).pack(side="left")

        grid = ctk.CTkFrame(
            page, fg_color="transparent"
        )
        grid.pack(fill="x")

        for col in range(3):
            grid.grid_columnconfigure(
                col, weight=1, uniform="decor"
            )

        decorators_info = (
            (
                "vote",
                "Class Voting",
                "Stabilizzazione della classe",
                YELLOW
            ),
            (
                "smoothing",
                "Smoothing",
                "Riduzione delle oscillazioni",
                CYAN
            ),
            (
                "border",
                "Border",
                "Controllo dei bordi",
                PINK
            )
        )

        for col, (key, name, desc, color) in enumerate(
            decorators_info
        ):

            tile = self.panel(grid, "#1C2941")

            tile.grid(
                row=0, column=col,
                sticky="nsew",
                padx=(
                    0 if col == 0 else 5,
                    0 if col == 2 else 5
                )
            )

            Icon(
                tile, "features",
                color, "#1C2941", 33
            ).pack(
                anchor="w", padx=15, pady=(15, 5)
            )

            ctk.CTkCheckBox(
                tile,
                text=name,
                variable=self.decorators[key],
                fg_color=PURPLE,
                hover_color="#6C54EA",
                text_color=WHITE,
                font=("Segoe UI", 12, "bold")
            ).pack(
                anchor="w",
                padx=15,
                pady=(0, 6)
            )

            self.label(
                tile, desc, 11, MUTED,
                wraplength=220
            ).pack(
                anchor="w",
                padx=15,
                pady=(0, 18)
            )

    # ======================================
    # PAGINA 3 - METRICHE
    # ======================================

    def _metrics_page(self):
        page = self.pages["metrics"]

        self.metrics_scroll = ctk.CTkScrollableFrame(
            page,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=PURPLE,
            scrollbar_button_hover_color=CYAN
        )

        self.metrics_scroll.pack(
            fill="both", expand=True
        )

        page = self.metrics_scroll

        self._section(
            page,
            "03  METRICHE E VALUTAZIONE",
            "Il tracking funziona anche senza metriche."
        )

        # ----------------------------------
        # 1. METRICHE DI STABILITÀ E TEMPI
        # ----------------------------------

        panel = self.panel(page)
        panel.pack(fill="x", pady=(0, 19))

        title = ctk.CTkFrame(
            panel, fg_color="transparent"
        )

        title.pack(
            fill="x",
            padx=20,
            pady=(18, 10)
        )

        Icon(
            title, "metrics", YELLOW, CARD, 34
        ).pack(
            side="left",
            padx=(0, 10)
        )

        self.label(
            title,
            "Calcola metriche di tracking",
            16, WHITE, True
        ).pack(side="left")

        self.metrics_switch = ctk.CTkSwitch(
            panel,
            text="Metriche di stabilità e tempi (opzionali)",
            variable=self.collect_metrics,
            command=self._update_plots_switch,
            fg_color=BORDER,
            progress_color=CYAN,
            button_color=WHITE,
            text_color=WHITE,
            font=("Segoe UI", 12, "bold")
        )

        self.metrics_switch.pack(
            anchor="w",
            padx=22,
            pady=(7, 9)
        )

        self.label(
            panel,
            "Tempi, FPS, IoU consecutiva, jitter e varianza dell'area.",
            12, MUTED
        ).pack(
            anchor="w",
            padx=22,
            pady=(0, 19)
        )

        # ----------------------------------
        # 2. GENERAZIONE GRAFICI
        # ----------------------------------
        # Posizionata subito dopo le metriche.
        # Dipende SOLO dalle metriche di
        # stabilità e tempi, non da TrackEval.

        self.plots_panel = self.panel(
            page, "#1C2941"
        )

        self.plots_panel.pack(
            fill="x",
            pady=(0, 15)
        )

        self.label(
            self.plots_panel,
            "GENERAZIONE GRAFICI",
            15, WHITE, True
        ).pack(
            anchor="w",
            padx=21,
            pady=(18, 12)
        )

        self.plots_switch = ctk.CTkSwitch(
            self.plots_panel,
            text="Genera automaticamente i grafici al termine",
            variable=self.generate_plots,
            fg_color=BORDER,
            progress_color=CYAN,
            button_color=WHITE,
            text_color=WHITE,
            font=("Segoe UI", 12, "bold")
        )

        self.plots_switch.pack(
            anchor="w",
            padx=22,
            pady=(0, 8)
        )

        self.label(
            self.plots_panel,
            "Disponibile solo se attivi le metriche "
            "di stabilità e tempi.",
            11, MUTED,
            wraplength=680,
            justify="left"
        ).pack(
            anchor="w",
            padx=22,
            pady=(0, 18)
        )

        # ----------------------------------
        # 3. OPZIONI MOT17
        # ----------------------------------

        self.mot_options = self.panel(
            page, "#1C2941"
        )

        self.mot_options.pack(
            fill="x",
            pady=(0, 15)
        )

        self.label(
            self.mot_options,
            "OPZIONI MOT17",
            15, WHITE, True
        ).pack(
            anchor="w",
            padx=21,
            pady=(18, 12)
        )

        step_row = ctk.CTkFrame(
            self.mot_options,
            fg_color="transparent"
        )

        step_row.pack(
            fill="x",
            padx=21,
            pady=(0, 15)
        )

        self.label(
            step_row,
            "Frame step (scegli uno o più valori)",
            12, WHITE
        ).pack(side="left")

        self.frame_step_controls = {}

        for step in (1, 2, 4, 8):

            control = ctk.CTkCheckBox(
                step_row,
                text=str(step),
                variable=self.frame_steps[step],
                command=self._frame_step_changed,
                width=58,
                fg_color=PURPLE,
                hover_color="#6C54EA",
                text_color=WHITE,
                font=("Segoe UI", 12, "bold")
            )

            control.pack(
                side="left",
                padx=(12, 0)
            )

            self.frame_step_controls[step] = control

        # TrackEval rimane indipendente
        # dalle metriche di stabilità e grafici.
        self.trackeval_switch = ctk.CTkSwitch(
            self.mot_options,
            text="TrackEval: HOTA, MOTA e IDF1 (opzionale)",
            variable=self.evaluate,
            command=self._trackeval_changed,
            fg_color=BORDER,
            progress_color=PURPLE,
            button_color=WHITE,
            text_color=WHITE,
            font=("Segoe UI", 12, "bold")
        )

        self.trackeval_switch.pack(
            anchor="w",
            padx=22,
            pady=(0, 13)
        )

        # ----------------------------------
        # NOTA VIDEO E WEBCAM
        # ----------------------------------

        self.video_metrics_note = self.panel(
            page, "#1C2941"
        )

        self.label(
            self.video_metrics_note,
            "Per video e webcam, HOTA/MOTA/IDF1 "
            "richiedono ground truth.",
            12, MUTED,
            wraplength=690,
            justify="left"
        ).pack(
            anchor="w",
            padx=20,
            pady=19
        )

        # ----------------------------------
        # PULSANTE AVVIO
        # ----------------------------------

        self.metrics_start_button = ctk.CTkButton(
            page,
            text="AVVIA TRACKING  ▶",
            command=self._start,
            height=47,
            corner_radius=12,
            fg_color=CYAN,
            hover_color="#20B7A7",
            text_color=BG,
            font=("Segoe UI", 13, "bold")
        )

        self.metrics_start_button.pack(
            fill="x",
            pady=(0, 12)
        )

        # ----------------------------------
        # RISULTATI
        # ----------------------------------

        self.reports_heading = self.label(
            page,
            "SALVATAGGIO RISULTATI",
            15, WHITE, True
        )

        self.reports_heading.pack(
            anchor="w",
            pady=(22, 8)
        )

        reports = self.panel(page)
        reports.pack(fill="x")

        reports_info = (
            (
                "01   TRACCE BOSS",
                "boss_results/ - Bounding box e ID",
                CYAN
            ),
            (
                "02   METRICHE DI STABILITÀ E TEMPI",
                "metrics/stability/ - Tempi, FPS, IoU, jitter",
                YELLOW
            ),
            (
                "03   TRACKEVAL",
                "metrics/ - HOTA, MOTA e IDF1 (solo MOT17)",
                PINK
            ),
            (
                "04   CURVE",
                "plots/ - Grafici e tabella CSV",
                PURPLE
            )
        )

        for title, description, color in reports_info:

            self.label(
                reports,
                title,
                13, color, True
            ).pack(
                anchor="w",
                padx=22,
                pady=(12, 3)
            )

            self.label(
                reports,
                description,
                12, MUTED
            ).pack(
                anchor="w",
                padx=22,
                pady=(0, 8)
            )

    # ======================================
    # CAMBIO PAGINA
    # ======================================

    def _show_page(self, page):
        self.pages[page].tkraise()

        captions = {
            "source": (
                "Scegli la sorgente",
                "Carica un video, usa la webcam o seleziona MOT17."
            ),
            "tracking": (
                "Configura il tracking",
                "Algoritmi e funzionalità del progetto BOSS 24."
            ),
            "metrics": (
                "Metriche opzionali",
                "Seleziona i frame step e avvia il benchmark."
            )
        }

        title, subtitle = captions[page]

        self.heading.configure(text=title)
        self.subtitle.configure(text=subtitle)

        for key, button in self.nav_buttons.items():

            button.configure(
                fg_color=(
                    CARD_2
                    if key == page
                    else "transparent"
                ),
                text_color=(
                    CYAN if key == page else WHITE
                )
            )

    # ======================================
    # CAMBIO SORGENTE
    # ======================================

    def _select_mode(self, mode):
        self.mode = mode

        if mode != "mot17":
            self.evaluate.set(False)

        for key, (card, icon) in self.mode_cards.items():

            active = (key == mode)
            color = CARD_2 if active else CARD

            card.configure(
                fg_color=color,
                border_color=(
                    PURPLE if active else BORDER
                ),
                border_width=2 if active else 1
            )

            icon.configure(bg=color)

        self._source_detail()
        self._tracker_detail()
        self._metric_detail()
        self._refresh_status()

    # ======================================
    # SORGENTE DINAMICA
    # ======================================

    def _source_detail(self):
        parent = self.source_details

        for child in parent.winfo_children():
            child.destroy()

        title = {
            "video": "Carica un video dal computer",
            "webcam": "Tracking in tempo reale",
            "mot17": "Seleziona una sequenza MOT17"
        }[self.mode]

        self.label(
            parent, title, 17, WHITE, True
        ).pack(
            anchor="w",
            pady=(0, 10)
        )

        row = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )
        row.pack(fill="x")

        if self.mode == "webcam":

            self.label(
                row, "Fotocamera:", 12, MUTED
            ).pack(
                side="left",
                padx=(0, 14)
            )

            ctk.CTkOptionMenu(
                row,
                values=["0", "1", "2", "3"],
                variable=self.camera_id,
                command=lambda _: self._refresh_status(),
                width=120,
                fg_color=CARD_2,
                button_color=PURPLE
            ).pack(side="left")

            return

        is_video = (self.mode == "video")

        ctk.CTkButton(
            row,
            text=(
                "SFOGLIA VIDEO  ＋"
                if is_video
                else "SFOGLIA CARTELLA  ＋"
            ),
            width=190,
            height=41,
            fg_color=PURPLE,
            hover_color="#6C54EA",
            command=(
                self._choose_video
                if is_video
                else self._choose_sequence
            )
        ).pack(
            side="left",
            padx=(0, 13)
        )

        path = (
            self.video_path
            if is_video
            else self.sequence_dir
        )

        shown = (
            str(path)
            if path
            else "Nessun elemento selezionato"
        )

        if len(shown) > 85:
            shown = "..." + shown[-82:]

        self.label(
            row,
            shown,
            11,
            CYAN if path else MUTED,
            wraplength=410,
            justify="left"
        ).pack(
            side="left",
            fill="x",
            expand=True
        )

    # ======================================
    # TRACKER DINAMICI
    # ======================================

    def _tracker_detail(self):

        for child in self.tracker_controls.winfo_children():
            child.destroy()

        if self.mode == "mot17":

            self.label(
                self.tracker_controls,
                "Seleziona uno o più tracker:",
                12, MUTED
            ).pack(
                anchor="w",
                pady=(0, 10)
            )

            row = ctk.CTkFrame(
                self.tracker_controls,
                fg_color="transparent"
            )

            row.pack(fill="x")

            for key, title in (
                ("iou", "IoU"),
                ("deepsort", "DeepSORT"),
                ("bytetrack", "ByteTrack")
            ):

                ctk.CTkCheckBox(
                    row,
                    text=title,
                    variable=self.mot_trackers[key],
                    command=self._refresh_status,
                    text_color=WHITE,
                    fg_color=PURPLE,
                    hover_color="#6C54EA"
                ).pack(
                    side="left",
                    padx=(0, 35)
                )

        else:

            self.label(
                self.tracker_controls,
                "Algoritmo attivo:",
                12, MUTED
            ).pack(
                anchor="w",
                pady=(0, 10)
            )

            ctk.CTkSegmentedButton(
                self.tracker_controls,
                values=[
                    "IoU", "DeepSORT", "ByteTrack"
                ],
                variable=self.video_tracker,
                command=lambda _: self._refresh_status(),
                fg_color=CARD_2,
                selected_color=PURPLE,
                selected_hover_color="#6C54EA",
                unselected_color=CARD,
                unselected_hover_color=BORDER,
                height=43
            ).pack(fill="x")

    # ======================================
    # CONTROLLI METRICHE
    # ======================================

    def _metric_detail(self):

        for control in self.frame_step_controls.values():
            control.configure(state="normal")

        self.trackeval_switch.configure(
            state=(
                "normal" if self.mode == "mot17"
                else "disabled"
            )
        )

        self._update_plots_switch()

        self.video_metrics_note.pack_forget()

        if self.mode != "mot17":
            self.video_metrics_note.pack(
                fill="x",
                pady=(0, 15),
                before=self.reports_heading
            )

    def _frame_step_changed(self):

        if self.mode != "mot17":
            self._select_mode("mot17")

    def _trackeval_changed(self):

        if self.evaluate.get() and self.mode != "mot17":
            self._select_mode("mot17")

        # TrackEval non abilita i grafici.
        self._update_plots_switch()

    # ======================================
    # DISPONIBILITÀ GRAFICI
    # ======================================

    def _update_plots_switch(self):

        # I grafici sono abilitati SOLO se:
        # 1. La sorgente è MOT17.
        # 2. Le metriche di stabilità sono attive.
        #
        # TrackEval NON interviene.

        available = (
            self.mode == "mot17"
            and self.collect_metrics.get()
        )

        self.plots_switch.configure(
            state=(
                "normal" if available
                else "disabled"
            )
        )

        # Se disattivo le metriche, si disattiva
        # automaticamente anche la scelta dei grafici.
        if not available:
            self.generate_plots.set(False)

    # ======================================
    # SELEZIONE VIDEO
    # ======================================

    def _choose_video(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Seleziona un file video",
            filetypes=[
                (
                    "Video",
                    "*.mp4 *.avi *.mkv *.mov *.webm *.wmv"
                ),
                ("Tutti i file", "*.*")
            ]
        )

        if path:
            self.video_path = Path(path).resolve()
            self._source_detail()
            self._refresh_status()

    # ======================================
    # SELEZIONE SEQUENZA MOT17
    # ======================================

    def _choose_sequence(self):
        path = filedialog.askdirectory(
            parent=self,
            title="Seleziona la sequenza MOT17",
            initialdir=str(Path.home())
        )

        if not path:
            return

        chosen = Path(path).resolve()

        missing = [
            part
            for part in ("seqinfo.ini", "det/det.txt")
            if not (chosen / part).is_file()
        ]

        if missing:
            messagebox.showwarning(
                "Sequenza non valida",
                "La cartella scelta non è una "
                "sequenza MOT17 completa. Mancano: "
                + ", ".join(missing),
                parent=self
            )
            return

        self.sequence_dir = chosen
        self._source_detail()
        self._refresh_status()

    # ======================================
    # STATO DELL'INTERFACCIA
    # ======================================

    def _selected_mot_trackers(self):
        return [
            name
            for name, enabled in self.mot_trackers.items()
            if enabled.get()
        ]

    def _refresh_status(self):

        if self.mode == "video":

            ready = bool(
                self.video_path
                and self.video_path.is_file()
            )

            message = (
                f"Video: {self.video_path.name}"
                if ready
                else "Seleziona un video"
            )

        elif self.mode == "webcam":

            ready = True
            message = (
                f"Webcam {self.camera_id.get()} "
                f"• {self.video_tracker.get()}"
            )

        else:

            ready = bool(
                self.sequence_dir
                and self._selected_mot_trackers()
            )

            message = (
                f"MOT17: {self.sequence_dir.name}"
                if ready
                else "Seleziona una sequenza e almeno un tracker"
            )

        self.status.configure(
            text=("●  " if ready else "○  ") + message,
            text_color=CYAN if ready else MUTED
        )

        self.ready_pill.configure(
            text=(
                "●  PRONTO"
                if ready
                else "○  IN ATTESA"
            ),
            text_color=CYAN if ready else MUTED
        )

        self.metrics_start_button.configure(
            state="normal" if ready else "disabled",
            text=(
                "AVVIA BENCHMARK  ▶"
                if self.mode == "mot17"
                else "AVVIA TRACKING  ▶"
            )
        )

    # ======================================
    # AVVIO TRACKING / BENCHMARK
    # ======================================

    def _start(self):

        decorators = [
            name
            for name, enabled in self.decorators.items()
            if enabled.get()
        ]

        metrics = self.collect_metrics.get()

        if self.mode == "mot17":

            trackers = self._selected_mot_trackers()

            if not self.sequence_dir or not trackers:
                messagebox.showwarning(
                    "Configurazione incompleta",
                    "Scegli una sequenza e almeno un tracker.",
                    parent=self
                )
                return

            if (
                "deepsort" in trackers
                and not (self.sequence_dir / "img1").is_dir()
            ):
                messagebox.showerror(
                    "Immagini mancanti",
                    "DeepSORT richiede la cartella img1.",
                    parent=self
                )
                return

            evaluate = bool(self.evaluate.get())

            if (
                evaluate
                and not (
                    self.sequence_dir / "gt" / "gt.txt"
                ).is_file()
            ):
                messagebox.showerror(
                    "Ground truth mancante",
                    "Per TrackEval serve gt/gt.txt.",
                    parent=self
                )
                return

            selected_steps = [
                step
                for step in (1, 2, 4, 8)
                if self.frame_steps[step].get()
            ]

            if not selected_steps:
                messagebox.showwarning(
                    "Frame step mancante",
                    "Seleziona almeno un frame step.",
                    parent=self
                )
                return

            # Configurazione per main.py
            self.result = {
                "mode": "mot17",
                "sequence_dir": str(self.sequence_dir),
                "trackers": trackers,
                "decorators": decorators,
                "frame_steps": selected_steps,
                "collect_metrics": metrics,
                "evaluate": evaluate,
                "generate_plots": bool(
                    self.generate_plots.get()
                ),
            }

        else:

            if self.mode == "video":

                if (
                    not self.video_path
                    or not self.video_path.is_file()
                ):
                    messagebox.showwarning(
                        "Video mancante",
                        "Scegli un video.",
                        parent=self
                    )
                    return

                source = str(self.video_path)

            else:
                source = int(self.camera_id.get())

            self.result = {
                "mode": self.mode,
                "source": source,
                "tracker": self.video_tracker.get().lower(),
                "decorators": decorators,
                "collect_metrics": metrics,
            }

        # Nasconde la GUI e restituisce
        # la configurazione a main.py.
        self.withdraw()
        self.quit()


def show_error(message):
    root = ctk.CTk()
    root.withdraw()

    try:
        messagebox.showerror(
            "Errore BOSS",
            str(message),
            parent=root
        )
    finally:
        root.destroy()
