"""Ход боя с монстром-задачей: чистая функция от числа «рабочих» кадров."""

from typing import NamedTuple

from . import sprites

HITS = 5  # ударов на одного монстра
DEATH_FRAMES = 4
CYCLE = HITS * 2 + DEATH_FRAMES  # замах и удар — по кадру


class State(NamedTuple):
    kind: int  # номер в sprites.MONSTERS
    hp: int
    hit: bool  # в этом кадре меч достаёт монстра
    dead: bool
    step: int  # кадр внутри боя


def state(ticks):
    number, step = divmod(ticks, CYCLE)
    dead = step >= HITS * 2
    return State(
        kind=number % len(sprites.MONSTERS),
        hp=max(0, HITS - (step + 1) // 2),
        hit=not dead and step % 2 == 1,
        dead=dead,
        step=step,
    )


def wins(ticks):
    """Победа засчитывается в момент гибели монстра."""
    return (ticks + DEATH_FRAMES) // CYCLE


def loot(count):
    """Сколько добычи каждого вида выпало за count побед."""
    kinds = len(sprites.MONSTERS)
    return [(count + kinds - 1 - kind) // kinds for kind in range(kinds)]
