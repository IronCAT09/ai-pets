"""Окно поверх всех окон с персонажами на прозрачном фоне."""

import ctypes
import http.client
import json
import queue
import threading
import tkinter as tk
from ctypes import wintypes

from . import sprites

TRANSPARENT = "#ff00fe"
POLL_SECONDS = 2
FRAME_MS = 300
SPI_GETWORKAREA = 0x0030


def work_area():
    """Правый нижний угол рабочей области (без панели задач) основного монитора."""
    rect = wintypes.RECT()
    if not ctypes.windll.user32.SystemParametersInfoW(
        SPI_GETWORKAREA, 0, ctypes.byref(rect), 0
    ):
        raise ctypes.WinError()
    return rect.right, rect.bottom


class Overlay:
    def __init__(self, source, position_file, view_file):
        """source() возвращает список {name, color, working}; ошибка — нет связи."""
        self.source = source
        self.position_file = position_file
        self.view_file = view_file
        self.hidden = self.load_hidden()
        self.agents = []
        self.online = False
        self.updates = queue.Queue()
        self.stop = threading.Event()
        self.frame = 0

        self.root = tk.Tk()
        self.scale = max(2, round(self.root.winfo_fpixels("1i") / 96 * 3))
        self.slot = 22 * self.scale
        self.width = self.slot
        self.height = 30 * self.scale

        self.root.title("AI Pets")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", TRANSPARENT)
        self.root.geometry("{}x{}+{}+{}".format(self.width, self.height, *self.start_position()))

        self.canvas = tk.Canvas(
            self.root,
            width=self.width,
            height=self.height,
            bg=TRANSPARENT,
            highlightthickness=0,
        )
        self.canvas.pack()

        self.menu = tk.Menu(self.root, tearoff=False)
        self.canvas.bind("<Button-1>", self.drag_start)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.save_position)
        self.canvas.bind("<Button-3>", self.show_menu)

    def start_position(self):
        try:
            saved = json.loads(self.position_file.read_text(encoding="utf-8"))
            x, y = saved["right"] - self.width, saved["y"]
            # Сохранённая точка может оказаться на отключённом мониторе.
            left = self.root.winfo_vrootx()
            top = self.root.winfo_vrooty()
            if (
                left <= x <= left + self.root.winfo_vrootwidth() - self.width
                and top <= y <= top + self.root.winfo_vrootheight() - self.height
            ):
                return x, y
        except (OSError, ValueError, TypeError, KeyError):
            pass
        right, bottom = work_area()
        return right - self.width - 8, bottom - self.height

    def load_hidden(self):
        """Имена скрытых агентов; при испорченном файле показываем всех."""
        try:
            names = json.loads(self.view_file.read_text(encoding="utf-8"))["hidden"]
            return {name for name in names if isinstance(name, str)}
        except (OSError, ValueError, TypeError, KeyError):
            return set()

    def visible(self):
        return [a for a in self.agents if a["name"] not in self.hidden]

    def set_shown(self, name, shown):
        if shown:
            self.hidden.discard(name)
        else:
            self.hidden.add(name)
        try:
            data = {"hidden": sorted(self.hidden)}
            self.view_file.write_text(json.dumps(data), encoding="utf-8")
        except OSError:
            pass  # выбор действует до выхода
        self.resize()
        self.draw()

    def build_menu(self):
        self.menu.delete(0, "end")
        self.menu_vars = []  # без ссылок tkinter теряет состояние галочек
        for agent in self.agents:
            name = agent["name"]
            var = tk.BooleanVar(self.root, value=name not in self.hidden)
            self.menu_vars.append(var)
            self.menu.add_checkbutton(
                label=name,
                variable=var,
                command=lambda n=name, v=var: self.set_shown(n, v.get()),
            )
        if self.agents:
            self.menu.add_separator()
        self.menu.add_command(label="Выход", command=self.close)

    def show_menu(self, event):
        self.build_menu()
        self.menu.tk_popup(event.x_root, event.y_root)

    def drag_start(self, event):
        self.offset = event.x, event.y

    def drag(self, event):
        x = event.x_root - self.offset[0]
        y = event.y_root - self.offset[1]
        self.root.geometry(f"+{x}+{y}")

    def save_position(self, _event=None):
        # Правый край: ширина зависит от числа агентов.
        position = {"right": self.root.winfo_x() + self.width, "y": self.root.winfo_y()}
        try:
            self.position_file.write_text(json.dumps(position), encoding="utf-8")
        except OSError:
            pass  # положение — удобство, без него приложение работает

    def watch(self):
        """Фоновый поток: не трогает tkinter, результаты передаёт через очередь."""
        while not self.stop.is_set():
            try:
                self.updates.put(self.source())
            except (OSError, ValueError, http.client.HTTPException):
                self.updates.put(None)
            self.stop.wait(POLL_SECONDS)

    def update(self, agents):
        """None — связи нет: персонажи остаются, но спят."""
        self.online = agents is not None
        if agents is None:
            return
        self.agents = agents
        self.resize()

    def resize(self):
        width = self.slot * max(1, len(self.visible()))
        if width != self.width:
            # Иначе winfo_x вернёт положение до предыдущего изменения (или 0).
            self.root.update_idletasks()
            x = self.root.winfo_x() + self.width - width
            self.width = width
            self.canvas.configure(width=width)
            self.root.geometry(f"{width}x{self.height}+{x}+{self.root.winfo_y()}")

    def pixels(self, rows, left, top, color):
        s = self.scale
        for y, row in enumerate(rows):
            for x, key in enumerate(row):
                if key == ".":
                    continue
                fill = color if key == "b" else sprites.PALETTE[key]
                self.canvas.create_rectangle(
                    left + x * s,
                    top + y * s,
                    left + (x + 1) * s,
                    top + (y + 1) * s,
                    fill=fill,
                    width=0,
                )

    def label(self, x, y, text, color, size):
        font = ("Consolas", size, "bold")
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            self.canvas.create_text(
                x + dx * 2, y + dy * 2, text=text, fill=sprites.PALETTE["o"], font=font
            )
        self.canvas.create_text(x, y, text=text, fill=color, font=font)

    def draw(self):
        self.canvas.delete("all")
        s = self.scale
        text = "скрыто" if self.agents else "..."
        placeholder = [{"name": text, "color": "#5a566e", "working": False}]
        for index, agent in enumerate(self.visible() or placeholder):
            left = index * self.slot
            center = left + self.slot // 2
            working = self.online and agent["working"]
            color = agent["color"]
            if working:
                rows = sprites.WORK[self.frame % 2]
            else:
                rows = sprites.REST[(self.frame // 4) % 2]
                self.label(center + 6 * s, (9 - self.frame // 3 % 4) * s, "z", "#c9c4e0", 10)
            self.pixels(rows, left + 3 * s, 8 * s, color)
            # Полоска под персонажем: зелёная — работает, серая — отдыхает.
            self.canvas.create_rectangle(
                left + 3 * s,
                22 * s + 2,
                left + 19 * s,
                24 * s,
                fill="#5ee06a" if working else "#5a566e",
                outline=sprites.PALETTE["o"],
            )
            name = agent["name"] if self.online else "нет связи"
            self.label(center, 27 * s, name, "#ffffff", 9)

    def tick(self):
        while not self.updates.empty():
            self.update(self.updates.get_nowait())
        self.frame += 1
        # Панель задач и полноэкранные окна могут перекрыть оверлей.
        if self.frame % 10 == 0:
            self.root.attributes("-topmost", True)
        self.draw()
        self.root.after(FRAME_MS, self.tick)

    def close(self):
        self.stop.set()
        self.root.destroy()

    def run(self):
        threading.Thread(target=self.watch, daemon=True).start()
        self.tick()
        self.root.mainloop()
