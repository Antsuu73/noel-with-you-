from __future__ import annotations

import argparse
from dataclasses import dataclass
import random
import sys
import tkinter as tk
from typing import List, Optional, Tuple


DONG_HIEN_THI: List[str] = [
    "I miss you",
    "i luv you forever",
    "You are my everything",
]

SO_LAN_CHAY = 30
CHE_DO = "xep_chong"
DELAY_XEP_CHONG_MS = 260
DELAY_LAN_LUOT_MS = 1600


@dataclass(frozen=True)
class Theme:
    name: str
    top_hex: str
    bottom_hex: str
    text_hex: str
    subtext_hex: str
    border_hex: str
    accent_hex: str
    pattern: str


THEMES_30: Tuple[Theme, ...] = (
    Theme("Midnight Indigo", "#0f172a", "#1e293b", "#f8fafc", "#cbd5e1", "#64748b", "#93c5fd", "stars"),
    Theme("Noel Crimson", "#7f1d1d", "#b91c1c", "#fff7ed", "#fed7aa", "#fca5a5", "#fde68a", "snow"),
    Theme("Pine Forest", "#052e16", "#166534", "#f0fdf4", "#bbf7d0", "#4ade80", "#fde047", "sparkles"),
    Theme("Rose Velvet", "#831843", "#be185d", "#fff1f2", "#fbcfe8", "#f472b6", "#ffe4e6", "hearts"),
    Theme("Champagne Gold", "#fef3c7", "#fde68a", "#451a03", "#78350f", "#d97706", "#b45309", "sparkles"),
    Theme("Aurora Teal", "#042f2e", "#0f766e", "#f0fdfa", "#99f6e4", "#2dd4bf", "#a7f3d0", "stars"),
    Theme("Royal Plum", "#3b0764", "#6b21a8", "#faf5ff", "#e9d5ff", "#c084fc", "#f9a8d4", "bokeh"),
    Theme("Winter Sky", "#e0f2fe", "#bae6fd", "#0c4a6e", "#0369a1", "#38bdf8", "#0284c7", "snow"),
    Theme("Sakura Blush", "#fce7f3", "#fbcfe8", "#701a75", "#9d174d", "#f472b6", "#db2777", "hearts"),
    Theme("Warm Cocoa", "#451a03", "#78350f", "#fffbeb", "#fde68a", "#d97706", "#fbbf24", "bokeh"),
    Theme("Twilight Violet", "#1e1b4b", "#3730a3", "#eef2ff", "#c7d2fe", "#818cf8", "#fde047", "stars"),
    Theme("Frost Mint", "#d1fae5", "#a7f3d0", "#064e3b", "#047857", "#10b981", "#059669", "snow"),
    Theme("Burgundy Wine", "#4c0519", "#881337", "#fff1f2", "#fecdd3", "#fb7185", "#fde68a", "hearts"),
    Theme("Sunset Coral", "#7c2d12", "#c2410c", "#fff7ed", "#fed7aa", "#fb923c", "#fef08a", "sparkles"),
    Theme("Lavender Mist", "#ede9fe", "#ddd6fe", "#3b0764", "#5b21b6", "#8b5cf6", "#7c3aed", "bokeh"),
    Theme("Deep Ocean", "#082f49", "#0369a1", "#f0f9ff", "#bae6fd", "#38bdf8", "#7dd3fc", "snow"),
    Theme("Peach Cream", "#ffedd5", "#fed7aa", "#7c2d12", "#9a3412", "#f97316", "#ea580c", "hearts"),
    Theme("Emerald Dusk", "#022c22", "#14532d", "#ecfdf5", "#a7f3d0", "#34d399", "#fcd34d", "stars"),
    Theme("Berry Sorbet", "#701a75", "#a21caf", "#fdf4ff", "#f5d0fe", "#e879f9", "#fbcfe8", "sparkles"),
    Theme("Silver Snow", "#f8fafc", "#cbd5e1", "#0f172a", "#334155", "#94a3b8", "#64748b", "snow"),
    Theme("Amber Hearth", "#78350f", "#b45309", "#fffbeb", "#fef3c7", "#f59e0b", "#fde047", "bokeh"),
    Theme("Glacier Blue", "#172554", "#1d4ed8", "#eff6ff", "#bfdbfe", "#60a5fa", "#e0f2fe", "stars"),
    Theme("Matcha Latte", "#ecfccb", "#d9f99d", "#1a2e05", "#365314", "#65a30d", "#4d7c0f", "sparkles"),
    Theme("Velvet Ruby", "#450a0a", "#991b1b", "#fef2f2", "#fecaca", "#f87171", "#fde047", "hearts"),
    Theme("Dusk Mauve", "#3b2849", "#6b4984", "#fdf4ff", "#e9d5ff", "#c084fc", "#f9a8d4", "bokeh"),
    Theme("Honey Butter", "#fef9c3", "#fef08a", "#422006", "#713f12", "#eab308", "#ca8a04", "sparkles"),
    Theme("Arctic Cyan", "#164e63", "#0891b2", "#ecfeff", "#a5f3fc", "#22d3ee", "#e0f2fe", "snow"),
    Theme("Rose Gold", "#ffe4e6", "#fecdd3", "#881337", "#9f1239", "#fb7185", "#e11d48", "hearts"),
    Theme("Starry Charcoal", "#18181b", "#27272a", "#fafafa", "#d4d4d8", "#71717a", "#fbbf24", "stars"),
    Theme("Festive Noel", "#14532d", "#7f1d1d", "#fffbeb", "#fde68a", "#fbbf24", "#fef08a", "sparkles"),
)


