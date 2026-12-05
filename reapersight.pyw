"""
ReaperSight: прицел-оверлей для любых шутеров. Встроенные и свои прицелы,
скрытие по зажатой кнопке. Windows, Python 3.8+, сторонние библиотеки не нужны.
Запуск: двойной щелчок по reapersight.pyw (откроется без консоли)
"""
import base64
import io
import json
import math
import os
import queue
import random
import shutil
import struct
import sys
import time
import uuid
import zlib
import ctypes
import tkinter as tk
from tkinter import colorchooser, filedialog

try:   # импорт PNG: нужен Pillow
    from PIL import Image as _PILImage
    PIL_OK = True
except Exception:
    PIL_OK = False

try:   # размытие фона в окне настроек: нужен Pillow (ImageGrab, ImageFilter, ImageTk)
    from PIL import ImageGrab, ImageFilter, ImageTk
    BLUR_OK = PIL_OK
except Exception:
    BLUR_OK = False

try:   # трей: нужны pystray и Pillow; если их нет, закрытие окна просто закрывает программу
    import pystray
    from PIL import Image
    TRAY_OK = True
except Exception:
    TRAY_OK = False

if getattr(sys, "frozen", False):
    # собранная версия (.exe / установщик): данные в %APPDATA%\ReaperSight, туда можно писать всегда
    DATA_DIR = os.path.join(os.environ.get("APPDATA") or os.path.dirname(sys.executable), "ReaperSight")
else:
    DATA_DIR = os.path.dirname(os.path.abspath(__file__))
os.makedirs(DATA_DIR, exist_ok=True)
CH_DIR = os.path.join(DATA_DIR, "crosshairs")   # PNG-прицелы (импортированные и нарисованные)
os.makedirs(CH_DIR, exist_ok=True)
DB_FILE = os.path.join(DATA_DIR, "crosshairs.json")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")

IS_WIN = sys.platform == "win32"
user32 = ctypes.windll.user32 if IS_WIN else None

# ---------- тема ----------
W, H = 880, 704
BG_TOP, BG_BOT = "#0a0b11", "#151729"
CARD, CARD_HI, BORDER = "#171a28", "#20243a", "#2a2f47"
TEXT, MUTED = "#eef0f8", "#8088a6"
ACC1, ACC2 = "#7c5cff", "#38bdf8"
TRACK = "#2a2f47"
PREV1, PREV2 = "#0c101c", "#1a2140"
APP_VERSION = "1.1.0"

THEME_KEYS = ("BG_TOP", "BG_BOT", "CARD", "CARD_HI", "BORDER", "TEXT", "MUTED", "ACC1", "ACC2", "TRACK", "PREV1", "PREV2")
THEMES = {
    "default": {k: globals()[k] for k in THEME_KEYS},
    # рождественская тема: хвойный зелёный, бордовый, красно-зелёный градиент
    "xmas": {"BG_TOP": "#07170f", "BG_BOT": "#1d0a10", "CARD": "#12261c", "CARD_HI": "#1c3a2a",
             "BORDER": "#2f5a43", "TEXT": "#f7f3e8", "MUTED": "#9db9a8", "ACC1": "#e63946",
             "ACC2": "#2ecc71", "TRACK": "#2a4a38", "PREV1": "#06120c", "PREV2": "#15321f"},
}


def F(size, bold=False):
    return ("Segoe UI", -size, "bold" if bold else "normal")   # пиксельные размеры, не зависят от DPI


ICON_48 = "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"
ICON_48_XMAS = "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"
ICON_64_XMAS = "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"
ICON_64 = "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"

TRANSPARENT = "#010101"   # этот цвет окно оверлея делает прозрачным
SIZE = 256                # размер окна оверлея
SWATCHES = ["#00ff00", "#00fff7", "#ffff00", "#ff3b3b", "#ff2bd6", "#ffffff", "#ff8800"]

def preset(name, sub, kind, size, gap, thickness, color, outline=0, dot=False):
    return {"name": name, "sub": sub, "type": kind, "size": size, "gap": gap, "thickness": thickness,
            "outline": outline, "dot": dot, "color": color, "builtin": True}


# Универсальные прицелы (размеры в пикселях).
PRESETS = [
    preset("Кружок", "Кольцо", "circle", 6, 0, 1, "#00fff7"),
    preset("Кружок с точкой", "Кольцо + точка", "circle_dot", 8, 0, 1, "#00ff00"),
    preset("Кольцо", "Среднее кольцо", "circle", 14, 0, 2, "#ffffff"),
    preset("Толстое кольцо", "Хорошо видно", "circle", 12, 0, 3, "#ff2bd6"),
    preset("Снайперский круг", "Большой круг + точка", "circle_dot", 22, 0, 1, "#ffff00"),
    preset("Точка", "Одна точка", "dot", 2, 0, 1, "#ff3b3b"),
    preset("Мини-точка", "Минимальный", "dot", 1, 0, 1, "#00ff00"),
    preset("Классический крест", "Крест", "cross", 10, 4, 2, "#00ff00"),
    preset("Тонкий крест", "С обводкой", "cross", 8, 2, 1, "#ffffff", outline=1),
    preset("Крест с точкой", "Крест + точка", "cross", 6, 3, 1, "#00fff7", dot=True),
    preset("T-образный", "Без верхней линии", "tcross", 8, 3, 2, "#ffff00"),
    preset("X-прицел", "Диагонали", "x", 6, 2, 1, "#ff8800"),
]
DEFAULT_SETTINGS = {"hotkey": 0x02, "hold_enabled": True, "selected": "Классический крест", "tray_hint_shown": False, "xmas": False, "tweaks": {}, "keys": {}}   # 0x02 = ПКМ


HOTKEY_ACTIONS = (   # (идентификатор, название); "hold" хранится в settings["hotkey"], остальные в settings["keys"]
    ("hold", "Скрывать прицел (удерживать)"),
    ("toggle", "Показать / скрыть прицел"),
    ("next", "Следующий прицел"),
    ("prev", "Предыдущий прицел"),
    ("size_up", "Размер прицела +"),
    ("size_down", "Размер прицела −"),
    ("window", "Показать / скрыть окно"),
)
TWEAK_KEYS = ("size", "gap", "thickness", "outline", "dot", "color")   # что запоминается для каждого прицела


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ---------- файлы ----------
def load_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data.get("selected"), str):
            data["selected"] = "Классический крест"
        merged = {**DEFAULT_SETTINGS, **data}
        merged["tweaks"] = dict(merged["tweaks"]) if isinstance(merged.get("tweaks"), dict) else {}
        merged["keys"] = {k: v for k, v in merged["keys"].items() if isinstance(v, int)} \
            if isinstance(merged.get("keys"), dict) else {}
        return merged
    except (OSError, json.JSONDecodeError, AttributeError):
        return {**DEFAULT_SETTINGS, "tweaks": {}, "keys": {}}


def save_settings(s):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)


def load_user_items():
    """Только свои прицелы. Старый формат (список) отбрасывается."""
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and data.get("version") == 2:
            return [i for i in data.get("items", []) if isinstance(i, dict) and i.get("name")
                    and (i.get("type") != "image" or os.path.exists(crosshair_path(str(i.get("file", "")))))]
    except (OSError, json.JSONDecodeError):
        pass
    save_user_items([])
    return []


def save_user_items(items):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump({"version": 2, "items": items}, f, ensure_ascii=False, indent=2)


# ---------- цвета и анимации ----------
def hex2rgb(c):
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def lerp(a, b, t):
    ra, rb = hex2rgb(a), hex2rgb(b)
    return "#%02x%02x%02x" % tuple(int(ra[i] + (rb[i] - ra[i]) * t) for i in range(3))


def ease_out(t):
    return 1 - (1 - t) ** 3


def ease_back(t):
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def tween(w, key, a, b, ms, cb, easing=ease_out):
    """Плавное изменение значения от a к b за ms миллисекунд."""
    try:
        jobs = w.__dict__.setdefault("_tw", {})
        if key in jobs:
            w.after_cancel(jobs[key])
    except tk.TclError:
        return
    t0 = time.perf_counter()

    def step():
        t = min(1.0, (time.perf_counter() - t0) * 1000 / ms)
        try:
            cb(a + (b - a) * easing(t))
            if t < 1:
                jobs[key] = w.after(8, step)
            else:
                jobs.pop(key, None)
        except tk.TclError:
            pass   # виджет уже уничтожен

    step()


def round_rect(cv, x1, y1, x2, y2, r, **kw):
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


def rounded_gradient(cv, x0, y0, w, h, r, c1, c2, tag, horizontal=True):
    n = w if horizontal else h
    for i in range(n):
        col = lerp(c1, c2, i / max(1, n - 1))
        d = min(i, n - 1 - i)
        inset = r - math.sqrt(max(0, r * r - (r - d - 0.5) ** 2)) if d < r else 0
        if horizontal:
            cv.create_line(x0 + i, y0 + inset, x0 + i, y0 + h - inset, fill=col, tags=tag)
        else:
            cv.create_line(x0 + inset, y0 + i, x0 + w - inset, y0 + i, fill=col, tags=tag)


# ---------- клавиши (Windows) ----------
MOUSE_NAMES = {1: "ЛКМ", 2: "ПКМ", 4: "СКМ", 5: "Мышь 4", 6: "Мышь 5"}
SPECIAL_NAMES = {0x09: "Tab", 0x10: "Shift", 0x11: "Ctrl", 0x12: "Alt", 0x14: "Caps Lock",
                 0x20: "Space", 0x0D: "Enter", 0x08: "Backspace"}


def key_down(vk):
    return bool(IS_WIN and (user32.GetAsyncKeyState(vk) & 0x8000))


def vk_name(vk):
    if vk in MOUSE_NAMES:
        return MOUSE_NAMES[vk]
    if vk in SPECIAL_NAMES:
        return SPECIAL_NAMES[vk]
    if 0x70 <= vk <= 0x87:
        return f"F{vk - 0x6F}"
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        return chr(vk)
    if IS_WIN:
        scan = user32.MapVirtualKeyW(vk, 0)
        buf = ctypes.create_unicode_buffer(64)
        if user32.GetKeyNameTextW(scan << 16, buf, 64):
            return buf.value
    return f"Key {vk}"


def make_click_through(win, no_activate=False):
    if not IS_WIN:
        return
    win.update_idletasks()
    hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
    style = user32.GetWindowLongW(hwnd, -20)
    flags = 0x80000 | 0x20 | 0x80 | (0x08000000 if no_activate else 0)
    user32.SetWindowLongW(hwnd, -20, style | flags)


def dark_title_bar(win):
    if not IS_WIN:
        return
    try:
        win.update_idletasks()
        hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
        val = ctypes.c_int(1)
        for attr in (20, 19):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(val), 4)
    except Exception:
        pass


# ---------- геометрия прицела: чёткие пиксели ----------
def disc_rects(R):
    """Заполненный круг радиуса R, симметричный относительно центра (без «битых» пикселей)."""
    rects, lim = [], (R + 0.2) ** 2
    for y in range(-R, R):
        run = None
        for x in range(-R, R):
            ok = (x + 0.5) ** 2 + (y + 0.5) ** 2 <= lim
            if ok and run is None:
                run = x
            elif not ok and run is not None:
                rects.append((run, y, x, y + 1))
                run = None
        if run is not None:
            rects.append((run, y, R, y + 1))
    return rects


def ring_rects(R, t):
    inner = max(0, R - t)
    if inner <= 0:
        return disc_rects(R)
    rects, outer2, inner2 = [], (R + 0.25) ** 2, inner ** 2
    for y in range(-R, R):
        run = None
        for x in range(-R, R):
            d2 = (x + 0.5) ** 2 + (y + 0.5) ** 2
            ok = inner2 < d2 <= outer2
            if ok and run is None:
                run = x
            elif not ok and run is not None:
                rects.append((run, y, x, y + 1))
                run = None
        if run is not None:
            rects.append((run, y, R, y + 1))
    return rects


