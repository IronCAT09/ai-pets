"""Пиксельная графика. o — контур, b — тело (цвет агента), w — белый, g — инструмент,
y — жёлтый, l — зелёный."""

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

PALETTE = {"o": "#1d1a2b", "w": "#ffffff", "g": "#8b87a8", "y": "#ffd75e", "l": "#7ddc6f"}

# Украшение над головой отличает персонажей друг от друга.
HATS = {
    "claude": (  # кошачьи уши
        "...oo......oo...",
        "...obo....obo...",
        "...obbo..obbo...",
    ),
    "gemini": (  # звезда
        ".......y........",
        ".....yywyy......",
        ".......y........",
    ),
    "codex": (  # антенна робота
        "......oyyo......",
        ".......oo.......",
        ".......gg.......",
    ),
}
SPROUT = (  # росток для всех остальных
    ".........ll.....",
    "......ll.l......",
    "........l.......",
)

HAT_HEIGHT = len(SPROUT)
HEIGHT = len(WORK[0]) + HAT_HEIGHT


def character(name, working, frame):
    """Кадр персонажа: тело плюс украшение, прижатое к макушке."""
    body = WORK[frame % 2] if working else REST[(frame // 4) % 2]
    rows = ["." * 16] * HAT_HEIGHT + list(body)
    head = next(i for i, row in enumerate(body) if row.strip(".")) + HAT_HEIGHT
    rows[head - HAT_HEIGHT : head] = HATS.get(name.lower(), SPROUT)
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
