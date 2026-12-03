import json
import tempfile
import unittest
from pathlib import Path

from aipets import sprites
from aipets.overlay import Overlay

AGENTS = [
    {"name": "Claude", "color": "#d97757", "working": True},
    {"name": "Gemini", "color": "#4f8df7", "working": False},
]


class SpritesTest(unittest.TestCase):
    def test_every_frame_is_a_valid_grid(self):
        for name in ("Claude", "Gemini", "Codex", "Other"):
            for working in (True, False):
                for frame in range(8):
                    rows = sprites.character(name, working, frame)
                    self.assertEqual(len(rows), sprites.HEIGHT)
                    for row in rows:
                        self.assertEqual(len(row), 16)
                        self.assertLessEqual(set(row), set(sprites.PALETTE) | {".", "b"})

    def test_known_agents_look_different(self):
        looks = {sprites.character(n, True, 0) for n in ("Claude", "Gemini", "Codex", "x")}
        self.assertEqual(len(looks), 4)

    def test_working_is_animated(self):
        self.assertNotEqual(
            sprites.character("Claude", True, 0), sprites.character("Claude", True, 1)
        )


class ScaleTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.view = self.folder / "view.json"

    def make(self):
        app = Overlay(lambda: AGENTS, self.folder / "position.json", self.view)
        self.addCleanup(app.root.destroy)
        app.update(AGENTS)
        app.root.update()
        return app

    def corner(self, app):
        app.root.update()
        return (
            app.root.winfo_x() + app.root.winfo_width(),
            app.root.winfo_y() + app.root.winfo_height(),
        )

    def test_scale_changes_size_and_keeps_bottom_right_corner(self):
        app = self.make()
        size, corner = (app.width, app.height), self.corner(app)
        app.set_scale(200)
        self.assertGreater(app.width, size[0])
        self.assertGreater(app.height, size[1])
        self.assertEqual(self.corner(app), corner)
        app.set_scale(100)
        self.assertEqual((app.width, app.height), size)
        self.assertEqual(self.corner(app), corner)

    def test_scale_and_position_are_remembered(self):
        first = self.make()
        first.set_scale(150)
        corner = self.corner(first)
        second = self.make()
        self.assertEqual(second.percent, 150)
        self.assertEqual(self.corner(second), corner)

    def test_scale_survives_hiding_agents(self):
        app = self.make()
        app.set_scale(150)
        app.set_shown("Gemini", False)
        self.assertEqual(self.make().percent, 150)

    def test_bad_scale_falls_back_to_default(self):
        for value in (0, 100000, "big", None):
            self.view.write_text(json.dumps({"hidden": ["Gemini"], "scale": value}), "utf-8")
            with self.subTest(value=value):
                app = self.make()
                self.assertEqual(app.percent, 100)
                self.assertEqual(app.hidden, {"Gemini"})


if __name__ == "__main__":
    unittest.main()
