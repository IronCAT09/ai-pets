import json
import tempfile
import unittest
from pathlib import Path

from aipets import sprites, stats
from aipets.overlay import Overlay

AGENTS = [
    {"name": "Claude", "color": "#d97757", "working": True},
    {"name": "Gemini", "color": "#4f8df7", "working": False},
]


class SkinSpritesTest(unittest.TestCase):
    def test_ten_distinct_valid_skins(self):
        self.assertEqual(len(sprites.SKINS), 10)
        for working in (True, False):
            for frame in range(8):
                looks = [sprites.character("x", working, frame, key) for key in sprites.SKINS]
                self.assertEqual(len(set(looks)), 10, (working, frame))
                for rows in looks:
                    self.assertEqual(len(rows), sprites.HEIGHT)
                    for row in rows:
                        self.assertEqual(len(row), 16)
                        self.assertLessEqual(set(row), set(sprites.PALETTE) | {".", "b"})

    def test_default_skin_depends_on_name(self):
        self.assertEqual(sprites.default_skin("Claude"), "cat")
        self.assertEqual(sprites.default_skin("Anything"), "sprout")


class SkinAndCounterSettingsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.view = self.folder / "view.json"
        stats.save(self.folder / "stats.json", {"Claude": 3})

    def make(self):
        app = Overlay(lambda: AGENTS, self.folder / "p.json", self.view)
        self.addCleanup(app.root.destroy)
        app.update(AGENTS)
        app.root.update()
        return app

    def bottom(self, app):
        app.root.update()
        return app.root.winfo_y() + app.root.winfo_height()

    def texts(self, app):
        app.draw()
        canvas = app.canvas
        return [canvas.itemcget(i, "text") for i in canvas.find_all() if canvas.type(i) == "text"]

    def test_counter_can_be_switched_off_and_back(self):
        app = self.make()
        height, bottom = app.height, self.bottom(app)
        app.set_counter(False)
        self.assertLess(app.height, height)
        self.assertEqual(self.bottom(app), bottom)
        self.assertNotIn("побед: 3", self.texts(app))
        self.assertEqual(len(app.canvas.find_withtag("loot")), 0)
        self.assertFalse(self.make().counter)
        app.set_counter(True)
        self.assertEqual((app.height, self.bottom(app)), (height, bottom))
        self.assertIn("побед: 3", self.texts(app))

    def test_chosen_skin_is_remembered(self):
        app = self.make()
        self.assertEqual(app.skin("Claude"), "cat")
        app.set_skin("Claude", "king")
        again = self.make()
        self.assertEqual(again.skin("Claude"), "king")
        self.assertEqual(again.skin("Gemini"), "star")

    def test_bad_values_fall_back_to_defaults(self):
        data = {"counter": "no", "skins": {"Claude": "dragon", "Gemini": 5}, "scale": 150}
        self.view.write_text(json.dumps(data), encoding="utf-8")
        app = self.make()
        self.assertTrue(app.counter)
        self.assertEqual((app.skin("Claude"), app.skin("Gemini")), ("cat", "star"))
        self.assertEqual(app.percent, 150)

    def test_menu_offers_every_skin_for_every_agent(self):
        app = self.make()
        app.build_menu()
        skins = app.menu.nametowidget(app.menu.entrycget("Персонаж", "menu"))
        self.assertEqual(skins.index("end"), len(AGENTS) - 1)
        first = skins.nametowidget(skins.entrycget(0, "menu"))
        self.assertEqual(first.index("end") + 1, len(sprites.SKINS))


if __name__ == "__main__":
    unittest.main()