def crosshair_path(fn):
    return os.path.join(CH_DIR, fn)


def new_file_name():
    return uuid.uuid4().hex[:10] + ".png"


def write_png(path, w, h, rows):
    """Пишет RGBA PNG без сторонних библиотек. rows: список из h строк по w*4 байт."""
    raw = b"".join(b"\x00" + bytes(r) for r in rows)

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


_PHOTOS = {}


def load_photo(fn):
    key = (fn, "base")
    if key not in _PHOTOS:
        try:
            _PHOTOS[key] = tk.PhotoImage(file=crosshair_path(fn))
        except Exception:
            _PHOTOS[key] = None
    return _PHOTOS[key]


def scaled_photo(fn, sc):
    """Картинка с целым увеличением или уменьшением (чёткие пиксели)."""
    base = load_photo(fn)
    if base is None:
        return None
    if sc >= 1:
        mode, f = "z", max(1, int(round(sc)))
    else:
        mode, f = "s", max(1, int(round(1 / sc)))
    if f == 1:
        return base
    key = (fn, mode, f)
    if key not in _PHOTOS:
        _PHOTOS[key] = base.zoom(f) if mode == "z" else base.subsample(f)
    return _PHOTOS[key]


def drop_photo_cache(fn):
    for k in [k for k in _PHOTOS if k[0] == fn]:
        del _PHOTOS[k]


def process_png(im, side, pixel):
    """Приводит картинку к нужному размеру: чётные стороны (центр точно посередине), без полупрозрачности."""
    w, h = im.size
    k = side / max(w, h)
    nw, nh = max(1, round(w * k)), max(1, round(h * k))
    nw, nh = nw + nw % 2, nh + nh % 2
    out = im.resize((nw, nh), _PILImage.NEAREST if pixel else _PILImage.LANCZOS)
    r, g, b, a = out.split()
    a = a.point(lambda v: 255 if v >= 128 else 0)   # без тёмной каймы на краях
    return _PILImage.merge("RGBA", (r, g, b, a))


