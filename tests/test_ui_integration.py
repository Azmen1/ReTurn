import random
import sys
import tempfile
import types
import unittest
from pathlib import Path


def make_fake_pyxel():
    m = types.ModuleType("pyxel")
    for name, val in {
        "KEY_NONE": 0, "KEY_UP": 1, "KEY_DOWN": 2, "KEY_LEFT": 3, "KEY_RIGHT": 4,
        "KEY_SPACE": 5, "KEY_RETURN": 6, "KEY_KP_ENTER": 7, "KEY_ESCAPE": 8,
        "KEY_X": 9, "KEY_Z": 10, "KEY_C": 11, "GAMEPAD1_BUTTON_A": 12,
        "GAMEPAD1_BUTTON_B": 13, "GAMEPAD1_BUTTON_DPAD_UP": 14,
        "GAMEPAD1_BUTTON_DPAD_DOWN": 15, "GAMEPAD1_BUTTON_DPAD_LEFT": 16,
        "GAMEPAD1_BUTTON_DPAD_RIGHT": 17,
    }.items():
        setattr(m, name, val)

    class FakeImage:
        def __init__(self, w, h):
            self.width = w
            self.height = h
            self._buf = bytearray(w * h)

        def data_ptr(self):
            return self._buf

        def cls(self, col):
            pass

        def text(self, x, y, s, col):
            pass

        def blt(self, *args, **kwargs):
            pass

    m.colors = [
        0x000000, 0x2B335F, 0x7E2072, 0x19959C,
        0x8B4852, 0x395C98, 0xA9C1FF, 0xEEEEEE,
        0xD4186C, 0xD38441, 0xE9C35B, 0x70C6A9,
        0x7696DE, 0xA3A3A3, 0xFF9798, 0xEDC7B0,
    ]
    m.Image = FakeImage
    m.screen = FakeImage(320, 240)
    m._pressed = set()
    m._draw_calls = []
    m._quit_called = False

    def reset_frame(pressed=()):
        m._pressed = set(pressed)
        m._draw_calls = []

    m.reset_frame = reset_frame
    m.init = lambda w, h, **kw: None
    m.run = lambda upd, drw: None
    m.quit = lambda: setattr(m, "_quit_called", True)
    m.btnp = lambda k: k in m._pressed
    m.text = lambda x, y, s, c: m._draw_calls.append(("text", x, y, str(s), c))
    m.rect = lambda *a: m._draw_calls.append(("rect", *a))
    m.rectb = lambda *a: m._draw_calls.append(("rectb", *a))
    m.line = lambda *a: m._draw_calls.append(("line", *a))
    m.circb = lambda *a: m._draw_calls.append(("circb", *a))
    m.blt = lambda *a, **kw: m._draw_calls.append(("blt", *a))
    return m


class TestUIIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._orig_pyxel = sys.modules.get("pyxel")
        cls.pyxel = make_fake_pyxel()
        sys.modules["pyxel"] = cls.pyxel

        from return_game.app import App, TRANSITION_FRAMES
        from return_game.core.models import Item
        from return_game.ui.assets import FUNDOS, SpriteLibrary, carregar_fundos
        from return_game.ui.battle_view import BattleScene
        from return_game.ui.screens import (
            GameOverScene,
            LevelUpScene,
            MenuScene,
            ShopScene,
            VictoryScene,
            WaveCompleteScene,
        )

        cls.App = App
        cls.TRANSITION_FRAMES = TRANSITION_FRAMES
        cls.Item = Item
        cls.FUNDOS = FUNDOS
        cls.SpriteLibrary = SpriteLibrary
        cls.carregar_fundos = carregar_fundos
        cls.BattleScene = BattleScene
        cls.MenuScene = MenuScene
        cls.ShopScene = ShopScene
        cls.LevelUpScene = LevelUpScene
        cls.WaveCompleteScene = WaveCompleteScene
        cls.GameOverScene = GameOverScene
        cls.VictoryScene = VictoryScene

    @classmethod
    def tearDownClass(cls):
        if cls._orig_pyxel is None:
            sys.modules.pop("pyxel", None)
        else:
            sys.modules["pyxel"] = cls._orig_pyxel

    def _step(self, app, frames=1, pressed=()):
        for _ in range(frames):
            self.pyxel.reset_frame(pressed)
            app.update()
            app.draw()

    def test_app_boot_sprites_backgrounds_and_menu_to_battle_to_victory_wave(self):
        with tempfile.TemporaryDirectory() as td:
            app = self.App(
                save_path=Path(td) / "matches.json",
                rng=random.Random(123),
                auto_run=False,
            )
            self.assertIsInstance(app.current_state, self.MenuScene)
            self.assertGreater(len(app.sprite_library.sheets), 0)
            self.assertEqual(len(self.FUNDOS), 8)

            # Menu -> Rules -> Back -> Start Battle
            self._step(app, 1, pressed=(self.pyxel.KEY_DOWN,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self.assertTrue(app.current_state.mostrando_regras)
            self._step(app, 1, pressed=(self.pyxel.KEY_RIGHT,))
            self._step(app, 1, pressed=(self.pyxel.KEY_ESCAPE,))
            self.assertFalse(app.current_state.mostrando_regras)

            self._step(app, 1, pressed=(self.pyxel.KEY_UP,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self._step(app, self.TRANSITION_FRAMES + 1)
            self.assertIsInstance(app.current_state, self.BattleScene)

            # Give player high atk & speed to clear wave 1 quickly
            app.campaign.player.atk = 100
            app.campaign.player.speed = 20

            # Start round and attack
            self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))
            self.assertTrue(app.current_state.waiting_player_action)
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))

            # Advance through attack + death animation + state transition
            self._step(app, 100)
            self.assertIsInstance(app.current_state, self.WaveCompleteScene)

            # Continue to wave 2
            self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))
            self._step(app, self.TRANSITION_FRAMES + 1)
            self.assertIsInstance(app.current_state, self.BattleScene)
            self.assertEqual(app.campaign.wave_number, 2)

    def test_shop_level_up_and_game_over_scenes_render_and_transition(self):
        with tempfile.TemporaryDirectory() as td:
            app = self.App(
                save_path=Path(td) / "matches.json",
                rng=random.Random(7),
                auto_run=False,
            )
            # Reach wave 4 completion with level up and shop opening for wave 5
            app.campaign.wave_number = 4
            app.campaign.player.atk = 200
            app.campaign.player.speed = 50
            app.campaign.player.xp = 19  # Next win triggers level up
            app.campaign.player.gold = 100

            app.current_state = app.criar_batalha()
            self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))
            self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))
            self._step(app, 100)

            self.assertIsInstance(app.current_state, self.LevelUpScene)
            # Allocate 3 points to HP and confirm
            self._step(app, 1, pressed=(self.pyxel.KEY_RIGHT,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RIGHT,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RIGHT,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self._step(app, self.TRANSITION_FRAMES + 1)

            self.assertIsInstance(app.current_state, self.WaveCompleteScene)
            self.assertTrue(app.current_state.outcome.abrir_loja)

            # Enter shop
            self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))
            self._step(app, self.TRANSITION_FRAMES + 1)
            self.assertIsInstance(app.current_state, self.ShopScene)

            # Buy potion, switch tabs, exit to boss
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self.assertEqual(app.campaign.player.gold_spent, 15)
            self._step(app, 1, pressed=(self.pyxel.KEY_RIGHT,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RIGHT,))
            self._step(app, 1, pressed=(self.pyxel.KEY_C,))
            self._step(app, self.TRANSITION_FRAMES + 1)
            self.assertIsInstance(app.current_state, self.BattleScene)
            self.assertEqual(app.campaign.wave_number, 5)

            # Trigger defeat -> GameOver -> Menu
            app.campaign.player.hp = 0
            self._step(app, self.TRANSITION_FRAMES + 2)
            self.assertIsInstance(app.current_state, self.GameOverScene)
            self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))
            self._step(app, self.TRANSITION_FRAMES + 1)
            self.assertIsInstance(app.current_state, self.MenuScene)

    def test_flee_resumes_same_battle_and_menu_has_no_continuar_flicker(self):
        class AlwaysFleeRng(random.Random):
            def randint(self, a, b):
                return a

        with tempfile.TemporaryDirectory() as td:
            app = self.App(
                save_path=Path(td) / "matches.json",
                rng=AlwaysFleeRng(1),
                auto_run=False,
            )
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self._step(app, self.TRANSITION_FRAMES + 1)
            self.assertIsInstance(app.current_state, self.BattleScene)
            original_engine = app.current_state.engine

            # Start round, select FUGIR (index 3: down + right)
            self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))
            self._step(app, 1, pressed=(self.pyxel.KEY_DOWN,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RIGHT,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self.assertTrue(app.campaign.has_suspended_battle)

            # Mid-transition to Menu: continuar must ALREADY be True
            from return_game.app import TRANSITION_MIDDLE

            while app.transition_frame < TRANSITION_MIDDLE:
                self._step(app, 1)
            self.assertIsInstance(app.current_state, self.MenuScene)
            self.assertTrue(app.current_state.continuar)

            while app.transition_frame:
                self._step(app, 1)

            # Continue returns to exact same suspended BattleEngine
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self._step(app, self.TRANSITION_FRAMES + 1)
            self.assertIsInstance(app.current_state, self.BattleScene)
            self.assertIs(app.current_state.engine, original_engine)
            self.assertTrue(app.current_state.waiting_player_action)

    def test_battle_item_defend_and_wave20_victory(self):
        with tempfile.TemporaryDirectory() as td:
            app = self.App(
                save_path=Path(td) / "matches.json",
                rng=random.Random(5),
                auto_run=False,
            )
            app.campaign.wave_number = 20
            app.campaign.player.hp = 15
            app.campaign.player.atk = 500
            app.campaign.player.speed = 50
            app.campaign.player.inventory.append(self.Item.from_catalog("pocao"))

            app.current_state = app.criar_batalha()
            self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))

            # Open item menu (right -> index 1) and use potion
            self._step(app, 1, pressed=(self.pyxel.KEY_RIGHT,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self.assertTrue(app.current_state.waiting_item_menu)
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self._step(app, 30)  # heal animation completes
            self.assertEqual(app.campaign.player.hp, 25)
            self.assertTrue(app.current_state.waiting_player_action)

            # Defend (down + left -> index 2 from index 1: left->0, down->2)
            self._step(app, 1, pressed=(self.pyxel.KEY_LEFT,))
            self._step(app, 1, pressed=(self.pyxel.KEY_DOWN,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self.assertTrue(app.campaign.player.defendendo)
            self._step(app, 80)  # defense + enemy turn

            # Next round: attack and win wave 20
            if not app.current_state.waiting_player_action:
                self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self._step(app, 120)

            # Might hit LevelUp first if XP triggered level-up, otherwise Victory directly
            if isinstance(app.current_state, self.LevelUpScene):
                for _ in range(3):
                    self._step(app, 1, pressed=(self.pyxel.KEY_RIGHT,))
                self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
                self._step(app, self.TRANSITION_FRAMES + 2)

            self.assertIsInstance(app.current_state, self.VictoryScene)
            self.assertTrue(app.campaign.campaign_completed)
            self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))
            self._step(app, self.TRANSITION_FRAMES + 1)
            self.assertIsInstance(app.current_state, self.MenuScene)

    def test_root_main_launcher_exports_app_and_run(self):
        import main

        self.assertIs(main.App, self.App)
        self.assertTrue(callable(main.run))

    def test_prepare_recover_and_failed_flee_show_feedback_before_overwriting_log(self):
        class AlwaysFailFleeRng(random.Random):
            def randint(self, a, b):
                return b

        with tempfile.TemporaryDirectory() as td:
            app = self.App(
                save_path=Path(td) / "matches.json",
                rng=AlwaysFailFleeRng(1),
                auto_run=False,
            )
            app.campaign.wave_number = 5  # Colosso starts with PREPARAR
            app.campaign.player.speed = 50  # Player acts first
            bs = app.criar_batalha()
            app.current_state = bs

            # Start round and fail flee -> must trigger feedback animation so message is visible
            bs.engine.start_round()
            bs._processar_fila_turnos()
            bs._executar_acao_player(3)
            self.assertTrue(bs.visuals.busy)
            self.assertIn("falhou ao FUGIR", bs.engine.battle_log[-1])

            # Finish flee feedback -> enemy executes PREPARAR -> must also trigger feedback animation
            while bs.visuals.busy:
                self._step(app, 1)
                if "PREPAR" in bs.engine.battle_log[-1].upper():
                    break
            self.assertTrue(bs.engine.enemy.preparado)
            self.assertIn("PREPAR", bs.engine.battle_log[-1].upper())

            # Battle draw must show status badge for prepared enemy
            self.pyxel.reset_frame()
            bs.draw()
            texts = [c[3] for c in self.pyxel._draw_calls if c[0] == "text"]
            self.assertTrue(any("PREPAR" in t.upper() for t in texts), f"No PREPARADO badge in {texts}")

    def test_wave20_victory_skips_useless_level_up_screen(self):
        with tempfile.TemporaryDirectory() as td:
            app = self.App(
                save_path=Path(td) / "matches.json",
                rng=random.Random(1),
                auto_run=False,
            )
            app.campaign.wave_number = 20
            app.campaign.player.atk = 500
            app.campaign.player.speed = 50
            app.campaign.player.xp = 19  # Would trigger level up
            app.current_state = app.criar_batalha()

            self._step(app, 1, pressed=(self.pyxel.KEY_SPACE,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self._step(app, 120)

            self.assertIsInstance(app.current_state, self.VictoryScene)
            self.assertTrue(app.campaign.campaign_completed)

    def test_menu_offers_nova_partida_when_battle_is_suspended(self):
        class AlwaysFleeRng(random.Random):
            def randint(self, a, b):
                return a

        with tempfile.TemporaryDirectory() as td:
            app = self.App(
                save_path=Path(td) / "matches.json",
                rng=AlwaysFleeRng(1),
                auto_run=False,
            )
            app.campaign.wave_number = 7
            app.campaign.player.gold = 99
            b1 = app.campaign.create_battle()
            app.campaign.suspend_battle(b1)
            app.current_state = app._criar_menu()

            self.pyxel.reset_frame()
            app.draw()
            texts = [c[3] for c in self.pyxel._draw_calls if c[0] == "text"]
            self.assertIn("CONTINUAR", texts)
            self.assertIn("NOVA PARTIDA", texts)

            # Select NOVA PARTIDA (down once from CONTINUAR) and confirm
            self._step(app, 1, pressed=(self.pyxel.KEY_DOWN,))
            self._step(app, 1, pressed=(self.pyxel.KEY_RETURN,))
            self._step(app, self.TRANSITION_FRAMES + 1)

            self.assertIsInstance(app.current_state, self.BattleScene)
            self.assertEqual(app.campaign.wave_number, 1)
            self.assertEqual(app.campaign.player.gold, 0)
            self.assertIsNot(app.current_state.engine, b1)

    def test_shop_has_no_dead_totem_slot_and_shows_player_hp(self):
        self.assertEqual(self.ShopScene.SLOTS, ("arma", "armadura"))
        from return_game.core.campaign import ShopSession
        from return_game.core.models import Player

        p = Player()
        p.hp = 17
        sh = self.ShopScene(p, ShopSession(5), lambda *a: None, lambda: None)
        self.pyxel.reset_frame()
        sh.draw()
        texts = [c[3] for c in self.pyxel._draw_calls if c[0] == "text"]
        self.assertFalse(any("TOTEM:" in t for t in texts))
        self.assertTrue(any("17/30" in t for t in texts), f"HP not shown in shop: {texts}")

    def test_hp_bar_minimum_width_and_item_menu_no_border_overlap(self):
        with tempfile.TemporaryDirectory() as td:
            app = self.App(
                save_path=Path(td) / "matches.json",
                rng=random.Random(1),
                auto_run=False,
            )
            bs = app.criar_batalha()

            # 1 HP out of 200 must still draw >= 1px bar
            self.pyxel.reset_frame()
            bs._desenhar_barra_hp(10, 10, 114, 1, 200, 11)
            fill_rects = [c for c in self.pyxel._draw_calls if c[0] == "rect"]
            self.assertGreaterEqual(fill_rects[1][3], 1)

            # 0 HP draws 0px bar
            self.pyxel.reset_frame()
            bs._desenhar_barra_hp(10, 10, 114, 0, 200, 11)
            fill_rects = [c for c in self.pyxel._draw_calls if c[0] == "rect"]
            self.assertEqual(fill_rects[1][3], 0)

            # Item menu ESC: VOLTAR must not touch box bottom border (y=237)
            bs.waiting_player_action = True
            bs.waiting_item_menu = True
            self.pyxel.reset_frame()
            bs.draw()
            esc_texts = [c for c in self.pyxel._draw_calls if c[0] == "text" and "ESC" in c[3]]
            self.assertTrue(esc_texts)
            for _, _, y, _, _ in esc_texts:
                self.assertLess(y + 5, 237, f"ESC text y={y}..{y+5} overlaps border at y=237")

    def test_titles_centered_and_double_level_up_shows_sequential_levels(self):
        from return_game.core.models import Player, WaveOutcome

        # GameOver centered on 160px
        self.pyxel.reset_frame()
        self.GameOverScene().draw()
        go_title = [c for c in self.pyxel._draw_calls if c[0] == "text" and c[3] == "GAME OVER"][0]
        self.assertEqual(go_title[1], (160 - len("GAME OVER") * 4) // 2)

        # Victory centered on 160px
        self.pyxel.reset_frame()
        self.VictoryScene().draw()
        vic_title = [c for c in self.pyxel._draw_calls if c[0] == "text" and c[3] == "VITORIA"][0]
        self.assertEqual(vic_title[1], (160 - len("VITORIA") * 4) // 2)

        # WaveComplete centered on 160px
        outcome = WaveOutcome(wave=15, encounter={"tier": 3, "category": "CHEFE", "archetype": "DUELISTA", "pattern": ()})
        self.pyxel.reset_frame()
        self.WaveCompleteScene(outcome, lambda o: None).draw()
        wc_title = [c for c in self.pyxel._draw_calls if c[0] == "text" and "ONDA 15 VENCIDA" in c[3]][0]
        self.assertEqual(wc_title[1], (160 - len(wc_title[3]) * 4) // 2)

        # Double LevelUp: player already level 3 with 2 pending -> first screen shows Nivel 2, centered on 320px
        p = Player()
        p.level = 3
        self.pyxel.reset_frame()
        self.LevelUpScene(p, 2, outcome, lambda *a: None).draw()
        lu_title = [c for c in self.pyxel._draw_calls if c[0] == "text" and "LEVEL UP!" in c[3]][0]
        self.assertIn("Nivel 2", lu_title[3])
        self.assertEqual(lu_title[1], (320 - len(lu_title[3]) * 4) // 2)


if __name__ == "__main__":
    unittest.main()
