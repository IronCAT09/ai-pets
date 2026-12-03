import tempfile
import unittest
from pathlib import Path

from aipets.overlay import Overlay, work_area

AGENTS = [
    {"name": "Claude", "color": "#d97757", "working": True},
    {"name": "Gemini", "color": "#4f8df7", "working": False},
]


class ViewSettingsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def make(self):
        app = Overlay(lambda: AGENTS, self.folder / "position.json", self.folder / "view.json")
        app.root.withdraw()
        self.addCleanup(app.root.destroy)
        app.update(AGENTS)
        return app

    def names(self, app):
        return [agent["name"] for agent in app.visible()]

    def test_hidden_agent_is_not_shown_and_window_shrinks(self):
        app = self.make()
        app.set_shown("Gemini", False)
        self.assertEqual(self.names(app), ["Claude"])
        self.assertEqual(app.width, app.slot)
        app.set_shown("Gemini", True)
        self.assertEqual(app.width, 2 * app.slot)

    def test_right_edge_stays_while_resizing_without_redraw(self):
        app = Overlay(lambda: AGENTS, self.folder / "position.json", self.folder / "view.json")
        self.addCleanup(app.root.destroy)
        app.update(AGENTS)  # окно ещё не отрисовано
        app.set_shown("Gemini", False)
        app.set_shown("Gemini", True)
        app.root.update()
        right = app.root.winfo_x() + app.root.winfo_width()
        self.assertEqual(right, work_area()[0] - 8)

    def test_choice_is_remembered(self):
        self.make().set_shown("Claude", False)
        self.assertEqual(self.names(self.make()), ["Gemini"])

    def test_all_hidden_keeps_a_slot_for_the_menu(self):
        app = self.make()
        for agent in AGENTS:
            app.set_shown(agent["name"], False)
        app.draw()
        self.assertEqual(app.width, app.slot)
        self.assertTrue(app.canvas.find_all())

    def test_damaged_file_shows_everything(self):
        for text in ("nonsense", '{"a": 1}', "[[1]]"):
            (self.folder / "view.json").write_text(text, encoding="utf-8")
            with self.subTest(text=text):
                self.assertEqual(self.names(self.make()), ["Claude", "Gemini"])

    def test_menu_lists_every_agent_with_its_state(self):
        app = self.make()
        app.set_shown("Gemini", False)
        app.build_menu()
        labels = [app.menu.entrycget(i, "label") for i in range(2)]
        self.assertEqual(labels, ["Claude", "Gemini"])
        self.assertEqual([v.get() for v in app.menu_vars], [True, False])


if __name__ == "__main__":
    unittest.main()