def photo_from_pil(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return tk.PhotoImage(data=base64.b64encode(buf.getvalue()))


def crosshair_rects(ch):
    """-> (прямоугольники обводки, прямоугольники заливки, максимальный вылет от центра).
    Координаты целые, (0, 0) - граница между пикселями в центре экрана."""
    if ch["type"] == "image":
        photo = load_photo(ch["file"])
        return [], [], (max(1, math.ceil(max(photo.width(), photo.height()) / 2)) if photo else 1)
    s, g, t = ch["size"], ch["gap"], max(1, ch["thickness"])
    o = ch.get("outline", 0)
    kind = ch["type"]
    lo = -(t // 2)
    hi = lo + t
    fills = []
    if kind in ("cross", "tcross"):
        odd = t % 2   # при нечётной толщине центр креста лежит на пикселе: зазор считаем симметрично
        fills = [(g + odd, lo, g + odd + s, hi), (-g - s, lo, -g, hi), (lo, g + odd, hi, g + odd + s)]
        if kind == "cross":
            fills.append((lo, -g - s, hi, -g))
        if ch.get("dot"):
            fills.append((lo, lo, hi, hi))
    elif kind == "x":
        for i in range(g, g + s):
            fills += [(i, i, i + t, i + t), (-i - t, i, -i, i + t),
                      (i, -i - t, i + t, -i), (-i - t, -i - t, -i, -i)]
    elif kind in ("circle", "circle_dot"):
        fills = ring_rects(max(1, s), t)
        if kind == "circle_dot":
            fills += disc_rects(1 if s < 5 else 2)
    elif kind == "dot":
        fills = disc_rects(max(1, s))
    outline = []
    if o > 0 and kind in ("cross", "tcross", "x"):
        outline = [(a - o, b - o, c + o, d + o) for a, b, c, d in fills]
    ext = max([1] + [abs(v) for r in fills + outline for v in r])
    return outline, fills, ext


def draw_rects(cv, rects, ox, oy, sc, fill, tag):
    for x1, y1, x2, y2 in rects:
        cv.create_rectangle(ox + x1 * sc, oy + y1 * sc, ox + x2 * sc, oy + y2 * sc,
                            fill=fill, outline="", width=0, tags=tag)


def draw_crosshair(cv, ch, ox, oy, sc, tag):
    if ch["type"] == "image":
        photo = scaled_photo(ch["file"], sc)
        if photo is not None:
            cv.create_image(ox, oy, image=photo, anchor="center", tags=tag)
        return
    outline, fills, _ = crosshair_rects(ch)
    draw_rects(cv, outline, ox, oy, sc, "#000000", tag)
    draw_rects(cv, fills, ox, oy, sc, ch["color"], tag)


# ---------- виджеты ----------
_GRAD_CACHE = {}


def gradient_frames(w, h, levels=6):
    """Градиент кнопки в нескольких степенях подсветки (готовые картинки, переключаются мгновенно)."""
    key = (w, h, ACC1, ACC2)
    if key not in _GRAD_CACHE:
        frames = []
        for i in range(levels):
            lv = i / (levels - 1) * 0.30
            c1, c2 = lerp(ACC1, "#ffffff", lv), lerp(ACC2, "#ffffff", lv)
            img = tk.PhotoImage(width=w, height=1)
            img.put("{" + " ".join(lerp(c1, c2, x / max(1, w - 1)) for x in range(w)) + "}")
            frames.append(img.zoom(1, h))
        _GRAD_CACHE[key] = frames
    return _GRAD_CACHE[key]


def corner_masks(cv, w, h, r, color):
    """Скругляет углы прямоугольной картинки, закрашивая их цветом фона."""
    for x, y, sx, sy in ((0, 0, 1, 1), (w, 0, -1, 1), (0, h, 1, -1), (w, h, -1, -1)):
        pts = [x, y, x + sx * r, y]
        for k in range(9):
            phi = math.radians(90 * k / 8)
            pts += [x + sx * r - sx * r * math.sin(phi), y + sy * r - sy * r * math.cos(phi)]
        cv.create_polygon(pts, fill=color, outline="")


class Button(tk.Canvas):
    def __init__(self, parent, text, command, w, h, kind="ghost", bg=None, r=11):
        bg = bg or CARD
        super().__init__(parent, width=w, height=h, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.w, self.h, self.r, self.kind, self.text, self.command = w, h, r, kind, text, command
        self.hover = 0.0
        self.active = False
        if kind == "primary":
            self.frames = gradient_frames(w, h)
            self.img = self.create_image(0, 0, anchor="nw", image=self.frames[0])
            corner_masks(self, w, h, r, bg)
            fg = "#ffffff"
        else:
            self.shape = round_rect(self, 1, 1, w - 1, h - 1, r, fill=CARD_HI, outline=BORDER)
            fg = TEXT
        self.label = self.create_text(w / 2, h / 2, text=text, fill=fg, font=F(13, True))
        self.bind("<Enter>", lambda e: tween(self, "hv", self.hover, 1.0, 150, self._set_hover))
        self.bind("<Leave>", lambda e: tween(self, "hv", self.hover, 0.0, 200, self._set_hover))
        self.bind("<Button-1>", lambda e: self.command())

    def _set_hover(self, v):
        self.hover = v
        if self.kind == "primary":
            self.itemconfigure(self.img, image=self.frames[int(round(v * (len(self.frames) - 1)))])
        elif self.active:
            self.itemconfigure(self.shape, fill=lerp(CARD_HI, ACC1, 0.28 + 0.1 * v), outline=ACC1)
        else:
            self.itemconfigure(self.shape, fill=lerp(CARD_HI, "#2c3254", v), outline=lerp(BORDER, ACC1, v * 0.9))

    def set_active(self, flag):
        self.active = flag
        if self.kind != "primary":
            self._set_hover(self.hover)

    def set_text(self, text):
        self.text = text
        self.itemconfigure(self.label, text=text)


class Toggle(tk.Canvas):
    def __init__(self, parent, value, command, bg=None):
        bg = bg or CARD
        super().__init__(parent, width=46, height=26, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.value, self.command = value, command
        self.pos = 1.0 if value else 0.0
        self.bind("<Button-1>", self._click)
        self.draw()

    def _click(self, _e):
        self.value = not self.value
        tween(self, "p", self.pos, 1.0 if self.value else 0.0, 190, self._set)
        self.command(self.value)

    def _set(self, v):
        self.pos = v
        self.draw()

    def draw(self):
        self.delete("all")
        col = lerp(TRACK, ACC1, self.pos)
        self.create_oval(0, 0, 26, 26, fill=col, outline="")
        self.create_oval(20, 0, 46, 26, fill=col, outline="")
        self.create_rectangle(13, 0, 33, 26, fill=col, outline="")
        x = 3 + self.pos * 20
        self.create_oval(x, 4, x + 18, 22, fill=lerp(col, "#000000", 0.35), outline="")
        self.create_oval(x, 3, x + 18, 21, fill="#ffffff", outline="")


class Slider(tk.Canvas):
    PAD = 12

    def __init__(self, parent, lo, hi, value, command, width, bg=None):
        bg = bg or CARD
        super().__init__(parent, width=width, height=28, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.lo, self.hi, self.w, self.command, self.value = lo, hi, width, command, value
        self.knob, self.hov, self.drag = 8.0, False, False
        self.bind("<Enter>", lambda e: self._knob(True, None))
        self.bind("<Leave>", lambda e: self._knob(False, None))
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._move)
        self.bind("<ButtonRelease-1>", self._release)
        self.draw()

    def _target(self):
        return 11.0 if self.drag else (9.5 if self.hov else 8.0)

    def _knob(self, hov, drag):
        if hov is not None:
            self.hov = hov
        if drag is not None:
            self.drag = drag
        tween(self, "k", self.knob, self._target(), 140, self._set_knob)

    def _set_knob(self, v):
        self.knob = v
        self.draw()

    def _move(self, e):
        x = clamp(e.x, self.PAD, self.w - self.PAD)
        v = round(self.lo + (x - self.PAD) / (self.w - 2 * self.PAD) * (self.hi - self.lo))
        if v != self.value:
            self.value = v
            self.draw()
            self.command(v)

    def _press(self, e):
        self._knob(None, True)
        self._move(e)

    def _release(self, _e):
        self._knob(None, False)

    def set(self, v):
        self.value = v
        self.draw()

    def draw(self):
        self.delete("all")
        p, cy = self.PAD, 14
        x = p + (self.value - self.lo) / (self.hi - self.lo) * (self.w - 2 * p)
        self.create_line(p, cy, self.w - p, cy, fill=TRACK, width=6, capstyle="round")
        if x > p:
            step = 8
            px = p
            while px < x:
                nx = min(x, px + step)
                self.create_line(px, cy, nx + 0.5, cy, fill=lerp(ACC1, ACC2, (px - p) / max(1, self.w - 2 * p)), width=6)
                px = nx
            self.create_oval(p - 3, cy - 3, p + 3, cy + 3, fill=ACC1, outline="")
        k = self.knob
        self.create_oval(x - k, cy - k + 2, x + k, cy + k + 2, fill="#0b0d18", outline="")
        self.create_oval(x - k, cy - k, x + k, cy + k, fill="#ffffff", outline=lerp(ACC1, ACC2, x / self.w), width=2)


class Swatch(tk.Canvas):
    def __init__(self, parent, color, command, bg=None):
        bg = bg or CARD
        super().__init__(parent, width=30, height=30, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.color, self.command = color, command
        self.hov, self.sel = 0.0, 0.0
        self.bind("<Enter>", lambda e: tween(self, "h", self.hov, 1.0, 120, self._h))
        self.bind("<Leave>", lambda e: tween(self, "h", self.hov, 0.0, 160, self._h))
        self.bind("<Button-1>", lambda e: self.command(self.color))
        self.draw()

    def _h(self, v):
        self.hov = v
        self.draw()

    def _s(self, v):
        self.sel = v
        self.draw()

    def set_selected(self, flag):
        tween(self, "s", self.sel, 1.0 if flag else 0.0, 180, self._s)

    def draw(self):
        self.delete("all")
        r = 9 + 1.5 * self.hov
        self.create_oval(15 - r, 15 - r, 15 + r, 15 + r, fill=self.color, outline="")
        if self.sel > 0.01:
            rr = 11 + 3.5 * self.sel
            self.create_oval(15 - rr, 15 - rr, 15 + rr, 15 + rr, outline=lerp(CARD, TEXT, self.sel), width=2)


class SearchBox(tk.Canvas):
    def __init__(self, parent, var, w, h, bg=None):
        bg = bg or CARD
        super().__init__(parent, width=w, height=h, bg=bg, highlightthickness=0, bd=0)
        self.w, self.h, self.var = w, h, var
        self.focus = 0.0
        self.entry = tk.Entry(self, textvariable=var, bg=CARD_HI, fg=TEXT, insertbackground=TEXT,
                              relief="flat", bd=0, font=F(13), highlightthickness=0)
        self.create_window(38, h / 2, window=self.entry, anchor="w", width=w - 52)
        self.entry.bind("<FocusIn>", lambda e: tween(self, "f", self.focus, 1.0, 160, self._f))
        self.entry.bind("<FocusOut>", lambda e: tween(self, "f", self.focus, 0.0, 200, self._f))
        var.trace_add("write", lambda *a: self.draw())
        self.draw()

    def _f(self, v):
        self.focus = v
        self.draw()

    def draw(self):
        self.delete("bg")
        round_rect(self, 1, 1, self.w - 1, self.h - 1, 12, fill=CARD_HI,
                   outline=lerp(BORDER, ACC1, self.focus), tags="bg")
        c = lerp(MUTED, TEXT, self.focus)
        self.create_oval(14, self.h / 2 - 7, 26, self.h / 2 + 5, outline=c, width=2, tags="bg")
        self.create_line(25, self.h / 2 + 4, 30, self.h / 2 + 9, fill=c, width=2, tags="bg")
        if not self.var.get():
            self.create_text(40, self.h / 2, text="Поиск игрока", anchor="w", fill=MUTED, font=F(13), tags="bg")
        self.tag_lower("bg")


class Row(tk.Canvas):
    def __init__(self, parent, ch, w, h, on_click):
        super().__init__(parent, width=w, height=h, bg=CARD, highlightthickness=0, bd=0, cursor="hand2")
        self.ch, self.w, self.h = ch, w, h
        self.hov, self.sel = 0.0, 0.0
        self.bg_item = round_rect(self, 1, 1, w - 1, h - 1, 13, fill=CARD, outline=CARD)
        round_rect(self, 8, 8, 50, h - 8, 9, fill=PREV1, outline="")
        self.draw_thumb()
        self.create_text(62, h / 2 - 9, anchor="w", text=ch["name"], fill=TEXT, font=F(14, True))
        self.create_text(62, h / 2 + 11, anchor="w", text=ch.get("sub") or "Мой прицел", fill=MUTED, font=F(11))
        if ch.get("pro"):
            rounded_gradient(self, w - 50, h / 2 - 9, 38, 18, 9, ACC1, ACC2, "badge")
            self.create_text(w - 31, h / 2, text="PRO", fill="#ffffff", font=F(10, True))
        self.bind("<Enter>", lambda e: tween(self, "h", self.hov, 1.0, 130, self._h))
        self.bind("<Leave>", lambda e: tween(self, "h", self.hov, 0.0, 200, self._h))
        self.bind("<Button-1>", lambda e: on_click())
        self.paint()

    def draw_thumb(self):
        _o, _f, ext = crosshair_rects(self.ch)
        draw_crosshair(self, self.ch, 29, self.h / 2, min(3.0, 15.0 / ext), "th")

    def refresh(self):
        """Прицел изменили: обновляем маленькое превью."""
        self.delete("th")
        self.draw_thumb()

    def _h(self, v):
        self.hov = v
        self.paint()

    def _s(self, v):
        self.sel = v
        self.paint()

    def paint(self):
        self.itemconfigure(self.bg_item, fill=lerp(CARD, CARD_HI, max(self.hov * 0.6, self.sel)),
                           outline=lerp(lerp(CARD, BORDER, self.hov), ACC1, self.sel))

    def set_selected(self, flag, animate=True):
        target = 1.0 if flag else 0.0
        if animate:
            tween(self, "s", self.sel, target, 220, self._s)
        else:
            self.sel = target
            self.paint()


class ScrollList(tk.Frame):
    def __init__(self, parent, width, height, bg=None):
        bg = bg or CARD
        super().__init__(parent, bg=bg, width=width, height=height)
        self.pack_propagate(False)
        self.view_h = height
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, yscrollincrement=16)
        self.canvas.pack(fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.canvas.create_window((0, 0), window=self.inner, anchor="nw", width=width)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=(0, 0, width, max(height, self.inner.winfo_reqheight()))))
        self.canvas.bind_all("<MouseWheel>", self._wheel, add="+")

    def _wheel(self, e):
        try:
            x0, y0 = self.winfo_rootx(), self.winfo_rooty()
            inside = x0 <= e.x_root <= x0 + self.winfo_width() and y0 <= e.y_root <= y0 + self.winfo_height()
            if inside and self.winfo_viewable() and self.inner.winfo_reqheight() > self.view_h:
                self.canvas.yview_scroll(int(-e.delta / 120) * 3, "units")
        except tk.TclError:
            pass   # список уже пересоздан


class IconButton(tk.Canvas):
    """Круглая иконка-кнопка: шестерёнка (вращается при наведении) или крестик."""

    def __init__(self, parent, kind, size, command, bg=None):
        super().__init__(parent, width=size, height=size, bg=bg or BG_TOP, highlightthickness=0, bd=0, cursor="hand2")
        self.kind, self.size, self.command = kind, size, command
        self.hover = 0.0
        self.bind("<Enter>", lambda e: tween(self, "hv", self.hover, 1.0, 180, self._set))
        self.bind("<Leave>", lambda e: tween(self, "hv", self.hover, 0.0, 240, self._set))
        self.bind("<Button-1>", lambda e: self.command())
        self.draw()

    def _set(self, v):
        self.hover = v
        self.draw()

    def draw(self):
        self.delete("all")
        s, c = self.size, self.size / 2
        fill = lerp(CARD, CARD_HI, 0.4 + 0.6 * self.hover)
        round_rect(self, 1, 1, s - 1, s - 1, 12, fill=fill, outline=lerp(BORDER, ACC1, self.hover * 0.9))
        col = lerp(MUTED, TEXT, self.hover)
        if self.kind == "gear":
            rot = math.radians(60 * self.hover)
            step = 2 * math.pi / 8
            pts = []
            for i in range(8):
                a = i * step + rot
                for da, r in ((-0.27, 7.4), (-0.15, 10.6), (0.15, 10.6), (0.27, 7.4)):
                    pts += [c + math.cos(a + da * step) * r, c + math.sin(a + da * step) * r]
            self.create_oval(c - 7.6, c - 7.6, c + 7.6, c + 7.6, fill=col, outline="")
            self.create_polygon(pts, fill=col, outline="")
            self.create_oval(c - 3.4, c - 3.4, c + 3.4, c + 3.4, fill=fill, outline="")
        else:
            self.create_line(c - 6, c - 6, c + 6, c + 6, fill=col, width=2, capstyle="round")
            self.create_line(c - 6, c + 6, c + 6, c - 6, fill=col, width=2, capstyle="round")


class Snow:
    """Снег поверх окна приложения. Отдельное прозрачное окно (как оверлей прицела), клики проходят сквозь него.
    Показывается, пока окно ReaperSight активно, чтобы не висеть над другими программами."""

    def __init__(self, root, w, h, count=90):
        self.root, self.w, self.h = root, w, h
        self.alive, self.shown = True, False
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=TRANSPARENT)
        self.win.attributes("-transparentcolor", TRANSPARENT)
        self.win.geometry(f"{w}x{h}+0+0")
        self.canvas = tk.Canvas(self.win, width=w, height=h, bg=TRANSPARENT, highlightthickness=0, bd=0)
        self.canvas.pack()
        make_click_through(self.win, no_activate=True)
        self.win.withdraw()
        colors = ("#ffffff", "#eaf4ff", "#d4e8ff")
        self.flakes = []
        for _ in range(count):
            r = random.choice((1, 1.5, 2, 2.5, 3))
            item = self.canvas.create_oval(0, 0, 1, 1, fill=random.choice(colors), outline="")
            self.flakes.append({"id": item, "x0": random.uniform(0, w), "y": random.uniform(0, h), "r": r,
                                "vy": 16 * r + random.uniform(5, 25), "amp": random.uniform(4, 16),
                                "ph": random.uniform(0, 6.28)})
        root.bind("<Configure>", self._on_conf, add="+")
        self.last = time.perf_counter()
        self.tick()

    def sync(self):
        try:
            self.win.geometry(f"{self.w}x{self.h}+{self.root.winfo_rootx()}+{self.root.winfo_rooty()}")
        except tk.TclError:
            pass

    def _on_conf(self, e):
        if self.alive and self.shown and e.widget is self.root:
            self.sync()

    def _root_active(self):
        try:
            hwnd = user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            return self.root.state() == "normal" and user32.GetForegroundWindow() == hwnd
        except Exception:
            return False

    def tick(self):
        if not self.alive:
            return
        now = time.perf_counter()
        dt = min(0.1, now - self.last)
        self.last = now
        try:
            want = self._root_active()
            if want != self.shown:
                self.shown = want
                if want:
                    self.sync()
                    self.win.deiconify()
                else:
                    self.win.withdraw()
            if self.shown:
                for f in self.flakes:
                    f["y"] += f["vy"] * dt
                    if f["y"] > self.h + 6:
                        f["y"], f["x0"] = -6, random.uniform(0, self.w)
                    x, r = f["x0"] + math.sin(f["ph"] + f["y"] / 38) * f["amp"], f["r"]
                    self.canvas.coords(f["id"], x - r, f["y"] - r, x + r, f["y"] + r)
            self.win.after(10 if self.shown else 120, self.tick)
        except tk.TclError:
            self.alive = False

    def stop(self):
        self.alive = False
        try:
            self.win.destroy()
        except tk.TclError:
            pass


EDITOR_SIZES = (16, 24, 32, 48, 64)
ED_AREA = 432


class PixelEditor:
    """Пиксельный редактор прицела. Центр сетки = центр экрана."""

    def __init__(self, app, parent, grid, n):
        self.app, self.n = app, n
        self.grid = [row[:] for row in grid]
        self.tool, self.color = "brush", "#00ff00"
        self.mirror_x = self.mirror_y = False
        self.undo, self.last, self.erase_btn = [], None, False
        self.canvas = tk.Canvas(parent, width=ED_AREA, height=ED_AREA, bg=PREV1, highlightthickness=0, bd=0,
                                cursor="crosshair")
        self.canvas.bind("<Button-1>", lambda e: self.press(e, False))
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<Button-3>", lambda e: self.press(e, True))
        self.canvas.bind("<B3-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-3>", self.release)
        self.prev_cv, self.prev_item, self.pimg = None, None, None
        self.build_grid()

    def cell(self):
        return ED_AREA // self.n

    def off(self):
        return (ED_AREA - self.cell() * self.n) // 2

    def checker(self, c, r):
        return lerp(PREV1, PREV2, 0.35 if (c + r) % 2 == 0 else 0.7)

    def build_grid(self):
        cv, n, cs, off = self.canvas, self.n, self.cell(), self.off()
        cv.delete("all")
        line = PREV2 if cs >= 10 else ""
        self.cells = []
        for r in range(n):
            row = []
            for c in range(n):
                x, y = off + c * cs, off + r * cs
                row.append(cv.create_rectangle(x, y, x + cs, y + cs, fill=self.grid[r][c] or self.checker(c, r),
                                               outline=line))
            self.cells.append(row)
        mid, guide = off + cs * n / 2, lerp(PREV1, ACC2, 0.5)
        cv.create_line(mid, off, mid, off + cs * n, fill=guide)
        cv.create_line(off, mid, off + cs * n, mid, fill=guide)
        self.rebuild_preview()

    def rebuild_preview(self):
        self.pimg = tk.PhotoImage(width=self.n, height=self.n)
        for r in range(self.n):
            for c in range(self.n):
                if self.grid[r][c]:
                    self.pimg.put(self.grid[r][c], to=(c, r))
        if self.prev_cv is not None:
            self.prev_cv.itemconfigure(self.prev_item, image=self.pimg)

    def set_cell(self, c, r, color):
        if self.grid[r][c] == color:
            return
        self.grid[r][c] = color
        self.canvas.itemconfigure(self.cells[r][c], fill=color or self.checker(c, r))
        if color:
            self.pimg.put(color, to=(c, r))
            self.pimg.transparency_set(c, r, False)
        else:
            self.pimg.transparency_set(c, r, True)

    def targets(self, c, r):
        pts = {(c, r)}
        if self.mirror_x:
            pts |= {(self.n - 1 - x, y) for x, y in pts}
        if self.mirror_y:
            pts |= {(x, self.n - 1 - y) for x, y in pts}
        return pts

    def paint(self, c, r):
        color = None if (self.tool == "eraser" or self.erase_btn) else self.color
        for x, y in self.targets(c, r):
            self.set_cell(x, y, color)

    def at(self, e):
        cs, off = self.cell(), self.off()
        c, r = (e.x - off) // cs, (e.y - off) // cs
        return (c, r) if 0 <= c < self.n and 0 <= r < self.n else None

    def press(self, e, erase):
        self.erase_btn = erase
        self.push_undo()
        pos = self.last = self.at(e)
        if pos is None:
            return
        if self.tool == "fill" and not erase:
            self.fill(*pos)
        else:
            self.paint(*pos)

    def drag(self, e):
        pos = self.at(e)
        if pos is None or (self.tool == "fill" and not self.erase_btn):
            return
        if self.last is None:
            self.last = pos
        for c, r in self.line(self.last, pos):
            self.paint(c, r)
        self.last = pos

    def release(self, _e):
        self.last = None

    @staticmethod
    def line(a, b):
        (x0, y0), (x1, y1) = a, b
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err, pts = dx + dy, []
        while True:
            pts.append((x0, y0))
            if x0 == x1 and y0 == y1:
                return pts
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def fill(self, c, r):
        new = None if self.erase_btn else self.color
        for sc, sr in self.targets(c, r):
            target = self.grid[sr][sc]
            if target == new:
                continue
            stack = [(sc, sr)]
            while stack:
                x, y = stack.pop()
                if not (0 <= x < self.n and 0 <= y < self.n) or self.grid[y][x] != target:
                    continue
                self.set_cell(x, y, new)
                stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]

    def push_undo(self):
        self.undo.append((self.n, [row[:] for row in self.grid]))
        if len(self.undo) > 40:
            self.undo.pop(0)

    def do_undo(self):
        if not self.undo:
            return
        n, grid = self.undo.pop()
        self.grid = grid
        if n != self.n:
            self.n = n
            self.build_grid()
            self.app.editor_sync_size()
        else:
            self.refresh_all()

    def refresh_all(self):
        for r in range(self.n):
            for c in range(self.n):
                self.canvas.itemconfigure(self.cells[r][c], fill=self.grid[r][c] or self.checker(c, r))
        self.rebuild_preview()

    def clear(self):
        self.push_undo()
        self.grid = [[None] * self.n for _ in range(self.n)]
        self.refresh_all()

    def resize(self, n):
        if n == self.n:
            return
        self.push_undo()
        old, m = self.grid, self.n
        new, d = [[None] * n for _ in range(n)], (n - m) // 2
        for r in range(m):
            for c in range(m):
                if old[r][c] and 0 <= r + d < n and 0 <= c + d < n:
                    new[r + d][c + d] = old[r][c]
        self.grid, self.n = new, n
        self.build_grid()

    def is_empty(self):
        return not any(any(row) for row in self.grid)

    def rgba_rows(self):
        rows = []
        for row in self.grid:
            b = bytearray()
            for col in row:
                if col:
                    r, g, bl = int(col[1:3], 16), int(col[3:5], 16), int(col[5:7], 16)
                    if (r, g, bl) == (1, 1, 1):   # этот цвет оверлей считает прозрачным
                        r = g = bl = 2
                    b += bytes((r, g, bl, 255))
                else:
                    b += b"\x00\x00\x00\x00"
            rows.append(bytes(b))
        return rows


# ---------- оверлей ----------
class Overlay:
    def __init__(self, root):
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=TRANSPARENT)
        if IS_WIN:
            self.win.attributes("-transparentcolor", TRANSPARENT)
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        self.win.geometry(f"{SIZE}x{SIZE}+{(sw - SIZE) // 2}+{(sh - SIZE) // 2}")
        self.canvas = tk.Canvas(self.win, width=SIZE, height=SIZE, bg=TRANSPARENT, highlightthickness=0, bd=0)
        self.canvas.pack()
        make_click_through(self.win)

    def draw(self, ch):
        self.canvas.delete("all")
        draw_crosshair(self.canvas, ch, SIZE // 2, SIZE // 2, 1, "x")

    def set_visible(self, visible):
        (self.win.deiconify if visible else self.win.withdraw)()


# ---------- приложение ----------
PV_X, PV_Y, PV_W, PV_H = 352, 84, 504, 160    # предпросмотр
ST_Y, ST_H = 260, 252                         # настройка
HK_Y, HK_H = 528, 84                          # кнопка скрытия
AC_Y = 628                                    # кнопки действий


class App:
    def __init__(self, root):
        self.root = root
        root.title("ReaperSight")
        root.geometry(f"{W}x{H}")
        root.resizable(False, False)
        root.configure(bg=BG_BOT)
        try:
            root.attributes("-alpha", 0.0)
        except tk.TclError:
            pass

        self.screen_h = root.winfo_screenheight()
        self.settings = load_settings()
        self.xmas = bool(self.settings.get("xmas"))
        if self.xmas:
            self.set_palette(True)
        self.apply_window_icon()
        self.user = load_user_items()
        self.items = []
        self.rebuild_items()
        names = [i["name"] for i in self.items]
        self.selected = names.index(self.settings["selected"]) if self.settings["selected"] in names else 0
        self.current = dict(self.items[self.selected])

        self.master_on = True
        self.modal_open = False
        self.modal_closing = False
        self.modal_hidden = []
        self.modal_widgets = []
        self.blur_frames = None
        self._after_modal = None
        self.editor = None
        self.key_prev, self.key_buttons, self.tab_key_btns = {}, {}, {}
        self.binding_action, self.binding_btn = "hold", None
        self._mdy = 0.0
        self.snow = None
        self.tray_icon = None
        self.tray_q = queue.Queue()
        self.overlay_visible = True
        self.binding = False
        self.bind_since = 0.0
        self._toast_job = None
        self.toast_a = 0.0
        self.query = tk.StringVar()
        self.row_widgets = {}

        self.overlay = Overlay(root)
        self.build_ui()
        self.select(self.selected, animate=False)
        self.query.trace_add("write", lambda *a: self.build_rows())
        self.poll()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        root.bind("<Escape>", lambda e: self.close_settings())
        dark_title_bar(root)
        if self.xmas:
            root.after(450, self.start_snow)
        tween(root, "fade", 0.0, 1.0, 380, lambda v: root.attributes("-alpha", v))

    # ----- данные -----
    def rebuild_items(self):
        base = [dict(p) for p in PRESETS] + [dict(u) for u in self.user]
        tweaks = self.settings.get("tweaks", {})
        self.items = []
        for it in base:
            merged = dict(it)
            saved = tweaks.get(it["name"])
            if isinstance(saved, dict):
                for k in TWEAK_KEYS:
                    if k in saved:
                        merged[k] = saved[k]
            self.items.append(merged)

    # ----- интерфейс -----
    def bg_at(self, y):
        return lerp(BG_TOP, BG_BOT, y / H)

    def card(self, x1, y1, x2, y2, r=18, tag=None):
        cv = self.cv
        kw = {"tags": tag} if tag else {}
        base = self.bg_at((y1 + y2) / 2)
        for i in range(10, 0, -1):
            sp = i * 1.3
            round_rect(cv, x1 - sp, y1 - sp + 5, x2 + sp, y2 + sp + 5, r + sp,
                       fill=lerp(base, "#000000", 0.035 * (11 - i)), outline="", **kw)
        round_rect(cv, x1, y1, x2, y2, r, fill=CARD, outline=BORDER, **kw)
        if self.xmas:
            self.snow_cap(x1, y1, x2, r, kw)

    def snow_cap(self, x1, y1, x2, r, kw):
        """Сугробы вдоль верхнего края карточки (новогодний режим)."""
        cv = self.cv
        rnd = random.Random(int(x1) * 7919 + int(y1) * 104729)
        snow = "#f4f9ff"
        cv.create_line(x1 + r, y1 + 1, x2 - r, y1 + 1, fill=snow, width=4, capstyle="round", **kw)
        x = x1 + r * 0.9
        while x < x2 - r:
            rad = rnd.uniform(4.5, 9)
            cv.create_oval(x - rad, y1 - rad * 0.55, x + rad, y1 + rad * 0.9, fill=snow, outline="", **kw)
            x += rnd.uniform(rad * 1.2, rad * 2.2)

    def label(self, x, y, text, **kw):
        kw.setdefault("fill", MUTED)
        kw.setdefault("font", F(11, True))
        kw.setdefault("anchor", "w")
        return self.cv.create_text(x, y, text=text, **kw)

    def put(self, widget, x, y, anchor="nw", tags=None):
        kw = {"tags": tags} if tags else {}
        return self.cv.create_window(x, y, window=widget, anchor=anchor, **kw)

    def build_ui(self):
        cv = self.cv = tk.Canvas(self.root, width=W, height=H, highlightthickness=0, bd=0, bg=BG_BOT)
        cv.pack()
        for y in range(H):
            cv.create_line(0, y, W, y, fill=self.bg_at(y))

        # шапка
        try:
            self.logo = tk.PhotoImage(data=ICON_48_XMAS if self.xmas else ICON_48)
            cv.create_image(24, 14, anchor="nw", image=self.logo)
        except tk.TclError:
            rounded_gradient(cv, 24, 16, 44, 44, 13, ACC1, ACC2, "logo", horizontal=False)
        cv.create_text(84, 28, anchor="w", text="ReaperSight", fill=TEXT, font=F(24, True))
        cv.create_text(84, 52, anchor="w", text="Прицел для любых шутеров", fill=MUTED, font=F(12))
        cv.create_text(W - 24 - 46 - 12, 38, anchor="e", text="Показывать прицел", fill=MUTED, font=F(12))
        self.master_toggle = Toggle(cv, self.master_on, self.on_master, bg=BG_TOP)
        self.put(self.master_toggle, W - 24 - 46, 25)
        self.put(IconButton(cv, "gear", 38, self.open_settings, bg=self.bg_at(39)), 614, 20)

        # левая карточка: список
        self.card(24, 84, 332, H - 24)
        self.label(44, 108, "ПРИЦЕЛЫ")
        self.put(SearchBox(cv, self.query, 276, 38), 40, 124)
        self.list = ScrollList(cv, 276, H - 24 - 16 - 176 - 56)
        self.put(self.list, 40, 176)
        self.build_rows()
        by = H - 24 - 16 - 40
        self.put(Button(cv, "Редактор", self.open_editor, 133, 40, "primary"), 40, by)
        self.put(Button(cv, "PNG…", self.import_png, 133, 40, "ghost"), 40 + 143, by)

        # предпросмотр
        self.card(PV_X, PV_Y, PV_X + PV_W, PV_Y + PV_H)
        rounded_gradient(cv, PV_X + 1, PV_Y + 1, PV_W - 2, PV_H - 2, 17, PREV1, PREV2, "pvbg", horizontal=False)
        gcol = lerp(PREV2, "#ffffff", 0.05)
        cx, cy = PV_X + PV_W / 2, PV_Y + PV_H / 2 + 8
        cv.create_line(PV_X + 30, cy, PV_X + PV_W - 30, cy, fill=gcol)
        cv.create_line(cx, PV_Y + 40, cx, PV_Y + PV_H - 14, fill=gcol)
        self.pv_name = cv.create_text(PV_X + 22, PV_Y + 24, anchor="w", text="", fill=TEXT, font=F(16, True))
        self.pv_zoom = cv.create_text(PV_X + PV_W - 22, PV_Y + 24, anchor="e", text="", fill=MUTED, font=F(12))

        # настройка
        self.card(PV_X, ST_Y, PV_X + PV_W, ST_Y + ST_H)
        self.label(PV_X + 20, ST_Y + 22, "НАСТРОЙКА")
        params_mark = set(cv.find_all())
        self.sliders, self.value_labels = {}, {}
        for i, (key, text, lo, hi) in enumerate((("size", "Длина", 1, 40), ("gap", "Зазор", 0, 30),
                                                 ("thickness", "Толщина", 1, 10))):
            y = ST_Y + 44 + i * 46
            self.label(PV_X + 20, y + 8, text, fill=TEXT, font=F(13))
            self.value_labels[key] = self.label(PV_X + PV_W - 20, y + 8, "", anchor="e", fill=MUTED, font=F(13))
            sl = Slider(cv, lo, hi, self.current[key], lambda v, k=key: self.on_tweak(k, v), PV_W - 40)
            self.put(sl, PV_X + 20, y + 16)
            self.sliders[key] = sl

        self.label(PV_X + 20, ST_Y + 192, "Цвет", fill=TEXT, font=F(13))
        self.swatches = []
        for i, col in enumerate(SWATCHES):
            sw = Swatch(cv, col, self.set_color)
            self.put(sw, PV_X + 80 + i * 34, ST_Y + 177)
            self.swatches.append(sw)
        plus = tk.Canvas(cv, width=30, height=30, bg=CARD, highlightthickness=0, bd=0, cursor="hand2")
        plus.create_oval(5, 5, 25, 25, outline=MUTED, width=2)
        plus.create_text(15, 14, text="+", fill=MUTED, font=F(16, True))
        plus.bind("<Button-1>", lambda e: self.pick_custom_color())
        self.put(plus, PV_X + 80 + len(SWATCHES) * 34, ST_Y + 177)

        self._outline_shift = 0
        mark = set(cv.find_all())
        self.label(PV_X + 20, ST_Y + 226, "Точка", fill=TEXT, font=F(13))
        self.dot_toggle = Toggle(cv, bool(self.current.get("dot")), self.on_dot)
        self.put(self.dot_toggle, PV_X + 80, ST_Y + 213)
        for item in set(cv.find_all()) - mark:
            cv.addtag_withtag("dot_ctl", item)
        mark = set(cv.find_all())
        self.label(PV_X + 200, ST_Y + 226, "Обводка", fill=TEXT, font=F(13))
        self.outline_toggle = Toggle(cv, bool(self.current.get("outline")), self.on_outline)
        self.put(self.outline_toggle, PV_X + 280, ST_Y + 213)
        for item in set(cv.find_all()) - mark:
            cv.addtag_withtag("outline_ctl", item)

        for item in set(cv.find_all()) - params_mark:
            cv.addtag_withtag("params", item)
        mid_x = PV_X + PV_W / 2
        cv.create_text(mid_x, ST_Y + 105, text="Для PNG и нарисованных прицелов\nползунки ниже не применяются.",
                       fill=MUTED, font=F(14), justify="center", tags="noparams")
        self.put(Button(cv, "Открыть в редакторе", self.open_editor, 220, 40, "primary"), mid_x - 110,
                 ST_Y + 160, tags="noparams")
        cv.itemconfigure("noparams", state="hidden")

        # скрытие по кнопке
        self.card(PV_X, HK_Y, PV_X + PV_W, HK_Y + HK_H)
        self.label(PV_X + 20, HK_Y + 20, "СКРЫТИЕ ПО КНОПКЕ")
        self.label(PV_X + 20, HK_Y + 56, "Скрывать при удержании", fill=TEXT, font=F(13))
        self.put(Toggle(cv, self.settings["hold_enabled"], self.on_hold_toggle), PV_X + 214, HK_Y + 43)
        self.label(PV_X + 290, HK_Y + 56, "Кнопка", fill=TEXT, font=F(13))
        self.key_btn = Button(cv, self.key_label(self.settings.get("hotkey")), self.start_binding, 120, 34, "ghost")
        self.key_buttons = {"hold": [self.key_btn]}
        self.put(self.key_btn, PV_X + PV_W - 20 - 120, HK_Y + 39)

        # действия
        bw = (PV_W - 20) // 3
        self.put(Button(cv, "Сбросить", self.reset_selected, bw, 44, "ghost", bg=self.bg_at(AC_Y + 22)), PV_X, AC_Y)
        self.put(Button(cv, "Как новый", self.save_new, bw, 44, "primary", bg=self.bg_at(AC_Y + 22)),
                 PV_X + bw + 10, AC_Y)
        self.put(Button(cv, "Удалить", self.delete_selected, bw, 44, "ghost", bg=self.bg_at(AC_Y + 22)),
                 PV_X + 2 * (bw + 10), AC_Y)

        self.toast_bg = self.bg_at(H - 16)
        self.toast_id = cv.create_text(PV_X + PV_W / 2, H - 16, text="", fill=self.toast_bg, font=F(13))
        if self.xmas:
            self.draw_garland()

    def build_rows(self):
        for w in self.list.inner.winfo_children():
            w.destroy()
        self.row_widgets = {}
        q = self.query.get().strip().lower()
        for i, ch in enumerate(self.items):
            if q and q not in ch["name"].lower():
                continue
            row = Row(self.list.inner, ch, 272, 58, lambda idx=i: self.select(idx))
            row.pack(pady=3)
            row.set_selected(i == self.selected, animate=False)
            self.row_widgets[i] = row

    def draw_preview(self, mult=1.0):
        cv = self.cv
        cv.delete("pvch")
        _o, _f, ext = crosshair_rects(self.current)
        base = min(12.0, 46.0 / ext)   # вместе с анимацией не выходит за рамки карточки
        if base >= 1:
            base = int(base)
        draw_crosshair(cv, self.current, PV_X + PV_W / 2, PV_Y + PV_H / 2 + 8, base * mult, "pvch")
        cv.itemconfigure(self.pv_name, text=self.current["name"])
        cv.itemconfigure(self.pv_zoom, text=f"увеличение ×{base:.1f}" if base < 1 else f"увеличение ×{base}")

    # ----- логика -----
    def select(self, i, animate=True):
        self.selected = i
        self.current = dict(self.items[i])
        for key, value in (("size", 10), ("gap", 4), ("thickness", 2), ("outline", 0), ("dot", False),
                           ("color", SWATCHES[0])):
            self.current.setdefault(key, value)
        for key, sl in self.sliders.items():
            sl.set(self.current[key])
            self.cv.itemconfigure(self.value_labels[key], text=str(self.current[key]))
        for idx, row in self.row_widgets.items():
            row.set_selected(idx == i, animate=animate)
        for sw in self.swatches:
            sw.set_selected(sw.color.lower() == self.current["color"].lower())
        self.dot_toggle.value = bool(self.current["dot"])
        self.dot_toggle.pos = 1.0 if self.dot_toggle.value else 0.0
        self.dot_toggle.draw()
        self.outline_toggle.value = bool(self.current["outline"])
        self.outline_toggle.pos = 1.0 if self.outline_toggle.value else 0.0
        self.outline_toggle.draw()
        self.overlay.draw(self.current)
        if animate:
            tween(self.cv, "pop", 0.78, 1.0, 320, lambda m: self.draw_preview(m), ease_back)
        else:
            self.draw_preview()
        self.update_params_mode()
        self.settings["selected"] = self.current["name"]
        save_settings(self.settings)

    def refresh(self):
        self.overlay.draw(self.current)
        self.draw_preview()
        self.store_tweak()

    def store_tweak(self):
        """Запоминаем настройки текущего прицела: они сохранятся при смене прицела и после перезапуска."""
        name = self.current["name"]
        saved = {k: self.current[k] for k in TWEAK_KEYS if k in self.current}
        self.settings["tweaks"][name] = saved
        self.items[self.selected].update(saved)
        row = self.row_widgets.get(self.selected)
        if row is not None:
            row.refresh()
        if getattr(self, "_save_job", None):
            self.root.after_cancel(self._save_job)
        self._save_job = self.root.after(350, lambda: save_settings(self.settings))

    def on_tweak(self, key, value):
        self.current[key] = value
        self.cv.itemconfigure(self.value_labels[key], text=str(value))
        self.refresh()

    def on_dot(self, value):
        self.current["dot"] = value
        self.refresh()

    def on_outline(self, value):
        self.current["outline"] = 1 if value else 0
        self.refresh()

    def set_color(self, color):
        if color.lower() == TRANSPARENT:
            color = "#020202"
        self.current["color"] = color
        for sw in self.swatches:
            sw.set_selected(sw.color.lower() == color.lower())
        self.refresh()

    def pick_custom_color(self):
        _rgb, hex_color = colorchooser.askcolor(color=self.current["color"], parent=self.root)
        if hex_color:
            self.set_color(hex_color)

    def set_master(self, value):
        self.master_on = value
        t = self.master_toggle
        t.value = value
        tween(t, "p", t.pos, 1.0 if value else 0.0, 190, t._set)

    def on_master(self, value):
        self.master_on = value

    def on_hold_toggle(self, value):
        self.settings["hold_enabled"] = value
        save_settings(self.settings)

    # ----- кнопка скрытия -----
    def key_label(self, vk):
        return vk_name(vk) if vk else "Не задано"

    def get_key(self, action):
        return self.settings.get("hotkey") if action == "hold" else self.settings["keys"].get(action)

    def set_key(self, action, vk):
        if action == "hold":
            self.settings["hotkey"] = vk
        elif vk is None:
            self.settings["keys"].pop(action, None)
        else:
            self.settings["keys"][action] = vk
        self.key_prev[action] = True   # пока кнопка ещё зажата, действие не срабатывает
        save_settings(self.settings)
        self.refresh_key_buttons(action)

    def clear_key(self, action):
        self.set_key(action, None)
        self.toast("Назначение сброшено")

    def refresh_key_buttons(self, action):
        text = self.key_label(self.get_key(action))
        for group in (self.key_buttons.get(action, []), [self.tab_key_btns[action]] if action in self.tab_key_btns else []):
            for b in group:
                try:
                    b.set_text(text)
                except tk.TclError:
                    pass

    def key_owner(self, vk, exclude):
        for action, title in HOTKEY_ACTIONS:
            if action != exclude and self.get_key(action) == vk:
                return title
        return None

    def start_binding(self, action="hold", btn=None):
        if self.binding:
            return
        if not IS_WIN:
            self.toast("Горячие клавиши работают только в Windows")
            return
        self.binding, self.binding_action = True, action
        self.binding_btn = btn or self.key_btn
        self.bind_since = time.time()
        self.binding_btn.set_text("Нажми кнопку…")

    def poll_binding(self):
        if time.time() - self.bind_since < 0.25:
            return
        for vk in range(2, 255):
            if vk == 0x03 or not key_down(vk):
                continue
            self.binding = False
            action = self.binding_action
            if vk == 0x1B:   # Esc = отмена
                self.refresh_key_buttons(action)
                return
            owner = self.key_owner(vk, action)
            if owner:
                self.refresh_key_buttons(action)
                self.toast(f"Эта кнопка уже занята: «{owner}»")
            else:
                self.set_key(action, vk)
                self.toast(f"Назначена кнопка: {vk_name(vk)}")
            return

    def check_hotkeys(self):
        for action, _title in HOTKEY_ACTIONS[1:]:
            vk = self.settings["keys"].get(action)
            if not vk:
                continue
            down = key_down(vk)
            was = self.key_prev.get(action, False)
            self.key_prev[action] = down
            if down and not was:
                self.run_action(action)

    def run_action(self, action):
        if action == "toggle":
            self.set_master(not self.master_on)
        elif action == "window":
            self.toggle_window()
        elif self.modal_open:
            return
        elif action in ("next", "prev"):
            self.select((self.selected + (1 if action == "next" else -1)) % len(self.items))
        elif action in ("size_up", "size_down") and self.current.get("type") != "image":
            value = clamp(self.current["size"] + (1 if action == "size_up" else -1), 1, 40)
            self.sliders["size"].set(value)
            self.on_tweak("size", value)

    def toggle_window(self):
        if self.root.state() in ("withdrawn", "iconic"):
            self.show_window()
        elif TRAY_OK:
            self.hide_to_tray()
        else:
            self.root.iconify()

    def poll(self):
        while True:
            try:
                cmd = self.tray_q.get_nowait()
            except queue.Empty:
                break
            if cmd == "show":
                self.show_window()
            elif cmd == "toggle":
                self.set_master(not self.master_on)
            elif cmd == "quit":
                self.quit_app()
                return
        if self.binding:
            self.poll_binding()
        else:
            hold_vk = self.settings.get("hotkey")
            pressed = bool(self.settings["hold_enabled"] and hold_vk and key_down(hold_vk))
            want = self.master_on and not pressed
            if want != self.overlay_visible:
                self.overlay.set_visible(want)
                self.overlay_visible = want
            self.check_hotkeys()
        self.root.after(10, self.poll)

    # ----- база -----
    def ask_name(self, default=""):
        dlg = tk.Toplevel(self.root)
        dlg.title("Новый прицел")
        dlg.configure(bg=BG_BOT)
        dlg.geometry(f"360x190+{self.root.winfo_x() + 260}+{self.root.winfo_y() + 220}")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        dark_title_bar(dlg)
        result = {"v": None}
        tk.Label(dlg, text="Название прицела", bg=BG_BOT, fg=TEXT, font=F(15, True)).pack(
            anchor="w", padx=24, pady=(24, 10))
        entry = tk.Entry(dlg, bg=CARD_HI, fg=TEXT, insertbackground=TEXT, relief="flat", font=F(14),
                         highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACC1)
        entry.pack(fill="x", padx=24, ipady=8)
        entry.insert(0, default)
        entry.select_range(0, "end")
        entry.focus_set()

        def ok(_e=None):
            result["v"] = entry.get().strip() or None
            dlg.destroy()

        row = tk.Frame(dlg, bg=BG_BOT)
        row.pack(fill="x", padx=24, pady=20)
        Button(row, "Отмена", dlg.destroy, 150, 38, "ghost", bg=BG_BOT).pack(side="left")
        Button(row, "Сохранить", ok, 150, 38, "primary", bg=BG_BOT).pack(side="right")
        entry.bind("<Return>", ok)
        entry.bind("<Escape>", lambda e: dlg.destroy())
        self.root.wait_window(dlg)
        return result["v"]

    def user_index(self):
        return self.selected - len(PRESETS)

    # ----- свои прицелы: общие помощники -----
    def unique_name(self, name):
        taken, base, n = {i["name"] for i in self.items}, name, 2
        while name in taken:
            name, n = f"{base} ({n})", n + 1
        return name

    def copy_image(self, fn):
        new = new_file_name()
        shutil.copyfile(crosshair_path(fn), crosshair_path(new))
        return new

    def add_user_item(self, item):
        self.user.append(item)
        save_user_items(self.user)
        self.rebuild_items()
        self.query.set("")
        self.selected = len(self.items) - 1
        self.build_rows()
        self.select(self.selected)

    def after_custom_changed(self):
        self.overlay.draw(self.current)
        row = self.row_widgets.get(self.selected)
        if row is not None:
            row.refresh()
        self.draw_preview()

    # ----- пиксельный редактор -----
    def grid_from_current(self):
        ch = self.current
        if ch["type"] == "image":
            photo = load_photo(ch["file"])
            if photo is None:
                self.toast("Не удалось открыть картинку этого прицела")
                return None
            w, h = photo.width(), photo.height()
            if max(w, h) > EDITOR_SIZES[-1]:
                self.toast(f"Для редактора картинка слишком большая ({w}×{h}, максимум 64×64)")
                return None
            n = next(s for s in EDITOR_SIZES if s >= max(w, h))
            grid = [[None] * n for _ in range(n)]
            ox, oy = (n - w) // 2, (n - h) // 2
            for y in range(h):
                for x in range(w):
                    if not photo.transparency_get(x, y):
                        px = photo.get(x, y)
                        r, g, b = (int(v) for v in (px.split() if isinstance(px, str) else px))
                        grid[oy + y][ox + x] = "#%02x%02x%02x" % (r, g, b)
            return grid, n
        outline, fills, ext = crosshair_rects(ch)
        n = next((s for s in EDITOR_SIZES if s >= 2 * ext + 2), EDITOR_SIZES[-1])
        grid, c0 = [[None] * n for _ in range(n)], n // 2
        for rects, color in ((outline, "#000000"), (fills, ch["color"])):
            for x1, y1, x2, y2 in rects:
                for y in range(y1, y2):
                    for x in range(x1, x2):
                        if 0 <= x + c0 < n and 0 <= y + c0 < n:
                            grid[y + c0][x + c0] = color
        return grid, n

    def open_editor(self):
        if self.modal_open:
            return
        data = self.grid_from_current()
        if data is None:
            return
        grid, n = data
        self.open_modal(lambda x0, y0, tg, widget: self.build_editor(x0, y0, tg, widget, grid, n), 800, 620)

    def build_editor(self, x0, y0, tg, widget, grid, n):
        cv = self.cv
        ed = self.editor = PixelEditor(self, cv, grid, n)
        ed.color = self.current.get("color", SWATCHES[0])
        self.label(x0 + 28, y0 + 40, "Редактор прицела", fill=TEXT, font=F(22, True), tags=tg)
        cv.create_text(x0 + 28, y0 + 68, anchor="w", fill=MUTED, font=F(12), tags=tg,
                       text="ЛКМ рисует, ПКМ стирает. Центр сетки совпадает с центром экрана.")
        widget(IconButton(cv, "close", 34, self.close_settings, bg=CARD), x0 + 800 - 28 - 34, y0 + 22)
        widget(ed.canvas, x0 + 28, y0 + 90)
        rx = x0 + 488

        self.label(rx, y0 + 94, "ИНСТРУМЕНТ", tags=tg)
        self.tool_btns = {}
        for i, (key, text) in enumerate((("brush", "Кисть"), ("eraser", "Ластик"), ("fill", "Заливка"))):
            b = Button(cv, text, lambda: None, 89, 34, "ghost")
            b.command = lambda k=key: self.editor_tool(k)
            widget(b, rx + i * 97, y0 + 110)
            self.tool_btns[key] = b
        self.tool_btns["brush"].set_active(True)

        self.label(rx, y0 + 164, "ЗЕРКАЛО", tags=tg)
        for i, (text, axis) in enumerate((("Горизонтальное", "x"), ("Вертикальное", "y"))):
            b = Button(cv, text, lambda: None, 138, 34, "ghost")
            b.command = lambda a=axis, bb=b: self.editor_mirror(a, bb)
            widget(b, rx + i * 146, y0 + 180)

        self.label(rx, y0 + 234, "ЦВЕТ", tags=tg)
        self.ed_swatches = []
        for i, col in enumerate(SWATCHES):
            sw = Swatch(cv, col, self.editor_set_color)
            widget(sw, rx + i * 35, y0 + 250)
            sw.set_selected(col.lower() == ed.color.lower())
            self.ed_swatches.append(sw)
        plus = tk.Canvas(cv, width=30, height=30, bg=CARD, highlightthickness=0, bd=0, cursor="hand2")
        plus.create_oval(5, 5, 25, 25, outline=MUTED, width=2)
        plus.create_text(15, 14, text="+", fill=MUTED, font=F(16, True))
        plus.bind("<Button-1>", lambda e: self.editor_pick_color())
        widget(plus, rx + len(SWATCHES) * 35, y0 + 250)

        self.label(rx, y0 + 298, "РАЗМЕР СЕТКИ", tags=tg)
        self.size_btns = {}
        for i, size in enumerate(EDITOR_SIZES):
            b = Button(cv, str(size), lambda: None, 50, 32, "ghost")
            b.command = lambda sz=size: self.editor_resize(sz)
            widget(b, rx + i * 58, y0 + 314)
            self.size_btns[size] = b
        self.editor_sync_size()

        undo = Button(cv, "Отменить", ed.do_undo, 138, 36, "ghost")
        widget(undo, rx, y0 + 362)
        widget(Button(cv, "Очистить", ed.clear, 138, 36, "ghost"), rx + 146, y0 + 362)

        self.label(rx, y0 + 424, "РЕАЛЬНЫЙ РАЗМЕР", tags=tg)
        pc = tk.Canvas(cv, width=284, height=96, bg=PREV1, highlightthickness=0, bd=0)
        ed.prev_cv, ed.prev_item = pc, pc.create_image(142, 48, image=ed.pimg)
        widget(pc, rx, y0 + 440)

        by = y0 + 620 - 32 - 44
        widget(Button(cv, "Отмена", self.close_settings, 160, 44, "ghost"), x0 + 28, by)
        widget(Button(cv, "Как новый", lambda: self.editor_save(True), 200, 44, "ghost"), x0 + 28 + 172, by)
        widget(Button(cv, "Сохранить", lambda: self.editor_save(False), 360, 44, "primary"), x0 + 412, by)

    def editor_tool(self, key):
        self.editor.tool = key
        for k, b in self.tool_btns.items():
            b.set_active(k == key)

    def editor_mirror(self, axis, btn):
        ed = self.editor
        if axis == "x":
            ed.mirror_x = not ed.mirror_x
            btn.set_active(ed.mirror_x)
        else:
            ed.mirror_y = not ed.mirror_y
            btn.set_active(ed.mirror_y)

    def editor_set_color(self, color):
        ed = self.editor
        ed.color = color
        if ed.tool == "eraser":
            self.editor_tool("brush")
        for sw in self.ed_swatches:
            sw.set_selected(sw.color.lower() == color.lower())

    def editor_pick_color(self):
        _rgb, hex_color = colorchooser.askcolor(color=self.editor.color, parent=self.root)
        if hex_color:
            self.editor_set_color(hex_color)

    def editor_resize(self, size):
        self.editor.resize(size)
        self.editor_sync_size()

    def editor_sync_size(self):
        for size, b in self.size_btns.items():
            b.set_active(size == self.editor.n)

    def editor_save(self, as_new):
        ed = self.editor
        if ed.is_empty():
            self.toast("Нарисуй хотя бы один пиксель")
            return
        cur = self.current
        if not as_new and cur.get("type") == "image" and not cur.get("builtin"):
            fn = cur["file"]
            write_png(crosshair_path(fn), ed.n, ed.n, ed.rgba_rows())
            drop_photo_cache(fn)
            self._after_modal = self.after_custom_changed
            self.close_settings()
            self.toast("Прицел сохранён")
            return
        default = cur["name"] if not cur.get("builtin") else cur["name"] + " (копия)"
        name = self.ask_name(default)
        if not name:
            return
        fn = new_file_name()
        write_png(crosshair_path(fn), ed.n, ed.n, ed.rgba_rows())
        item = {"name": self.unique_name(name), "sub": "Нарисован", "type": "image", "file": fn}
        self._after_modal = lambda: self.add_user_item(item)
        self.close_settings()
        self.toast("Добавлено в базу")

    # ----- импорт PNG -----
    def import_png(self):
        if self.modal_open:
            return
        if not PIL_OK:
            self.toast("Для импорта PNG нужен Pillow (в установленной версии он уже есть)")
            return
        path = filedialog.askopenfilename(parent=self.root, title="Выбери PNG-картинку",
                                          filetypes=[("PNG", "*.png"), ("Все файлы", "*.*")])
        if not path:
            return
        try:
            im = _PILImage.open(path).convert("RGBA")
        except Exception:
            self.toast("Не удалось открыть файл как картинку")
            return
        self.open_modal(lambda x0, y0, tg, widget: self.build_import(x0, y0, tg, widget, path, im), 480, 600)

    def build_import(self, x0, y0, tg, widget, path, im):
        cv = self.cv
        CW, CH = 480, 600
        w, h = im.size
        st = {"side": max(8, min(max(w, h), 64)), "pixel": False, "result": None, "photo": None}
        self.label(x0 + 28, y0 + 40, "Импорт PNG", fill=TEXT, font=F(22, True), tags=tg)
        widget(IconButton(cv, "close", 34, self.close_settings, bg=CARD), x0 + CW - 28 - 34, y0 + 22)
        cv.create_text(x0 + 28, y0 + 84, anchor="w", fill=MUTED, font=F(12), tags=tg,
                       text=f"{os.path.basename(path)}  ({w}×{h})")
        pv = tk.Canvas(cv, width=424, height=230, bg=PREV1, highlightthickness=0, bd=0)
        widget(pv, x0 + 28, y0 + 104)
        self.label(x0 + 28, y0 + 362, "Размер, px", fill=TEXT, font=F(13), tags=tg)
        size_lbl = cv.create_text(x0 + CW - 28, y0 + 362, anchor="e", text="", fill=MUTED, font=F(13), tags=tg)

        def render():
            res = st["result"] = process_png(im, st["side"], st["pixel"])
            pw, ph = res.size
            z = max(1, min(220 // ph, 414 // pw))
            shown = res.resize((pw * z, ph * z), _PILImage.NEAREST) if z > 1 else res
            st["photo"] = photo_from_pil(shown)
            pv.delete("all")
            pv.create_line(0, 115, 424, 115, fill=lerp(PREV1, ACC2, 0.35))
            pv.create_line(212, 0, 212, 230, fill=lerp(PREV1, ACC2, 0.35))
            pv.create_image(212, 115, image=st["photo"])
            cv.itemconfigure(size_lbl, text=f"{pw}×{ph} px")

        def on_size(v):
            st["side"] = v
            render()

        def on_pixel(v):
            st["pixel"] = v
            render()

        widget(Slider(cv, 8, 200, st["side"], on_size, 424), x0 + 28, y0 + 374)
        self.label(x0 + 28, y0 + 428, "Пиксельный стиль (без сглаживания)", fill=TEXT, font=F(13), tags=tg)
        widget(Toggle(cv, False, on_pixel), x0 + CW - 28 - 46, y0 + 415)
        self.label(x0 + 28, y0 + 462, "Название", fill=TEXT, font=F(13), tags=tg)
        ent = tk.Entry(cv, bg=CARD_HI, fg=TEXT, insertbackground=TEXT, relief="flat", font=F(14),
                       highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACC1)
        ent.insert(0, os.path.splitext(os.path.basename(path))[0][:28])
        item_id = widget(ent, x0 + 28, y0 + 480)
        cv.itemconfigure(item_id, width=424, height=34)

        def do_add():
            name = ent.get().strip() or "PNG-прицел"
            fn = new_file_name()
            st["result"].save(crosshair_path(fn), "PNG")
            item = {"name": self.unique_name(name), "sub": "PNG", "type": "image", "file": fn}
            self._after_modal = lambda: self.add_user_item(item)
            self.close_settings()
            self.toast("PNG-прицел добавлен")

        by = y0 + CH - 32 - 44
        widget(Button(cv, "Отмена", self.close_settings, 180, 44, "ghost"), x0 + 28, by)
        widget(Button(cv, "Добавить", do_add, 232, 44, "primary"), x0 + 28 + 192, by)
        render()

    def reset_selected(self):
        name = self.current["name"]
        tweaks = self.settings["tweaks"]
        if name not in tweaks:
            self.toast("Прицел уже в исходном состоянии")
            return
        del tweaks[name]
        save_settings(self.settings)
        self.rebuild_items()
        self.build_rows()
        self.select(self.selected)
        self.toast("Сброшено к исходным настройкам")

    def save_new(self):
        name = self.ask_name()
        if not name:
            return
        item = {k: v for k, v in self.current.items() if k not in ("pro", "builtin")}
        taken, base_name, n = {i["name"] for i in self.items}, name, 2
        while name in taken:
            name, n = f"{base_name} ({n})", n + 1
        item["name"], item["sub"] = name, "Мой прицел"
        if item.get("type") == "image":
            item["file"] = self.copy_image(item["file"])
        self.user.append(item)
        save_user_items(self.user)
        self.rebuild_items()
        self.query.set("")
        self.selected = len(self.items) - 1
        self.build_rows()
        self.select(self.selected)
        self.toast("Добавлено в базу")

    def delete_selected(self):
        if self.current.get("builtin"):
            self.toast("Встроенные прицелы удалить нельзя")
            return
        self.settings["tweaks"].pop(self.current["name"], None)
        removed = self.user.pop(self.user_index())
        if removed.get("type") == "image":
            drop_photo_cache(removed["file"])
            try:
                os.remove(crosshair_path(removed["file"]))
            except OSError:
                pass
        save_user_items(self.user)
        self.rebuild_items()
        self.selected = max(0, self.selected - 1)
        self.build_rows()
        self.select(self.selected)
        self.toast("Удалено")

    def toast(self, text):
        self.cv.itemconfigure(self.toast_id, text=text)
        self.cv.tag_raise(self.toast_id)
        tween(self.cv, "toast", self.toast_a, 1.0, 220, self._set_toast)
        if self._toast_job:
            self.root.after_cancel(self._toast_job)
        self._toast_job = self.root.after(
            2800, lambda: tween(self.cv, "toast", self.toast_a, 0.0, 500, self._set_toast))

    def _set_toast(self, a):
        self.toast_a = a
        self.cv.itemconfigure(self.toast_id, fill=lerp(self.toast_bg, TEXT, a))

    # ----- тема, снег, гирлянда -----
    def apply_window_icon(self):
        """Иконка окна и панели задач: в новогоднем режиме со шляпой."""
        try:
            self.icon = tk.PhotoImage(data=ICON_64_XMAS if self.xmas else ICON_64)
            self.root.iconphoto(True, self.icon)
        except tk.TclError:
            pass

    def set_palette(self, xmas):
        globals().update(THEMES["xmas" if xmas else "default"])
        self.root.configure(bg=BG_BOT)

    def start_snow(self):
        if IS_WIN and self.snow is None and self.xmas:
            self.snow = Snow(self.root, W, H)

    def stop_snow(self):
        if self.snow is not None:
            self.snow.stop()
            self.snow = None

    def snow_show(self, visible):
        pass   # снег сам показывается, пока окно активно

    def draw_garland(self):
        cv = self.cv
        wire, n = lerp(BG_BOT, "#3c7a52", 0.9), 7
        seg = W / n
        pts = []
        for i in range(n * 12 + 1):
            x = i * seg / 12
            t = (x % seg) / seg
            pts += [x, 2 + 8 * math.sin(math.pi * t)]
        cv.create_line(*pts, fill=wire, width=2)
        cols = ["#ff4d4d", "#ffd24d", "#4dff88", "#4db8ff"]
        self.bulbs, k = [], 0
        for i in range(n):
            for frac in (0.25, 0.5, 0.75):
                x, y = i * seg + frac * seg, 2 + 8 * math.sin(math.pi * frac)
                if x < 80:
                    continue
                cv.create_line(x, y, x, y + 4, fill=wire, width=2)
                b = cv.create_oval(x - 3.5, y + 4, x + 3.5, y + 12, fill=cols[k % 4], outline="")
                self.bulbs.append((b, cols[k % 4]))
                k += 1
        self.blink_tick = 0
        self._blink(cv)

    def _blink(self, cv):
        if cv is not self.cv:
            return
        try:
            for k, (b, col) in enumerate(self.bulbs):
                cv.itemconfigure(b, fill=col if (self.blink_tick + k) % 2 == 0 else lerp(col, BG_TOP, 0.7))
            self.blink_tick += 1
            self.root.after(520, lambda: self._blink(cv))
        except tk.TclError:
            pass

    # ----- настройки: окно поверх размытого фона -----
    def make_blur_frames(self):
        if not (BLUR_OK and IS_WIN):
            return None
        try:
            self.root.update()
            x, y = self.root.winfo_rootx(), self.root.winfo_rooty()
            ox, oy = (self.root.winfo_screenwidth() - SIZE) // 2, (self.root.winfo_screenheight() - SIZE) // 2
            hide = (self.overlay_visible and x < ox + SIZE and ox < x + W and y < oy + SIZE and oy < y + H)
            if hide:   # прицел не должен попасть в размытый снимок
                self.overlay.set_visible(False)
                self.root.update()
            try:
                shot = ImageGrab.grab(bbox=(x, y, x + W, y + H), include_layered_windows=True, all_screens=True)
            finally:
                if hide:
                    self.overlay.set_visible(True)
            shot = shot.convert("RGB")
            if shot.size != (W, H):
                shot = shot.resize((W, H))
            blurred = shot.filter(ImageFilter.GaussianBlur(10))
            blurred = _PILImage.blend(blurred, _PILImage.new("RGB", (W, H), (0, 0, 0)), 0.42)
            return [ImageTk.PhotoImage(_PILImage.blend(shot, blurred, t / 6)) for t in range(1, 7)]
        except Exception:
            return None

    def _set_blur(self, i):
        try:
            self.cv.itemconfigure(self.blur_item, image=self.blur_frames[i])
        except (tk.TclError, TypeError, IndexError, AttributeError):
            pass

    def open_modal(self, builder, cw, ch, animate=True):
        if self.modal_open:
            return
        self.modal_open, self.modal_closing = True, False
        cv = self.cv
        frames = self.make_blur_frames()
        self.modal_hidden = []
        for i in cv.find_all():
            if cv.type(i) == "window":
                self.modal_hidden.append((i, cv.itemcget(i, "state")))
                cv.itemconfigure(i, state="hidden")
        self.blur_frames = frames
        if frames:
            self.blur_item = cv.create_image(0, 0, anchor="nw", image=frames[0 if animate else -1],
                                             tags=("modal", "modal_bg"))
            if animate:
                tween(cv, "blur", 0, len(frames) - 1, 260, lambda v: self._set_blur(int(round(v))))
        else:   # без Pillow: просто затемнение
            self.blur_item = cv.create_rectangle(0, 0, W, H, fill="#000000", stipple="gray50", outline="",
                                                 tags=("modal", "modal_bg"))
        cv.tag_bind("modal_bg", "<Button-1>", lambda e: self.close_settings())
        offset = 30 if animate else 0
        self.build_modal_card(builder, cw, ch, offset)
        if animate:
            self._mdy = float(offset)

            def slide(v):
                cv.move("modal_card", 0, v - self._mdy)
                self._mdy = v
            tween(cv, "mslide", float(offset), 0.0, 280, slide)

    def build_modal_card(self, builder, cw, ch, dy=0):
        x0, y0 = (W - cw) // 2, (H - ch) // 2 + dy
        tg = ("modal", "modal_card")
        self.modal_widgets = []
        self.card(x0, y0, x0 + cw, y0 + ch, r=22, tag=tg)

        def widget(w, x, y):
            self.modal_widgets.append(w)
            return self.put(w, x, y, tags=tg)

        builder(x0, y0, tg, widget)

    def open_settings(self, animate=True):
        self.open_modal(self.build_settings, 480, 596, animate)

    def build_settings(self, x0, y0, tg, widget):
        cv = self.cv
        CW, CH = 480, 596
        gt, kt = tg + ("tab_general",), tg + ("tab_keys",)

        def gw(w, x, y):
            cv.addtag_withtag("tab_general", widget(w, x, y))

        def kw(w, x, y):
            cv.addtag_withtag("tab_keys", widget(w, x, y))

        self.label(x0 + 28, y0 + 40, "Настройки", fill=TEXT, font=F(22, True), tags=tg)
        widget(IconButton(cv, "close", 34, self.close_settings, bg=CARD), x0 + CW - 28 - 34, y0 + 22)
        self.tab_btns = {}
        for i, (key, text) in enumerate((("general", "Общие"), ("keys", "Горячие клавиши"))):
            b = Button(cv, text, lambda: None, 206, 34, "ghost")
            b.command = lambda k=key: self.settings_tab(k)
            widget(b, x0 + 28 + i * 218, y0 + 68)
            self.tab_btns[key] = b

        # --- вкладка «Общие» ---
        self.label(x0 + 28, y0 + 126, "О ПРОГРАММЕ", tags=gt)
        logo = getattr(self, "logo", None)
        if logo is not None:
            cv.create_image(x0 + 28, y0 + 144, anchor="nw", image=logo, tags=gt)
        cv.create_text(x0 + 90, y0 + 160, anchor="w", text="ReaperSight", fill=TEXT, font=F(18, True), tags=gt)
        cv.create_text(x0 + 90, y0 + 184, anchor="w", text=f"Версия {APP_VERSION}", fill=MUTED, font=F(13), tags=gt)
        cv.create_text(x0 + 28, y0 + 216, anchor="nw", width=CW - 56, fill=TEXT, font=F(13), tags=gt,
                       text="Лёгкий оверлей-прицел для любых шутеров: готовые и свои прицелы, "
                            "скрытие по зажатой кнопке и сворачивание в трей.")
        self.label(x0 + 28, y0 + 301, "Папка с данными", fill=TEXT, font=F(13), tags=gt)
        gw(Button(cv, "Открыть", self.open_data_folder, 120, 34, "ghost"), x0 + CW - 28 - 120, y0 + 284)
        cv.create_text(x0 + 28, y0 + 330, anchor="nw", width=CW - 56, text=DATA_DIR, fill=MUTED, font=F(11), tags=gt)
        cv.create_text(x0 + 28, y0 + 372, anchor="nw", width=CW - 56, fill=MUTED, font=F(12), tags=gt,
                       text="Для работы поверх игры включи в ней режим «Окно без рамки». "
                            "Некоторые античиты могут запрещать оверлеи, учитывай правила игры.")
        cv.create_line(x0 + 28, y0 + 430, x0 + CW - 28, y0 + 430, fill=BORDER, tags=gt)
        cv.create_text(x0 + 28, y0 + 458, anchor="w", text="X-mas mode", fill=TEXT, font=F(15, True), tags=gt)
        cv.create_text(x0 + 28, y0 + 481, anchor="w", text="Снегопад и праздничные цвета", fill=MUTED,
                       font=F(12), tags=gt)
        gw(Toggle(cv, self.xmas, self.switch_xmas), x0 + CW - 28 - 46, y0 + 445)

        # --- вкладка «Горячие клавиши» ---
        cv.create_text(x0 + 28, y0 + 122, anchor="nw", width=CW - 56, fill=MUTED, font=F(12), tags=kt,
                       text="Нажми на кнопку справа, затем на нужную клавишу или кнопку мыши. "
                            "Esc отменяет выбор, крестик сбрасывает назначение.")
        self.tab_key_btns = {}
        for i, (action, title) in enumerate(HOTKEY_ACTIONS):
            y = y0 + 176 + i * 44
            cv.create_text(x0 + 28, y + 17, anchor="w", text=title, fill=TEXT, font=F(13), tags=kt)
            b = Button(cv, self.key_label(self.get_key(action)), lambda: None, 150, 34, "ghost")
            b.command = lambda a=action, bb=b: self.start_binding(a, bb)
            kw(b, x0 + CW - 28 - 34 - 8 - 150, y)
            self.tab_key_btns[action] = b
            kw(IconButton(cv, "close", 34, lambda a=action: self.clear_key(a), bg=CARD), x0 + CW - 28 - 34, y)

        widget(Button(cv, "Закрыть", self.close_settings, CW - 56, 44, "primary"), x0 + 28, y0 + CH - 32 - 44)
        self.settings_tab("general")

    def settings_tab(self, key):
        for k, b in self.tab_btns.items():
            b.set_active(k == key)
        self.cv.itemconfigure("tab_general", state="normal" if key == "general" else "hidden")
        self.cv.itemconfigure("tab_keys", state="normal" if key == "keys" else "hidden")

    def close_settings(self):
        if not self.modal_open or self.modal_closing:
            return
        self.modal_closing = True
        cv = self.cv
        n = len(self.blur_frames) if self.blur_frames else 0
        self._mdy = 0.0

        def step(v):
            cv.move("modal_card", 0, v - self._mdy)
            self._mdy = v
            if n:
                self._set_blur(max(0, int(round((n - 1) * (1 - v / 26.0)))))
        tween(cv, "mclose", 0.0, 26.0, 200, step)
        self.root.after(215, self._finish_close)

    def _finish_close(self):
        try:
            self.cv.delete("modal")
            for i, st in self.modal_hidden:
                self.cv.itemconfigure(i, state=st or "normal")
        except tk.TclError:
            pass
        for w in self.modal_widgets:
            try:
                w.destroy()
            except tk.TclError:
                pass
        self.modal_widgets, self.blur_frames, self.editor, self.tab_key_btns = [], None, None, {}
        self.modal_open = self.modal_closing = False
        self.update_params_mode()
        action, self._after_modal = self._after_modal, None
        if action:
            action()

    def update_params_mode(self):
        """Для PNG и нарисованных прицелов ползунки не нужны: показываем подсказку."""
        if self.modal_open:
            return
        try:
            kind = self.current.get("type")
            image = kind == "image"
            cv = self.cv
            cv.itemconfigure("params", state="hidden" if image else "normal")
            cv.itemconfigure("noparams", state="normal" if image else "hidden")
            if not image:   # кнопки, которые для этого прицела ничего не меняют, не показываем
                dot_ok, outline_ok = kind in ("cross", "tcross"), kind in ("cross", "tcross", "x")
                cv.itemconfigure("dot_ctl", state="normal" if dot_ok else "hidden")
                cv.itemconfigure("outline_ctl", state="normal" if outline_ok else "hidden")
                shift = 0 if dot_ok else -180   # без «Точки» «Обводка» встаёт на её место
                if shift != self._outline_shift:
                    cv.move("outline_ctl", shift - self._outline_shift, 0)
                    self._outline_shift = shift
        except tk.TclError:
            pass

    def open_data_folder(self):
        if IS_WIN:
            os.startfile(DATA_DIR)   # noqa: S606

    def switch_xmas(self, value):
        self.xmas = bool(value)
        self.settings["xmas"] = self.xmas
        save_settings(self.settings)
        self.root.after(320, self._reapply_theme)   # даём ползунку доехать

    def _reapply_theme(self):
        self.set_palette(self.xmas)
        self.apply_window_icon()
        self.modal_open = self.modal_closing = False
        self.blur_frames, self.modal_widgets = None, []
        try:
            self.cv.destroy()
        except tk.TclError:
            pass
        self.build_ui()
        self.select(self.selected, animate=False)
        if self.xmas:
            self.start_snow()
        else:
            self.stop_snow()
        self.root.update()
        self.open_settings(animate=False)

    # ----- трей -----
    def on_close(self):
        if TRAY_OK:
            self.hide_to_tray()
        else:
            self.quit_app()

    def hide_to_tray(self):
        if self.tray_icon is None:
            image = Image.open(io.BytesIO(base64.b64decode(ICON_64_XMAS if self.xmas else ICON_64)))
            put = self.tray_q.put
            menu = pystray.Menu(
                pystray.MenuItem("Открыть ReaperSight", lambda icon, item: put("show"), default=True),
                pystray.MenuItem("Показывать прицел", lambda icon, item: put("toggle"),
                                 checked=lambda item: self.master_on),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Выход", lambda icon, item: put("quit")))
            self.tray_icon = pystray.Icon("ReaperSight", image, "ReaperSight", menu)
            self.tray_icon.run_detached()
        self.root.withdraw()
        self.snow_show(False)
        if not self.settings.get("tray_hint_shown"):
            self.settings["tray_hint_shown"] = True
            save_settings(self.settings)
            icon = self.tray_icon
            self.root.after(700, lambda: icon.notify(
                "Прицел продолжает работать. Чтобы открыть окно, нажми на значок в трее.",
                "ReaperSight свёрнут в трей"))

    def stop_tray(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None

    def show_window(self):
        self.stop_tray()
        self.root.deiconify()
        self.snow_show(True)
        self.root.lift()
        self.root.focus_force()

    def quit_app(self):
        self.stop_tray()
        self.stop_snow()
        save_settings(self.settings)
        self.root.destroy()


if __name__ == "__main__":
    if IS_WIN:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)   # реальные пиксели, без размытия
        except Exception:
            pass
        try:
            # свой идентификатор приложения: на панели задач будет иконка ReaperSight, а не Python
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ReaperSight.App")
        except Exception:
            pass
    if IS_WIN:
        try:
            ctypes.windll.winmm.timeBeginPeriod(1)   # точный таймер: анимации идут плавнее
        except Exception:
            pass
    root = tk.Tk()
    App(root)
    root.mainloop()
    if IS_WIN:
        try:
            ctypes.windll.winmm.timeEndPeriod(1)
        except Exception:
            pass
