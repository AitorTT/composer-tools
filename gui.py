import random
import subprocess
import sys
import threading
import queue
import tkinter as tk

import ttkbootstrap as ttk

import compose

TONICS = ("C", "C#", "Db", "D", "Eb", "E", "F", "F#", "Gb", "G", "Ab", "A", "Bb", "B")
SHAPES = ("arch", "up", "down", "valley", "walk")
ACCOMP_STYLES = ("block", "half", "pulse", "quarters", "oompah",
                 "arp_up", "arp_down", "arp_updown", "alberti", "none")
INSTRUMENTS = ("Piano", "Flute", "Violin", "Cello", "Guitar", "Bass",
               "Trumpet", "Oboe", "Clarinet", "Music Box")

PROGRESSIONS = {
    "major": (
        "I V vi IV", "I vi IV V", "ii V I vi", "I IV V IV",
        "vi IV I V", "I vi ii V", "ii7 V7 I", "I IV vi V",
        "IV V I vi", "I V7 ii65", "ii65 V7 I", "I7 IV iv I",
        "vi7 ii7 V7 I", "I bVII IV I", "IVmaj7 V7 I6",
    ),
    "minor": (
        "i VI III VII", "i iv VII III", "i VII VI V7", "iv i VII III",
        "i iv V7 i", "i V7 VI iv", "ii7 V7 i", "i VI iv V7",
        "VI V7 i", "i III VII iv", "i Ger65 V7 i", "iv i V7 VI",
        "i VII III V7",
    ),
}

BG = "#222222"
BORDER = "#555555"
ACCENT = "#3f9eff"
FG = "#cccccc"
MUTED = "#777777"

SHAPE_LABELS = {"arch": "Arch", "up": "Up", "down": "Down",
                "valley": "Valley", "walk": "Walk", "wave": "Wave",
                "step_up": "Steps Up", "step_down": "Steps Down"}
ACCOMP_LABELS = {"block": "Block", "half": "Half", "arp_up": "Arp Up",
                 "arp_down": "Arp Down", "arp_updown": "Arp Up-Down",
                 "alberti": "Alberti", "pulse": "Pulse", "quarters": "Quarters",
                 "oompah": "Oom-pah", "none": "None"}

ARP_PATTERNS = {
    "arp_up": (0, 1, 2, 0, 1, 2, 0, 1),
    "arp_down": (2, 1, 0, 2, 1, 0, 2, 1),
    "arp_updown": (0, 1, 2, 2, 1, 0, 0, 1),
    "alberti": (0, 2, 1, 2, 0, 2, 1, 2),
}

SHAPE_LINES = {
    "up": (6, 34, 64, 8),
    "down": (6, 8, 64, 34),
    "arch": (6, 32, 21, 12, 35, 10, 49, 12, 64, 32),
    "valley": (6, 10, 21, 30, 35, 32, 49, 30, 64, 10),
    "walk": (6, 26, 19, 12, 32, 28, 45, 12, 58, 28),
    "wave": (6, 28, 15, 12, 24, 26, 33, 12, 42, 26, 51, 12, 64, 28),
    "step_up": (6, 30, 18, 30, 18, 24, 32, 24, 32, 16, 46, 16, 46, 8, 64, 8),
    "step_down": (6, 10, 18, 10, 18, 16, 32, 16, 32, 24, 46, 24, 46, 30, 64, 30),
}


def _draw_shape(canvas, value):
    pts = SHAPE_LINES[value]
    if value in ("arch", "valley", "wave"):
        canvas.create_line(*pts, width=3, fill=ACCENT, smooth=True,
                           joinstyle=tk.ROUND)
    else:
        canvas.create_line(*pts, width=3, fill=ACCENT, capstyle=tk.ROUND,
                           joinstyle=tk.ROUND)


