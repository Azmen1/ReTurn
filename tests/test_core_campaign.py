import json
import random
import tempfile
import unittest
from pathlib import Path

from return_game.core import config
from return_game.core.battle import BattleEngine
from return_game.core.campaign import (
    Campaign,
    ShopSession,
    aplicar_pontos_nivel,
    comprar,
    gerar_encontro,
    preparar,
    vender,
    verificar_level_up,
    xp_necessario,
)
from return_game.core.models import Item, Player


class TestProgressionAndShop(unittest.TestCase):
    def test_all_20_waves_generate_valid_encounters(self):
        rng = random.Random(42)
        for wave in range(1, config.TOTAL_WAVES + 1):
            enc = gerar_encontro(wave, rng=rng)
            self.assertEqual(enc["wave"], wave)
            self.assertGreaterEqual(enc["hp"], 1)
            self.assertGreaterEqual(enc["atk"], 1)
            self.assertGreaterEqual(enc["xp_reward"], 1)
            if wave in config.BOSS_DEFINITIONS:
                self.assertEqual(enc["category"], "CHEFE")
                self.assertEqual(enc["name"], config.BOSS_DEFINITIONS[wave]["name"])

        with self.assertRaises(ValueError):
            gerar_encontro(0)
        with self.assertRaises(ValueError):
            gerar_encontro(21)

    def test_waves_16_to_20_continue_scaling_without_plateau(self):
        from return_game.core.campaign import _interpolar, _referencias_por_onda

        refs = _referencias_por_onda()
        w16 = _interpolar(refs, 16)
        w18 = _interpolar(refs, 18)
        w20 = _interpolar(refs, 20)
        self.assertGreater(w18["hp"], w16["hp"])
        self.assertGreater(w20["hp"], w18["hp"])
        self.assertGreater(w20["atk"], w16["atk"])

    def test_xp_scales_monotonically_with_wave_and_category(self):
        # Elites and bosses give at least as much XP as preceding common waves
        xp_w1 = gerar_encontro(1, rng=random.Random(1))["xp_reward"]
        xp_w4 = gerar_encontro(4, rng=random.Random(1))["xp_reward"]
        xp_w5 = gerar_encontro(5, rng=random.Random(1))["xp_reward"]
        xp_w20 = gerar_encontro(20, rng=random.Random(1))["xp_reward"]
        self.assertLess(xp_w1, xp_w4)
        self.assertLessEqual(xp_w4, xp_w5)
        self.assertGreater(xp_w20, xp_w5)

    def test_level_up_and_apply_points(self):
        p = Player()
        p.xp = xp_necessario(1) + xp_necessario(2)
        gained = verificar_level_up(p)
        self.assertEqual(gained, 2)
        self.assertEqual(p.level, 3)

        aplicar_pontos_nivel(p, {"hp": 1, "atk": 1, "def_": 1, "speed": 0, "luck": 0})
        self.assertEqual(p.max_hp, config.PLAYER_BASE_STATS["max_hp"] + 5)
        self.assertEqual(p.hp, config.PLAYER_BASE_STATS["hp"] + 5)
        self.assertEqual(p.atk, config.PLAYER_BASE_STATS["atk"] + 1)
        self.assertEqual(p.def_, config.PLAYER_BASE_STATS["def_"] + 1)

    def test_shop_buy_sell_prepare_and_limits(self):
        p = Player()
        p.gold = 300
        limits = set()
        session = ShopSession(10, limits)

        ok, _ = comprar(p, session, "tonico_forca")
        self.assertTrue(ok)
        self.assertIn("tonico_forca", limits)
        self.assertEqual(p.gold_spent, 90)

        # Next shop still enforces run limit
        session2 = ShopSession(15, limits)
        ok2, msg2 = comprar(p, session2, "tonico_forca")
        self.assertFalse(ok2)
        self.assertEqual(msg2, "LIMITE DE COMPRA ATINGIDO")

        # Sell item from inventory
        ok_buy, _ = comprar(p, session, "espada_curta")
        self.assertTrue(ok_buy)
        espada = next(i for i in p.inventory if i.item_id == "espada_curta")
        ok_sell, _ = vender(p, session, espada)
        self.assertTrue(ok_sell)
        self.assertEqual(p.gold_from_sales, config.preco_venda("espada_curta"))

        # Prepare (equip + unequip)
        machado = Item.from_catalog("machado")
        p.inventory.append(machado)
        ok_prep, _, _ = preparar(p, session, item=machado)
        self.assertTrue(ok_prep)
        self.assertIs(p.equipamentos["arma"], machado)
        ok_un, _, _ = preparar(p, session, slot="arma")
        self.assertTrue(ok_un)
        self.assertIsNone(p.equipamentos["arma"])


class TestCampaignLifecycle(unittest.TestCase):
    def test_full_20_wave_campaign_victory_and_persistence(self):
        with tempfile.TemporaryDirectory() as td:
            save_file = Path(td) / "matches.json"
            campaign = Campaign(save_path=save_file, rng=random.Random(10))
            campaign.player.atk = 500  # Guarantee fast victory across all 20 waves
            campaign.player.speed = 50

            for wave in range(1, config.TOTAL_WAVES + 1):
                self.assertEqual(campaign.wave_number, wave)
                battle = campaign.create_battle()
                self.assertIsInstance(battle, BattleEngine)
                battle.start_round()
                battle.player_attack()
                self.assertTrue(battle.is_victory())

                outcome = battle.resolve_victory()
                campaign.complete_wave(outcome)
                self.assertTrue(outcome.finalizado)

                if wave in (4, 9, 14, 19):
                    self.assertTrue(outcome.abrir_loja)
                    self.assertEqual(outcome.shop_wave, wave + 1)
                    sess = campaign.open_shop(wave + 1, outcome)
                    self.assertIsNotNone(sess)
                    sess.fechar()

            self.assertTrue(campaign.campaign_completed)
            self.assertTrue(campaign.match_closed)
            self.assertIsNotNone(campaign.last_match_summary)
            self.assertEqual(campaign.last_match_summary.result, "VITORIA")
            self.assertEqual(campaign.last_match_summary.waves_won, 20)

            saved = json.loads(save_file.read_text(encoding="utf-8"))
            self.assertIsInstance(saved, list)
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0]["result"], "VITORIA")
            self.assertEqual(len(saved[0]["encounters"]), 20)

    def test_defeat_and_corrupted_non_list_save_file_recovery(self):
        with tempfile.TemporaryDirectory() as td:
            save_file = Path(td) / "matches.json"
            save_file.write_text('{"corrupted": true}', encoding="utf-8")

            campaign = Campaign(save_path=save_file, rng=random.Random(1))
            battle = campaign.create_battle()
            campaign.player.hp = 0
            summary = campaign.record_defeat(battle)

            self.assertEqual(summary.result, "DERROTA")
            self.assertTrue(campaign.match_closed)

            saved = json.loads(save_file.read_text(encoding="utf-8"))
            self.assertIsInstance(saved, list)
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0]["result"], "DERROTA")

    def test_suspend_and_resume_battle(self):
        with tempfile.TemporaryDirectory() as td:
            campaign = Campaign(save_path=Path(td) / "matches.json", rng=random.Random(2))
            b1 = campaign.create_battle()
            campaign.suspend_battle(b1)
            self.assertTrue(campaign.has_suspended_battle)
            b2 = campaign.create_battle()
            self.assertIs(b1, b2)
            self.assertFalse(campaign.has_suspended_battle)


if __name__ == "__main__":
    unittest.main()