def hex_to_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def lerp_hex(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def draw_themed_background(
    canvas: tk.Canvas,
    width: int,
    height: int,
    theme: Theme,
    seed: int,
) -> None:
    steps = max(24, height // 3)
    band_h = height / steps
    for i in range(steps):
        t = i / max(1, steps - 1)
        col = lerp_hex(theme.top_hex, theme.bottom_hex, t)
        y0 = int(i * band_h)
        y1 = int((i + 1) * band_h) + 1
        canvas.create_rectangle(0, y0, width, y1, fill=col, outline="")

    canvas.create_rectangle(
        2, 2, width - 3, height - 3, outline=theme.border_hex, width=2
    )

    rng = random.Random(seed)
    soft_accent = lerp_hex(theme.top_hex, theme.accent_hex, 0.35)
    bright_accent = lerp_hex(theme.bottom_hex, theme.accent_hex, 0.55)

    if theme.pattern == "bokeh":
        for _ in range(9):
            cx = rng.randint(18, width - 18)
            cy = rng.randint(18, height - 18)
            r = rng.randint(8, 22)
            canvas.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                outline=soft_accent, width=1,
            )
    elif theme.pattern == "snow":
        for _ in range(18):
            x = rng.randint(10, width - 10)
            y = rng.randint(10, height - 10)
            sz = rng.choice((1, 2, 2, 3))
            canvas.create_oval(
                x - sz, y - sz, x + sz, y + sz,
                fill=bright_accent, outline="",
            )
    elif theme.pattern == "stars":
        for _ in range(14):
            x = rng.randint(12, width - 12)
            y = rng.randint(12, height - 12)
            canvas.create_text(
                x, y, text=rng.choice(("✦", "·", "*")),
                fill=bright_accent, font=("Segoe UI", rng.randint(8, 12)),
            )
    elif theme.pattern == "hearts":
        for _ in range(9):
            x = rng.randint(14, width - 14)
            y = rng.randint(14, height - 14)
            canvas.create_text(
                x, y, text="♥", fill=soft_accent,
                font=("Segoe UI", rng.randint(9, 14)),
            )
    else:
        for _ in range(12):
            x = rng.randint(12, width - 12)
            y = rng.randint(12, height - 12)
            canvas.create_text(
                x, y, text=rng.choice(("✧", "❄", "·")),
                fill=bright_accent, font=("Segoe UI", rng.randint(8, 12)),
            )


def get_message_for_index(messages: List[str], index: int) -> str:
    cleaned = [m.strip() for m in messages if m.strip()]
    if not cleaned:
        return f"Thong bao #{index + 1} (Hay them dong hien thi trong DONG_HIEN_THI)"
    return cleaned[index % len(cleaned)]


class NotificationCard(tk.Toplevel):
    def __init__(
        self,
        master: tk.Misc,
        index: int,
        total: int,
        message: str,
        theme: Theme,
        x: int,
        y: int,
        width: int = 340,
        height: int = 152,
        on_close=None,
    ) -> None:
        super().__init__(master)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.geometry(f"{width}x{height}+{x}+{y}")

        self._drag_x = 0
        self._drag_y = 0
        self._on_close = on_close
        self._fade_after_id: Optional[str] = None
        self.bind("<Destroy>", self._on_destroy)

        canvas = tk.Canvas(
            self, width=width, height=height, highlightthickness=0, bd=0
        )
        canvas.pack(fill="both", expand=True)
        draw_themed_background(canvas, width, height, theme, seed=2026 + index * 97)

        badge = f"Thong bao {index + 1}/{total}  ·  {theme.name}"
        canvas.create_text(
            16, 18, anchor="w", text=badge,
            fill=theme.subtext_hex, font=("Segoe UI Semibold", 9),
        )

        canvas.create_line(
            16, 32, width - 16, 32, fill=lerp_hex(theme.top_hex, theme.border_hex, 0.5)
        )

        canvas.create_text(
            width // 2,
            height // 2 + 12,
            anchor="center",
            width=width - 42,
            justify="center",
            text=message,
            fill=theme.text_hex,
            font=("Segoe UI Semibold", 12),
        )

        close_id = canvas.create_text(
            width - 16, 17, anchor="e", text="✕",
            fill=theme.subtext_hex, font=("Segoe UI Bold", 10),
        )
        canvas.tag_bind(close_id, "<Button-1>", lambda _e: self.close_card())
        canvas.tag_bind(
            close_id, "<Enter>",
            lambda _e: canvas.itemconfigure(close_id, fill=theme.accent_hex),
        )
        canvas.tag_bind(
            close_id, "<Leave>",
            lambda _e: canvas.itemconfigure(close_id, fill=theme.subtext_hex),
        )

        canvas.bind("<ButtonPress-1>", self._start_drag)
        canvas.bind("<B1-Motion>", self._on_drag)

        try:
            self.attributes("-alpha", 0.0)
            self._fade_in(0.0)
        except tk.TclError:
            pass

    def _fade_in(self, alpha: float) -> None:
        self._fade_after_id = None
        if not self.winfo_exists():
            return
        alpha = min(0.97, alpha + 0.18)
        try:
            self.attributes("-alpha", alpha)
        except tk.TclError:
            return
        if alpha < 0.97:
            self._fade_after_id = self.after(20, lambda: self._fade_in(alpha))

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self and self._fade_after_id is not None:
            try:
                self.after_cancel(self._fade_after_id)
            except tk.TclError:
                pass
            self._fade_after_id = None

    def _start_drag(self, event: tk.Event) -> None:
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag(self, event: tk.Event) -> None:
        nx = self.winfo_x() + (event.x - self._drag_x)
        ny = self.winfo_y() + (event.y - self._drag_y)
        self.geometry(f"+{nx}+{ny}")

    def close_card(self) -> None:
        if self._on_close is not None:
            self._on_close(self)
        if self.winfo_exists():
            self.destroy()


class NotificationApp:
    def __init__(
        self,
        messages: List[str],
        total_runs: int = SO_LAN_CHAY,
        mode: str = CHE_DO,
        delay_ms: Optional[int] = None,
    ) -> None:
        self.root = tk.Tk()
        self.root.withdraw()

        self.messages = messages
        self.total_runs = max(1, total_runs)
        self.mode = mode
        self.delay_ms = (
            delay_ms
            if delay_ms is not None
            else (DELAY_XEP_CHONG_MS if mode == "xep_chong" else DELAY_LAN_LUOT_MS)
        )

        self.themes: List[Theme] = [
            THEMES_30[i % len(THEMES_30)] for i in range(self.total_runs)
        ]

        self.cards: List[NotificationCard] = []
        self.current_index = 0
        self.paused = False
        self._scheduled_id: Optional[str] = None
        self.control_bar: Optional[tk.Toplevel] = None
        self.seq_window: Optional[tk.Toplevel] = None

        self.screen_w = self.root.winfo_screenwidth()
        self.screen_h = self.root.winfo_screenheight()

    def _build_cascade_positions(self, card_w: int, card_h: int) -> List[Tuple[int, int]]:
        cols = 6
        rows = 5
        margin_x = 24
        margin_top = 24
        margin_bottom = 86

        usable_w = max(card_w + 20, self.screen_w - margin_x * 2 - card_w)
        usable_h = max(card_h + 20, self.screen_h - margin_top - margin_bottom - card_h)

        positions: List[Tuple[int, int]] = []
        rng = random.Random(1225)
        for idx in range(self.total_runs):
            cell_idx = idx % (cols * rows)
            r = cell_idx // cols
            c = cell_idx % cols
            base_x = margin_x + int((c / max(1, cols - 1)) * usable_w)
            base_y = margin_top + int((r / max(1, rows - 1)) * usable_h)
            jx = rng.randint(-18, 18)
            jy = rng.randint(-14, 14)
            px = max(12, min(self.screen_w - card_w - 12, base_x + jx))
            py = max(12, min(self.screen_h - card_h - margin_bottom, base_y + jy))
            positions.append((px, py))

        rng.shuffle(positions)
        return positions

    def _create_control_bar(self) -> None:
        bar = tk.Toplevel(self.root)
        bar.overrideredirect(True)
        bar.attributes("-topmost", True)
        bar.configure(bg="#0f172a")
        bw, bh = 370, 42
        bx = (self.screen_w - bw) // 2
        by = self.screen_h - bh - 24
        bar.geometry(f"{bw}x{bh}+{bx}+{by}")

        frame = tk.Frame(bar, bg="#0f172a", highlightbackground="#475569", highlightthickness=1)
        frame.pack(fill="both", expand=True)

        self.status_label = tk.Label(
            frame,
            text=f"0/{self.total_runs}",
            bg="#0f172a",
            fg="#e2e8f0",
            font=("Segoe UI Semibold", 9),
            padx=10,
        )
        self.status_label.pack(side="left")

        btn_replay = tk.Button(
            frame,
            text="Chay lai",
            command=self.restart,
            bg="#1e293b",
            fg="#f8fafc",
            activebackground="#334155",
            activeforeground="#ffffff",
            relief="flat",
            font=("Segoe UI", 9),
            padx=10,
            cursor="hand2",
        )
        btn_replay.pack(side="right", padx=(4, 8), pady=6)

        btn_close = tk.Button(
            frame,
            text="Dong tat ca (Esc)",
            command=self.quit_all,
            bg="#991b1b",
            fg="#fff7ed",
            activebackground="#b91c1c",
            activeforeground="#ffffff",
            relief="flat",
            font=("Segoe UI Semibold", 9),
            padx=10,
            cursor="hand2",
        )
        btn_close.pack(side="right", padx=4, pady=6)

        bar.bind("<Escape>", lambda _e: self.quit_all())
        self.control_bar = bar

    def _start_cascade(self) -> None:
        card_w, card_h = 336, 148
        self._positions = self._build_cascade_positions(card_w, card_h)
        self._create_control_bar()
        self.current_index = 0
        self._spawn_next_cascade(card_w, card_h)

    def _spawn_next_cascade(self, card_w: int, card_h: int) -> None:
        if self.current_index >= self.total_runs:
            self.status_label.configure(text=f"Da hien {self.total_runs}/{self.total_runs} nen")
            return

        i = self.current_index
        px, py = self._positions[i]
        msg = get_message_for_index(self.messages, i)
        theme = self.themes[i]

        card = NotificationCard(
            self.root,
            index=i,
            total=self.total_runs,
            message=msg,
            theme=theme,
            x=px,
            y=py,
            width=card_w,
            height=card_h,
            on_close=self._on_card_closed,
        )
        card.bind("<Escape>", lambda _e: self.quit_all())
        self.cards.append(card)

        self.current_index += 1
        self.status_label.configure(text=f"Dang hien {self.current_index}/{self.total_runs}")
        if self.current_index < self.total_runs:
            self._scheduled_id = self.root.after(
                self.delay_ms, lambda: self._spawn_next_cascade(card_w, card_h)
            )
        else:
            self.status_label.configure(text=f"Hoan tat {self.total_runs}/{self.total_runs}")

    def _on_card_closed(self, card: NotificationCard) -> None:
        if card in self.cards:
            self.cards.remove(card)

    def _start_sequential(self) -> None:
        w, h = 480, 240
        x = (self.screen_w - w) // 2
        y = (self.screen_h - h) // 2

        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.geometry(f"{w}x{h}+{x}+{y}")
        win.bind("<Escape>", lambda _e: self.quit_all())
        win.bind("<space>", lambda _e: self._seq_next())

        self.seq_canvas = tk.Canvas(win, width=w, height=h, highlightthickness=0, bd=0)
        self.seq_canvas.pack(fill="both", expand=True)
        self.seq_w, self.seq_h = w, h
        self.seq_window = win
        self.current_index = 0
        self._render_sequential_step()

    def _render_sequential_step(self) -> None:
        if self.seq_window is None or not self.seq_window.winfo_exists():
            return
        i = self.current_index
        theme = self.themes[i]
        msg = get_message_for_index(self.messages, i)
        c = self.seq_canvas
        w, h = self.seq_w, self.seq_h

        c.delete("all")
        draw_themed_background(c, w, h, theme, seed=3030 + i * 71)

        c.create_text(
            20, 22, anchor="w",
            text=f"Thong bao {i + 1} / {self.total_runs}  ·  Nen: {theme.name}",
            fill=theme.subtext_hex, font=("Segoe UI Semibold", 10),
        )
        c.create_line(
            20, 40, w - 20, 40, fill=lerp_hex(theme.top_hex, theme.border_hex, 0.5)
        )
        c.create_text(
            w // 2, h // 2 - 4, anchor="center",
            width=w - 56, justify="center",
            text=msg, fill=theme.text_hex, font=("Segoe UI Semibold", 14),
        )

        bar_x0, bar_x1, bar_y = 24, w - 24, h - 42
        c.create_rectangle(
            bar_x0, bar_y, bar_x1, bar_y + 6,
            fill=lerp_hex(theme.bottom_hex, theme.border_hex, 0.3), outline="",
        )
        prog_w = int((bar_x1 - bar_x0) * ((i + 1) / self.total_runs))
        c.create_rectangle(
            bar_x0, bar_y, bar_x0 + prog_w, bar_y + 6,
            fill=theme.accent_hex, outline="",
        )

        next_label = "Tiep theo ->" if i + 1 < self.total_runs else "Chay lai"
        next_id = c.create_text(
            w - 24, h - 18, anchor="e", text=next_label,
            fill=theme.accent_hex, font=("Segoe UI Semibold", 10),
        )
        close_id = c.create_text(
            24, h - 18, anchor="w", text="Dong (Esc)",
            fill=theme.subtext_hex, font=("Segoe UI", 9),
        )
        c.tag_bind(
            next_id, "<Button-1>",
            lambda _e: self._seq_next() if i + 1 < self.total_runs else self.restart(),
        )
        c.tag_bind(close_id, "<Button-1>", lambda _e: self.quit_all())

        if self._scheduled_id is not None:
            self.root.after_cancel(self._scheduled_id)
            self._scheduled_id = None

        if i + 1 < self.total_runs:
            self._scheduled_id = self.root.after(self.delay_ms, self._seq_next)

    def _seq_next(self) -> None:
        if self.current_index + 1 < self.total_runs:
            self.current_index += 1
            self._render_sequential_step()

    def restart(self) -> None:
        if self._scheduled_id is not None:
            self.root.after_cancel(self._scheduled_id)
            self._scheduled_id = None
        for card in list(self.cards):
            if card.winfo_exists():
                card.destroy()
        self.cards.clear()
        if self.control_bar is not None and self.control_bar.winfo_exists():
            self.control_bar.destroy()
            self.control_bar = None
        if self.seq_window is not None and self.seq_window.winfo_exists():
            self.seq_window.destroy()
            self.seq_window = None

        if self.mode == "lan_luot":
            self._start_sequential()
        else:
            self._start_cascade()

    def quit_all(self) -> None:
        if self._scheduled_id is not None:
            self.root.after_cancel(self._scheduled_id)
            self._scheduled_id = None
        for card in list(self.cards):
            if card.winfo_exists():
                card.destroy()
        self.cards.clear()
        self.root.quit()
        self.root.destroy()

    def run(self) -> None:
        if self.mode == "lan_luot":
            self._start_sequential()
        else:
            self._start_cascade()
        self.root.mainloop()


def enable_windows_dpi_awareness() -> None:
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Hien 30 thong bao voi 30 nen khac nhau."
    )
    parser.add_argument(
        "--mode",
        choices=("xep_chong", "lan_luot"),
        default=CHE_DO,
        help="Che do hien thi: xep_chong (bung 30 cua so) hoac lan_luot (1 cua so doi 30 nen).",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=SO_LAN_CHAY,
        help="So lan chay thong bao (mac dinh 30).",
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=None,
        help="Thoi gian nghi giua cac thong bao (ms).",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Kiem tra khoi tao 30 nen va thoat nhanh (dung de test).",
    )
    args = parser.parse_args()

    enable_windows_dpi_awareness()

    if args.verify:
        root = tk.Tk()
        root.withdraw()
        assert len(THEMES_30) == 30, f"Expected 30 themes, got {len(THEMES_30)}"
        assert len({t.name for t in THEMES_30}) == 30, "Theme names must be unique"
        assert len({(t.top_hex, t.bottom_hex) for t in THEMES_30}) == 30, "Backgrounds must be unique"
        card = NotificationCard(
            root,
            index=0,
            total=args.count,
            message=get_message_for_index(DONG_HIEN_THI, 0),
            theme=THEMES_30[0],
            x=100,
            y=100,
        )
        card.update_idletasks()
        card.close_card()
        root.destroy()
        print("VERIFY OK: 30 unique backgrounds & NotificationCard ready")
        return 0

    app = NotificationApp(
        messages=DONG_HIEN_THI,
        total_runs=args.count,
        mode=args.mode,
        delay_ms=args.delay,
    )
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
