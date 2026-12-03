import tempfile
import unittest
from pathlib import Path

from aipets import fight, sprites
from aipets.overlay import Overlay


class FightTest(unittest.TestCase):
    def test_new_monster_has_full_health(self):
        state = fight.state(0)
        self.assertEqual((state.hp, state.hit, state.dead), (fight.HITS, False, False))

    def test_each_hit_takes_one_health_then_monster_dies(self):
        states = [fight.state(t) for t in range(fight.CYCLE)]
        self.assertEqual(sum(s.hit for s in states), fight.HITS)
        self.assertEqual([s.hp for s in states if s.hit], list(range(fight.HITS - 1, -1, -1)))
        self.assertTrue(states[-1].dead)

    def test_next_monster_differs_and_kinds_repeat(self):
        kinds = [fight.state(n * fight.CYCLE).kind for n in range(len(sprites.MONSTERS) + 1)]
        self.assertNotEqual(kinds[0], kinds[1])
        self.assertEqual(kinds[0], kinds[-1])

    def test_monster_sprites_are_valid_grids(self):
        for rows, color in sprites.MONSTERS:
            self.assertRegex(color, "^#[0-9a-f]{6}$")
            for row in rows:
                self.assertEqual(len(row), sprites.MONSTER_WIDTH)
                self.assertLessEqual(set(row), set(sprites.PALETTE) | {".", "b"})


class OverlayFightTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        self.app = Overlay(lambda: [], folder / "p.json", folder / "v.json")
        self.app.root.withdraw()
        self.addCleanup(self.app.root.destroy)

    def agents(self, working):
        return [{"name": "Claude", "color": "#d97757", "working": working}]

    def test_only_work_advances_the_fight(self):
        self.app.update(self.agents(True))
        self.app.advance()
        self.app.advance()
        self.app.update(self.agents(False))
        self.app.advance()
        self.app.update(None)
        self.app.advance()
        self.assertEqual(self.app.progress, {"Claude": 2})

    def test_monster_is_drawn_only_for_working_agent(self):
        counts = []
        for working in (True, False):
            self.app.update(self.agents(working))
            self.app.draw()
            counts.append(len(self.app.canvas.find_withtag("monster")))
        self.assertGreater(counts[0], 0)
        self.assertEqual(counts[1], 0)

    def test_every_moment_of_the_fight_can_be_drawn(self):
        self.app.update(self.agents(True))
        for _ in range(fight.CYCLE * len(sprites.MONSTERS)):
            self.app.frame += 1
            self.app.advance()
            self.app.draw()


if __name__ == "__main__":
    unittest.main()
