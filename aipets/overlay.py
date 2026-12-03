"""Окно поверх всех окон с персонажами на прозрачном фоне."""

import ctypes
import http.client
import json
import queue
import threading
import tkinter as tk
from ctypes import wintypes

from . import fight, sprites, stats

# Почти чёрный: сглаженные края подписей дают тёмную кайму, а не розовую.
TRANSPARENT = "#010203"
POLL_SECONDS = 2
FRAME_MS = 300
SPI_GETWORKAREA = 0x0030
SCALES = (75, 100, 150, 200, 250)
SLOT_PIXELS = 36
HEIGHT_PIXELS = 35
COUNTER_PIXELS = 11  # добавка под счётчик и добычу
GROUND_TOP = 24
STONE, STONE_LIGHT, STONE_DARK = "#4a3f6b", "#6a5c93", "#332b4d"


def work_area():
    """Правый нижний угол рабочей области (без панели задач) основного монитора."""
    rect = wintypes.RECT()
    if not ctypes.windll.user32.SystemParametersInfoW(
        SPI_GETWORKAREA, 0, ctypes.byref(rect), 0
    ):
        raise ctypes.WinError()
    return rect.right, rect.bottom


class Overlay:
    def __init__(self, source, position_file, view_file, stats_file=None):
        """source() возвращает список {name, color, working}; ошибка — нет связи."""
        self.source = source
        self.position_file = position_file
        self.view_file = view_file
        self.load_view()
        self.agents = []
        self.online = False
        self.stats_file = stats_file or view_file.with_name("stats.json")
        self.wins = stats.load(self.stats_file)
        # имя -> кадров работы, то есть ход боя; после запуска — новый монстр
        self.progress = {name: n * fight.CYCLE for name, n in self.wins.items()}
        self.updates = queue.Queue()
        self.stop = threading.Event()
        self.frame = 0

        self.root = tk.Tk()
        self.base_scale = self.root.winfo_fpixels("1i") / 96 * 3
        self.apply_scale()
        self.width = self.slot
        self.height = self.window_height()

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
            x, y = saved["right"] - self.width, saved["bottom"] - self.height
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

    def load_view(self):
        """Настройки вида; всё испорченное заменяется значениями по умолчанию."""
        try:
            data = json.loads(self.view_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = None
        if not isinstance(data, dict):
            data = {}
        names = data.get("hidden")
        names = names if isinstance(names, list) else []
        self.hidden = {name for name in names if isinstance(name, str)}
        scale = data.get("scale")
        self.percent = scale if scale in SCALES else 100
        self.counter = data.get("counter") is not False
        skins = data.get("skins")
        skins = skins if isinstance(skins, dict) else {}
        self.skins = {
            name: key
            for name, key in skins.items()
            if isinstance(key, str) and key in sprites.SKINS
        }

    def save_view(self):
        data = {
            "hidden": sorted(self.hidden),
            "scale": self.percent,
            "counter": self.counter,
            "skins": self.skins,
        }
        try:
            self.view_file.write_text(json.dumps(data), encoding="utf-8")
        except OSError:
            pass  # выбор действует до выхода

    def skin(self, name):
        return self.skins.get(name) or sprites.default_skin(name)

    def set_skin(self, name, key):
        self.skins[name] = key
        self.save_view()
        self.draw()

    def set_counter(self, shown):
        """Только отображение: победы считаются и при выключенном счётчике."""
        self.counter = shown
        self.save_view()
        self.resize()
        self.draw()
        self.root.update_idletasks()
        self.save_position()

    def window_height(self):
        return (HEIGHT_PIXELS + (COUNTER_PIXELS if self.counter else 0)) * self.scale

    def apply_scale(self):
        """Размер игрового пикселя с учётом DPI и выбранного масштаба."""
        self.scale = max(2, int(self.base_scale * self.percent / 100 + 0.5))
        self.slot = SLOT_PIXELS * self.scale

    def set_scale(self, percent):
        self.percent = percent
        self.apply_scale()
        self.save_view()
        self.resize()
        self.draw()
        self.root.update_idletasks()
        self.save_position()

    def visible(self):
        return [a for a in self.agents if a["name"] not in self.hidden]

    def set_shown(self, name, shown):
        if shown:
            self.hidden.discard(name)
        else:
            self.hidden.add(name)
        self.save_view()
        self.resize()
        self.draw()

    def build_menu(self):
        self.menu.delete(0, "end")
        for child in self.menu.winfo_children():
            child.destroy()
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
            self.add_skin_menu()
        sizes = tk.Menu(self.menu, tearoff=False)
        self.scale_var = tk.IntVar(self.root, value=self.percent)
        for percent in SCALES:
            sizes.add_radiobutton(
                label=f"{percent}%",
                value=percent,
                variable=self.scale_var,
                command=lambda p=percent: self.set_scale(p),
            )
        self.menu.add_cascade(label="Масштаб", menu=sizes)
        self.counter_var = tk.BooleanVar(self.root, value=self.counter)
        self.menu.add_checkbutton(
            label="Счётчик и добыча",
            variable=self.counter_var,
            command=lambda: self.set_counter(self.counter_var.get()),
        )
        self.menu.add_separator()
        self.menu.add_command(label="Выход", command=self.close)

    def add_skin_menu(self):
        characters = tk.Menu(self.menu, tearoff=False)
        self.skin_vars = []
        for agent in self.agents:
            name = agent["name"]
            choices = tk.Menu(characters, tearoff=False)
            var = tk.StringVar(self.root, value=self.skin(name))
            self.skin_vars.append(var)
            for key, (title, _, _) in sprites.SKINS.items():
                choices.add_radiobutton(
                    label=title,
                    value=key,
                    variable=var,
                    command=lambda n=name, k=key: self.set_skin(n, k),
                )
            characters.add_cascade(label=name, menu=choices)
        self.menu.add_cascade(label="Персонаж", menu=characters)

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
        # Правый нижний угол: размер зависит от масштаба и числа агентов.
        position = {
            "right": self.root.winfo_x() + self.width,
            "bottom": self.root.winfo_y() + self.height,
        }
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
        height = self.window_height()
        if (width, height) == (self.width, self.height):
            return
        # Иначе winfo_x вернёт положение до предыдущего изменения (или 0).
        self.root.update_idletasks()
        x = max(self.root.winfo_vrootx(), self.root.winfo_x() + self.width - width)
        y = max(self.root.winfo_vrooty(), self.root.winfo_y() + self.height - height)
        self.width, self.height = width, height
        self.canvas.configure(width=width, height=height)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def pixels(self, rows, left, top, color, tags=()):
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
                    tags=tags,
                )

    def block(self, x, y, width, height, color, tags=()):
        """Прямоугольник в игровых пикселях."""
        s = self.scale
        self.canvas.create_rectangle(
            x * s, y * s, (x + width) * s, (y + height) * s, fill=color, width=0, tags=tags
        )

    def label(self, x, y, text, color, size):
        font = ("Consolas", max(7, round(size * self.percent / 100)), "bold")
        edge = max(1, round(2 * self.percent / 100))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            self.canvas.create_text(
                x + dx * edge,
                y + dy * edge,
                text=text,
                fill=sprites.PALETTE["o"],
                font=font,
            )
        self.canvas.create_text(x, y, text=text, fill=color, font=font)

    def ground(self, left, index):
        """Каменная плитка под персонажем; узор зависит от номера места."""
        top = GROUND_TOP
        self.block(left, top, SLOT_PIXELS, 6, sprites.PALETTE["o"])
        self.block(left, top + 1, SLOT_PIXELS, 4, STONE)
        for step in range(6):
            x = left + (step * 6 + index * 5) % (SLOT_PIXELS - 4)
            self.block(x, top + 1, 3, 1, STONE_LIGHT)
            self.block(left + (x - left + 3) % (SLOT_PIXELS - 2), top + 3, 2, 1, STONE_DARK)

    def sparks(self, left, color):
        """Искры работы: летят вверх по сторонам от персонажа."""
        for number, x in enumerate((0, 4)):
            rise = (self.frame + number * 2) % 8
            y = 18 - rise * 2
            fill = (color, sprites.PALETTE["y"])[number % 2]
            self.block(left + x, y, 2 if rise < 4 else 1, 2 if rise < 4 else 1, fill)

    def sword(self, left, struck):
        """Меч: поднят перед ударом, опущен в момент удара."""
        blade, edge = "#e8ecff", sprites.PALETTE["o"]
        if struck:
            self.block(left + 17, 18, 8, 3, edge)
            self.block(left + 19, 19, 5, 1, blade)
            self.block(left + 18, 18, 1, 3, sprites.PALETTE["y"])
        else:
            self.block(left + 17, 9, 3, 9, edge)
            self.block(left + 18, 10, 1, 6, blade)
            self.block(left + 17, 16, 3, 1, sprites.PALETTE["y"])

    def monster(self, left, state):
        top = GROUND_TOP + 1
        if state.dead:  # разлетается, из него выпадает монета
            spread = state.step - fight.HITS * 2 + 1
            color = sprites.MONSTERS[state.kind][1]
            for dx, dy in ((-1, -1), (1, -1), (-1, 0), (1, 0)):
                x, y = left + 28 + dx * spread, top - 4 + dy * spread
                self.block(x, y, 2, 2, color, "monster")
            self.block(left + 27, top - 6 - spread, 3, 4, sprites.PALETTE["y"], "monster")
            self.block(left + 28, top - 5 - spread, 1, 2, "#c98f1d", "monster")
            return
        rows, color = sprites.MONSTERS[state.kind]
        recoil = 1 if state.hit else 0
        if state.hit:
            color = "#ffffff"
        self.pixels(
            rows,
            (left + 22 + recoil) * self.scale,
            (top - len(rows)) * self.scale,
            color,
            "monster",
        )
        if state.hit:
            for x, y in ((21, 16), (23, 14), (23, 22)):
                self.block(left + x, y, 1, 1, sprites.PALETTE["y"], "monster")
        self.block(left + 23, 12, 10, 2, sprites.PALETTE["o"], "monster")
        health = 8 * state.hp // fight.HITS
        if health:
            self.block(left + 24, 12, health, 1, "#ff5d5d", "monster")

    def trophies(self, left, count):
        """Счётчик побед и накопленная добыча под именем."""
        middle = (left + SLOT_PIXELS // 2) * self.scale
        self.label(middle, 36.5 * self.scale, f"побед: {stats.short(count)}", "#ffd75e", 8)
        for kind, amount in enumerate(fight.loot(count)):
            if not amount:
                continue
            x = left + kind * 12
            rows, color = sprites.LOOT[kind]
            self.pixels(rows, (x + 1) * self.scale, 40 * self.scale, color, "loot")
            self.label((x + 9) * self.scale, 42.5 * self.scale, stats.short(amount), "#ffffff", 7)

    def draw(self):
        self.canvas.delete("all")
        s = self.scale
        text = "скрыто" if self.agents else "..."
        placeholder = [{"name": text, "color": "#5a566e", "working": False}]
        for index, agent in enumerate(self.visible() or placeholder):
            left = index * SLOT_PIXELS
            middle = left + SLOT_PIXELS // 2
            center = middle * s
            working = self.online and agent["working"]
            color = agent["color"]
            self.ground(left, index)
            battle = fight.state(self.progress.get(agent["name"], 0)) if working else None
            lunge = 1 if working and battle.hit else 0
            self.pixels(
                sprites.character(
                    agent["name"], working, self.frame, self.skin(agent["name"])
                ),
                (left + 2 + lunge) * s,
                (GROUND_TOP + 1 - sprites.HEIGHT) * s,
                color,
            )
            if working:
                self.sparks(left, color)
                self.sword(left + lunge, battle.hit)
                self.monster(left, battle)
            else:
                drift = self.frame // 3 % 4
                self.label((left + 16 + drift) * s, (10 - drift) * s, "z", "#c9c4e0", 10)
            # Полоска: зелёная бежит — работает, серая — отдыхает.
            self.block(middle - 8, 28, 16, 2, sprites.PALETTE["o"])
            self.block(middle - 7, 28, 14, 1, "#5ee06a" if working else "#5a566e")
            if working:
                self.block(middle - 7 + self.frame * 2 % 12, 28, 2, 1, "#d6ffd0")
            name = agent["name"] if self.online else "нет связи"
            self.label(center, 32.5 * s, name, "#ffffff", 9)
            if self.counter and self.agents and self.visible():
                self.trophies(left, self.wins.get(agent["name"], 0))

    def advance(self):
        """Бой идёт, только пока агент работает; во время отдыха замирает."""
        if not self.online:
            return
        won = False
        for agent in self.agents:
            if agent["working"]:
                name = agent["name"]
                self.progress[name] = self.progress.get(name, 0) + 1
                count = fight.wins(self.progress[name])
                if count > self.wins.get(name, 0):
                    self.wins[name] = count
                    won = True
        if won:
            stats.save(self.stats_file, self.wins)

    def tick(self):
        while not self.updates.empty():
            self.update(self.updates.get_nowait())
        self.frame += 1
        self.advance()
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
