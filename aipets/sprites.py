"""Пиксельная графика. o — контур, b — тело (цвет агента), w — белый, g — инструмент,
y — жёлтый, l — зелёный."""

# Работает: открытые глаза, стучит по клавиатуре (два кадра).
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
        "..gggggggggggg..",
        "..gwgwgwgwgwgg..",
        "..gggggggggggg..",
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
        "..gggggggggggg..",
        "..ggwgwgwgwgwg..",
        "..gggggggggggg..",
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