def _draw_accomp(canvas, value):
    for i in range(1, 4):
        canvas.create_line(6 + i * 14, 12, 6 + i * 14, 32, fill=BORDER)
    if value == "block":
        canvas.create_rectangle(6, 12, 62, 32, fill=ACCENT, outline="")
    elif value == "half":
        canvas.create_rectangle(6, 12, 32, 32, fill=ACCENT, outline="")
        canvas.create_rectangle(36, 12, 62, 32, fill=ACCENT, outline="")
    elif value in ARP_PATTERNS:
        for i, tone in enumerate(ARP_PATTERNS[value]):
            x = 8 + i * 7
            y = 28 - tone * 8
            canvas.create_rectangle(x, y, x + 3, y + 6, fill=ACCENT, outline="")
    elif value == "pulse":
        for i in range(8):
            x = 8 + i * 7
            canvas.create_rectangle(x, 14, x + 5, 30, fill=ACCENT, outline="")
    elif value == "quarters":
        for i in range(4):
            x = 8 + i * 14
            canvas.create_rectangle(x, 14, x + 10, 30, fill=ACCENT, outline="")
    elif value == "oompah":
        canvas.create_rectangle(8, 20, 18, 32, fill=ACCENT, outline="")
        canvas.create_rectangle(22, 12, 32, 28, fill=ACCENT, outline="")
        canvas.create_rectangle(36, 20, 46, 32, fill=ACCENT, outline="")
        canvas.create_rectangle(50, 12, 60, 28, fill=ACCENT, outline="")
    else:
        canvas.create_line(22, 30, 50, 10, fill=MUTED, width=3)


