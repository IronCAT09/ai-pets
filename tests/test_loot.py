import json
import tempfile
import unittest
from pathlib import Path

from aipets import fight, sprites, stats
from aipets.overlay import Overlay

AGENTS = [{"name": "Claude", "color": "#d97757", "working": True}]


class CountingTest(unittest.TestCase):
    def test_win_counts_when_monster_dies(self):
        for ticks in range(fight.CYCLE * 3):
            number, state = ticks // fight.CYCLE, fight.state(ticks)
            self.assertEqual(fight.wins(ticks), number + state.dead, ticks)

    def test_loot_matches_defeated_monsters(self):
        self.assertEqual(fight.loot(0), [0, 0, 0])
        self.assertEqual(fight.loot(4), [2, 1, 1])
        self.assertEqual(len(sprites.LOOT), len(sprites.MONSTERS))

    def test_loot_sprites_are_valid(self):
        for rows, color in sprites.LOOT:
            self.assertRegex(color, "^#[0-9a-f]{6}$")
            for row in rows:
                self.assertEqual(len(row), 5)
                self.assertLessEqual(set(row), set(sprites.PALETTE) | {".", "b"})

    def test_large_numbers_stay_short(self):
        self.assertEqual(
            [stats.short(n) for n in (7, 999, 1500, 25000, 10**9)],
            ["7", "999", "1k", "25k", "999k"],
        )


class StatsFileTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.path = self.folder / "stats.json"

    def test_round_trip(self):
        stats.save(self.path, {"Claude": 5})
        self.assertEqual(stats.load(self.path), {"Claude": 5})
        self.assertEqual(list(self.folder.iterdir()), [self.path])

    def test_missing_or_damaged_file(self):
        self.assertEqual(stats.load(self.path), {})
        self.path.write_text("nonsense", encoding="utf-8")
        self.assertEqual(stats.load(self.path), {})
        data = {"a": -1, "b": "3", "c": True, "d": 2, "e": 1.5}
        self.path.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(stats.load(self.path), {"d": 2})

    def make(self):
        app = Overlay(lambda: AGENTS, self.folder / "p.json", self.folder / "v.json")
        app.root.withdraw()
        self.addCleanup(app.root.destroy)
        app.update(AGENTS)
        return app

    def test_wins_are_saved_and_restored(self):
        app = self.make()
        for _ in range(fight.CYCLE + 3):
            app.advance()
        self.assertEqual(stats.load(self.path), {"Claude": 1})
        again = self.make()
        self.assertEqual(fight.wins(again.progress["Claude"]), 1)
        self.assertEqual(fight.state(again.progress["Claude"]).hp, fight.HITS)

    def test_loot_is_drawn_after_a_win(self):
        stats.save(self.path, {"Claude": 3})
        app = self.make()
        app.draw()
        self.assertGreater(len(app.canvas.find_withtag("loot")), 0)


if __name__ == "__main__":
    unittest.main()
