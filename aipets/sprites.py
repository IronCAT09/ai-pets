"""Пиксельная графика. o — контур, b — тело (цвет агента), w — белый, g — инструмент,
y — жёлтый, l — зелёный,
r — красный, p — фиолетовый."""

# Работает: открытые глаза, переступает в бою (два кадра).
WORK = (
    (
        "................",
        ".....oooooo.....",
        "...oobbbbbboo...",
        "..obbbbbbbbbbo..",
        "..obwwbbbbwwbo..",
        "..obwobbbbwobo..",
        "..obbbbbbbbbbo..",
        "..obbbboobbbbo..",
        ".oobbbbbbbbbboo.",
        ".obobbbbbbbbobo.",
        "..o.oooooooo.o..",
        "....obo..obo....",
        "....obo..obo....",
        "...oooo..oooo...",
    ),
    (
        ".....oooooo.....",
        "...oobbbbbboo...",
        "..obbbbbbbbbbo..",
        "..obwwbbbbwwbo..",
        "..obowbbbbowbo..",
        "..obbbbbbbbbbo..",
        "..obbbboobbbbo..",
        "..obbbboobbbbo..",
        ".oobbbbbbbbbboo.",
        ".obobbbbbbbbobo.",
        "..o.oooooooo.o..",
        "...obo....obo...",
        "...obo....obo...",
        "..oooo....oooo..",
    ),
)

# Отдыхает: глаза закрыты, медленно дышит.
REST = (
    (
        "................",
        "................",
        "................",
        "................",
        "................",
        ".....oooooo.....",
        "...oobbbbbboo...",
        "..obbbbbbbbbbo..",
        ".obbbbbbbbbbbbo.",
        ".oboobbbbbboobo.",
        ".obbbbbbbbbbbbo.",
        ".obbbbboobbbbbo.",
        ".obbbbbbbbbbbbo.",
        "..oooooooooooo..",
    ),
    (
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        ".....oooooo.....",
        "..oobbbbbbbboo..",
        ".obbbbbbbbbbbbo.",
        "obboobbbbbboobbo",
        "obbbbbbbbbbbbbbo",
        "obbbbbboobbbbbbo",
        "obbbbbbbbbbbbbbo",
        ".oooooooooooooo.",
    ),
)

PALETTE = {"o": "#1d1a2b", "w": "#ffffff", "g": "#8b87a8", "y": "#ffd75e", "l": "#7ddc6f", "r": "#e8455a", "p": "#8a4fd1"}

# Облики: подпись в меню, украшение над головой и перекраска строк тела.
# Перекраска — (строка относительно глаз, цвет); меняются только пиксели тела.
SKINS = {
    "cat": ("Кот", (
        "...oo......oo...",
        "...obo....obo...",
        "...obbo..obbo...",
    ), ()),
    "star": ("Звезда", (
        ".......y........",
        ".....yywyy......",
        ".......y........",
    ), ()),
    "robot": ("Робот", (
        "......oyyo......",
        ".......oo.......",
        ".......gg.......",
    ), ((0, "g"), (1, "g"))),
    "sprout": ("Росток", (
        ".........ll.....",
        "......ll.l......",
        "........l.......",
    ), ()),
    "king": ("Король", (
        "....y..yy..y....",
        "....yy.yy.yy....",
        "....yyyyyyyy....",
        "....yryyyyry....",
    ), ()),
    "wizard": ("Волшебник", (
        ".......pp.......",
        "......pppp......",
        ".....ppyppp.....",
        "....pppppppp....",
        "..pppppppppppp..",
    ), ((3, "w"), (4, "w"), (5, "w"))),
    "demon": ("Демон", (
        "..r..........r..",
        "..rr........rr..",
        "...rr......rr...",
    ), ((-1, "r"),)),
    "bunny": ("Заяц", (
        "....oo....oo....",
        "...owro..orwo...",
        "...owro..orwo...",
        "...owwo..owwo...",
        "...obbo..obbo...",
    ), ()),
    "ninja": ("Ниндзя", (
        "............rr..",
        "...........rr...",
    ), ((-1, "r"), (2, "o"), (3, "o"), (4, "o"))),
    "angel": ("Ангел", (
        ".....yyyyyy.....",
        "....y......y....",
        ".....yyyyyy.....",
        "................",
    ), ()),
}
DEFAULT_SKINS = {"claude": "cat", "gemini": "star", "codex": "robot"}

HAT_HEIGHT = 5
HEIGHT = len(WORK[0]) + HAT_HEIGHT
REST_EYES = 9  # строка закрытых глаз в обоих кадрах отдыха


def default_skin(name):
    return DEFAULT_SKINS.get(name.lower(), "sprout")


def character(name, working, frame, skin=None):
    """Кадр персонажа: тело, перекраска и украшение, прижатое к макушке."""
    _, hat, paint = SKINS[skin or default_skin(name)]
    body = WORK[frame % 2] if working else REST[(frame // 4) % 2]
    top = next(i for i, row in enumerate(body) if row.strip("."))
    eyes = top + 3 if working else REST_EYES
    rows = list(body)
    for offset, color in paint:
        if 0 <= eyes + offset < len(rows):
            rows[eyes + offset] = rows[eyes + offset].replace("b", color)
    rows = ["." * 16] * HAT_HEIGHT + rows
    head = top + HAT_HEIGHT
    rows[head - len(hat) : head] = hat
    return tuple(rows)


# Монстры-задачи: (кадр, цвет тела). Смотрят влево, на персонажа.
MONSTER_WIDTH = 12
MONSTERS = (
    (  # слизень
        (
            "............",
            "....oooo....",
            "..oobbbboo..",
            ".obbbbbbbbo.",
            ".owobbwobbo.",
            "obbbbbbbbbbo",
            "obooobbbbbbo",
            "obbbbbbbbbbo",
            ".oooooooooo.",
        ),
        "#f0932b",
    ),
    (  # летучая мышь
        (
            "o..........o",
            "oo..o..o..oo",
            "obo.obbo.obo",
            "obboobboobbo",
            "obbbwbbwbbbo",
            ".obbbbbbbbo.",
            "..oobwwboo..",
            "....oooo....",
            "............",
        ),
        "#a05bd6",
    ),
    (  # жук-баг
        (
            "..o....o....",
            "...o..o.....",
            "...oooooo...",
            "..obbobbbo..",
            ".owbbobbbbo.",
            "obbbbobbobbo",
            "obbbbobbbbbo",
            ".oooooooooo.",
            ".o..o..o..o.",
        ),
        "#e0524f",
    ),
)

# Добыча в том же порядке, что и монстры: монета, самоцвет, зелье.
LOOT = (
    ((".ooo.", "obybo", "obybo", "obybo", ".ooo."), "#ffb52e"),
    ((".ooo.", "obwbo", "obbbo", ".obo.", "..o.."), "#5ad1ff"),
    ((".ogo.", "..o..", ".obo.", "obwbo", ".ooo."), "#ff5d8f"),
)