class ComposerApp(ttk.Window):
    def __init__(self):
        super().__init__(
            title="Composer",
            themename="darkly",
            size=(900, 780),
            minsize=(780, 660),
        )
        self.q = queue.SimpleQueue()
        self.last_xml = None
        self._tiles = {}
        self.shape_var = tk.StringVar(value="arch")
        self.accomp_var = tk.StringVar(value="block")
        self.after(100, self._poll_queue)
        self._build()

    def _build(self):
        self.place_window_center()
        header = ttk.Frame(padding=(28, 20, 28, 8))
        header.pack(fill="x")
        ttk.Label(header, text="Composer", font=("Segoe UI", 20, "bold")).pack(side="left")
        ttk.Label(
            header,
            text="scale shapes + harmonic base",
            font=("Segoe UI", 10),
            bootstyle="secondary",
        ).pack(side="left", padx=(12, 0), pady=(10, 0))

        form = ttk.Frame(padding=(28, 8, 28, 8))
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        def row(r, label, col=0):
            ttk.Label(form, text=label, font=("Segoe UI", 10)).grid(
                row=r, column=col, sticky="w", pady=6, padx=(0, 10))

        row(0, "Key")
        self.tonic = ttk.Combobox(form, values=TONICS, state="readonly")
        self.tonic.set("C")
        self.tonic.grid(row=0, column=1, sticky="ew")
        self.mode = ttk.Combobox(form, values=("major", "minor"), state="readonly")
        self.mode.set("major")
        self.mode.grid(row=0, column=3, sticky="ew")

        row(1, "Bars")
        row(1, "Tempo (BPM)", col=2)
        self.bars = ttk.Spinbox(form, from_=1, to=64, width=8)
        self.bars.set(8)
        self.bars.grid(row=1, column=1, sticky="w")
        self.tempo = ttk.Spinbox(form, from_=40, to=240, width=8)
        self.tempo.set(120)
        self.tempo.grid(row=1, column=3, sticky="w")

        row(2, "Melody shape")
        tiles = tk.Frame(form, bg=BG)
        tiles.grid(row=2, column=1, columnspan=3, sticky="w")
        self._make_tiles(tiles, SHAPES, "shape", self.shape_var, SHAPE_LABELS, _draw_shape)

        row(3, "Accompaniment")
        tiles2 = tk.Frame(form, bg=BG)
        tiles2.grid(row=3, column=1, columnspan=3, sticky="w")
        self._make_tiles(tiles2, ACCOMP_STYLES, "accomp", self.accomp_var, ACCOMP_LABELS, _draw_accomp)

        row(4, "Melody octave")
        self.octave = ttk.Spinbox(form, from_=2, to=7, width=8)
        self.octave.set(4)
        self.octave.grid(row=4, column=1, sticky="w")

        row(5, "Chords (roman numerals)")
        chords_frame = ttk.Frame(form)
        chords_frame.grid(row=5, column=1, columnspan=3, sticky="ew")
        chords_frame.columnconfigure(0, weight=1)
        self.chords = ttk.Entry(chords_frame)
        self.chords.insert(0, "I V vi IV")
        self.chords.grid(row=0, column=0, sticky="ew")
        ttk.Button(
            chords_frame,
            text="\N{GAME DIE}",
            bootstyle="secondary-outline",
            width=3,
            command=self._roll_chords,
        ).grid(row=0, column=1, padx=(8, 0))
        ttk.Label(
            form,
            text="leave blank to auto-select per mode",
            bootstyle="secondary",
            font=("Segoe UI", 8),
        ).grid(row=6, column=1, columnspan=3, sticky="w")

        row(7, "Melody instrument")
        row(7, "Accomp instrument", col=2)
        self.mel_inst = ttk.Combobox(form, values=INSTRUMENTS)
        self.mel_inst.set("Piano")
        self.mel_inst.grid(row=7, column=1, sticky="ew")
        self.acc_inst = ttk.Combobox(form, values=INSTRUMENTS)
        self.acc_inst.set("Piano")
        self.acc_inst.grid(row=7, column=3, sticky="ew")

        row(8, "Seed (empty = random)")
        seed_frame = ttk.Frame(form)
        seed_frame.grid(row=8, column=1, columnspan=3, sticky="ew")
        seed_frame.columnconfigure(0, weight=1)
        self.seed = ttk.Entry(seed_frame)
        self.seed.grid(row=0, column=0, sticky="ew")
        ttk.Button(
            seed_frame,
            text="\N{GAME DIE}",
            bootstyle="secondary-outline",
            width=3,
            command=self._roll_seed,
        ).grid(row=0, column=1, padx=(8, 0))

        row(9, "Output name")
        self.out_name = ttk.Entry(form)
        self.out_name.grid(row=9, column=1, columnspan=3, sticky="ew")
        self._random_name()

        actions = ttk.Frame(padding=(28, 16, 28, 8))
        actions.pack(fill="x")
        self.gen_btn = ttk.Button(
            actions,
            text="Generate",
            bootstyle="success",
            command=self.generate,
        )
        self.gen_btn.pack(side="left", ipadx=14)
        ttk.Button(
            actions,
            text="Open in MuseScore",
            bootstyle="primary-outline",
            command=self.open_musescore,
        ).pack(side="left", padx=(12, 0))
        ttk.Button(
            actions,
            text="Export MP3",
            bootstyle="info-outline",
            command=self.export_mp3,
        ).pack(side="left", padx=(12, 0))
        ttk.Button(
            actions,
            text="Open Folder",
            bootstyle="secondary-outline",
            command=self.open_folder,
        ).pack(side="left", padx=(12, 0))
        self.auto_mp3 = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            actions,
            text="Auto MP3 on generate",
            variable=self.auto_mp3,
            bootstyle="round-toggle",
        ).pack(side="left", padx=(16, 0))

        status = ttk.Frame(padding=(28, 8, 28, 16))
        status.pack(fill="both", expand=True)
        self.status = ttk.Label(
            status,
            text="Ready.",
            anchor="w",
            justify="left",
            wraplength=760,
            font=("Segoe UI", 10),
        )
        self.status.pack(fill="both", expand=True)

    def _make_tiles(self, parent, options, key, var, labels, draw_fn):
        self._tiles[key] = {}
        for idx, value in enumerate(options):
            tile = tk.Frame(
                parent,
                bg=BG,
                highlightthickness=2,
                highlightbackground=BORDER,
                cursor="hand2",
            )
            tile.grid(row=idx // 5, column=idx % 5, padx=(0, 6), pady=(0, 6),
                      sticky="n")
            canvas = tk.Canvas(tile, width=70, height=40, bg=BG, highlightthickness=0)
            canvas.pack(padx=6, pady=(8, 2))
            draw_fn(canvas, value)
            lbl = tk.Label(tile, text=labels[value], bg=BG, fg=FG,
                           font=("Segoe UI", 9))
            lbl.pack(pady=(0, 8))
            for widget in (tile, canvas, lbl):
                widget.bind(
                    "<Button-1>",
                    lambda e, v=value, g=key: self._pick(g, v))
            self._tiles[key][value] = (tile, lbl)
        self._refresh_tiles(key)

    def _pick(self, key, value):
        self._group_vars()[key].set(value)
        self._refresh_tiles(key)

    def _group_vars(self):
        return {"shape": self.shape_var, "accomp": self.accomp_var}

    def _refresh_tiles(self, key):
        var = self._group_vars()[key]
        for value, (tile, lbl) in self._tiles[key].items():
            selected = var.get() == value
            tile.config(
                highlightbackground=ACCENT if selected else BORDER,
                highlightthickness=2 if selected else 1,
            )
            lbl.config(fg=ACCENT if selected else FG)

    def _roll_seed(self):
        self.seed.delete(0, "end")
        self.seed.insert(0, str(random.randint(0, 999999)))

    def _roll_chords(self):
        self.chords.delete(0, "end")
        self.chords.insert(0, random.choice(PROGRESSIONS[self.mode.get()]))

    def _random_name(self):
        tonic = self.tonic.get().replace('#', 's')
        self.out_name.delete(0, "end")
        self.out_name.insert(
            0,
            f"{tonic}_{self.mode.get()}_{self.shape_var.get()}_"
            f"{random.randint(1000, 9999)}")

    def _form_values(self):
        seed_text = self.seed.get().strip()
        seed = int(seed_text) if seed_text.isdigit() else None
        chords = self.chords.get().strip()
        if chords == "I V vi IV" and self.mode.get() == "minor":
            chords = ""
        return dict(
            tonic=self.tonic.get(),
            mode=self.mode.get(),
            bars=int(self.bars.get() or 8),
            tempo_bpm=int(self.tempo.get() or 120),
            shape=self.shape_var.get(),
            octave=int(self.octave.get() or 4) if hasattr(self, "octave") else 4,
            accomp=self.accomp_var.get(),
            chords=chords or None,
            melody_inst=self.mel_inst.get() or "Piano",
            accomp_inst=self.acc_inst.get() or "Piano",
            seed=seed,
            out=(self.out_name.get().strip() or "score"),
        )

    def generate(self):
        self.gen_btn.config(state="disabled")
        self.status.config(text="Generating...", bootstyle="info")
        values = self._form_values()
        auto_mp3 = self.auto_mp3.get()
        threading.Thread(target=self._work, args=(values, auto_mp3), daemon=True).start()

    def _work(self, values, auto_mp3):
        try:
            _, xml_path, mid_path = compose.generate(**values)
            mp3_path = None
            mp3_err = None
            if auto_mp3:
                try:
                    mp3_path = compose.export_mp3(xml_path)
                except Exception as exc:
                    mp3_err = exc
            self.q.put(("ok", xml_path, mid_path, mp3_path, mp3_err))
        except Exception as exc:
            self.q.put(("err", exc))

    def _poll_queue(self):
        try:
            while True:
                item = self.q.get_nowait()
                if item[0] == "ok":
                    _, xml_path, mid_path, mp3_path, mp3_err = item
                    self.last_xml = xml_path
                    lines = [f"Done.\n{xml_path}\n{mid_path}"]
                    if mp3_path:
                        lines.append(mp3_path)
                    elif mp3_err:
                        lines.append(f"MP3 export failed: {mp3_err}")
                    self.status.config(text="\n".join(lines), bootstyle="success")
                    self._random_name()
                elif item[0] == "mp3":
                    if isinstance(item[1], Exception):
                        self.status.config(
                            text=f"MP3 export failed: {item[1]}", bootstyle="danger")
                    else:
                        self.status.config(
                            text=f"MP3 exported: {item[1]}", bootstyle="success")
                else:
                    self.status.config(
                        text=f"Error: {item[1]}", bootstyle="danger")
                self.gen_btn.config(state="normal")
        except queue.Empty:
            self.after(120, self._poll_queue)

    def export_mp3(self):
        if not self.last_xml:
            self.status.config(text="Generate a score first.", bootstyle="warning")
            return
        self.gen_btn.config(state="disabled")
        self.status.config(text="Exporting MP3...", bootstyle="info")
        xml = self.last_xml

        def run():
            try:
                self.q.put(("mp3", compose.export_mp3(xml)))
            except Exception as exc:
                self.q.put(("mp3", exc))

        threading.Thread(target=run, daemon=True).start()

    def open_musescore(self):
        if self.last_xml:
            subprocess.Popen([compose.MUSESCORE_EXE, self.last_xml])
        else:
            self.status.config(text="Generate a score first.", bootstyle="warning")

    def open_folder(self):
        subprocess.Popen(["explorer", str(compose.OUTPUT_DIR)])


if __name__ == "__main__":
    app = ComposerApp()
    if "--smoke" in sys.argv:
        app.after(1500, app.destroy)
    app.mainloop()
