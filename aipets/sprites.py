"""Пиксельные персонажи. o — контур, b — тело (цвет агента), w — белый, g — инструмент."""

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

PALETTE = {"o": "#1d1a2b", "w": "#ffffff", "g": "#8b87a8"}
