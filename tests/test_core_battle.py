import random
import sys
import unittest

from return_game.core import config
from return_game.core.battle import (
    BattleEngine,
    aplicar_dano,
    build_turn_order,
    calcular_cura,
    calcular_dano,
    calcular_dano_bruto,
    desequipar_item,
    equipar_item,
    gerar_loot,
    usar_item_do_inventario,
)
from return_game.core.campaign import gerar_encontro
from return_game.core.models import Enemy, Item, Player


class TestCoreIsolation(unittest.TestCase):
    def test_core_modules_do_not_import_pyxel_or_pil(self):
        core_mods = [name for name in sys.modules if name.startswith("return_game.core")]
        self.assertTrue(core_mods)
        self.assertNotIn("pyxel", sys.modules)
        self.assertNotIn("PIL", sys.modules)


class TestCombatRules(unittest.TestCase):
    def test_turn_order_uses_speed_then_luck(self):
        fast = Player({**config.PLAYER_BASE_STATS, "speed": 6, "luck": 1})
        slow = Enemy({**config.ENEMY_BASE_STATS, "speed": 3, "luck": 10})
        self.assertEqual(build_turn_order([slow, fast]), [fast, slow])

        tie_low_luck = Enemy({**config.ENEMY_BASE_STATS, "speed": 5, "luck": 2})
        tie_high_luck = Player({**config.PLAYER_BASE_STATS, "speed": 5, "luck": 8})
        self.assertEqual(build_turn_order([tie_low_luck, tie_high_luck]), [tie_high_luck, tie_low_luck])

    def test_damage_formula_defense_and_counterattack(self):
        attacker = Player({**config.PLAYER_BASE_STATS, "atk": 10})
        defender = Enemy({**config.ENEMY_BASE_STATS, "hp": 30, "max_hp": 30, "def_": 10})
        # 10 * 10 / (10 + 10) = 5
        self.assertEqual(calcular_dano_bruto(attacker, defender), 5)

        defender.defendendo = True
        dano = calcular_dano(attacker, defender)
        # 5 * 0.5 = 2.5 -> floor(2.5 + 0.5) = 3
        self.assertEqual(dano, 3)
        self.assertEqual(defender.hp, 27)
        self.assertFalse(defender.defendendo)
        self.assertTrue(defender.contra_ataque)

        # Counterattack applies 1.5x and is consumed
        target = Player({**config.PLAYER_BASE_STATS, "hp": 30, "max_hp": 30, "def_": 0})
        defender.atk = 10
        dano_contra = calcular_dano(defender, target)
        self.assertEqual(dano_contra, 15)
        self.assertFalse(defender.contra_ataque)

    def test_apply_damage_clamps_to_remaining_hp(self):
        target = Enemy({**config.ENEMY_BASE_STATS, "hp": 4, "max_hp": 18})
        dealt = aplicar_dano(target, 99)
        self.assertEqual(dealt, 4)
        self.assertEqual(target.hp, 0)

    def test_heal_clamps_to_max_hp_and_blocks_dead(self):
        p = Player({**config.PLAYER_BASE_STATS, "hp": 25, "max_hp": 30})
        pocao = Item.from_catalog("pocao")
        self.assertEqual(calcular_cura(pocao, p), 5)

        p.hp = 0
        self.assertEqual(calcular_cura(pocao, p), 0)

    def test_equip_unequip_and_consumables(self):
        p = Player()
        espada = Item.from_catalog("espada_curta")
        machado = Item.from_catalog("machado")
        p.inventory.extend([espada, machado])

        ok, msg, eff = usar_item_do_inventario(p, espada)
        self.assertTrue(ok)
        self.assertIs(p.equipamentos["arma"], espada)
        self.assertEqual(p.ataque_total(), config.PLAYER_BASE_STATS["atk"] + 2)
        self.assertNotIn(espada, p.inventory)

        ok, _, _ = usar_item_do_inventario(p, machado)
        self.assertTrue(ok)
        self.assertIs(p.equipamentos["arma"], machado)
        self.assertIn(espada, p.inventory)

        ok, _ = desequipar_item(p, "arma")
        self.assertTrue(ok)
        self.assertIsNone(p.equipamentos["arma"])
        self.assertIn(machado, p.inventory)

        ok, _ = equipar_item(p, Item.from_catalog("pocao"))
        self.assertFalse(ok)


class TestBattleEngine(unittest.TestCase):
    def test_full_headless_battle_victory(self):
        rng = random.Random(7)
        p = Player({**config.PLAYER_BASE_STATS, "atk": 20, "speed": 10})
        enc = gerar_encontro(1, rng=rng)
        engine = BattleEngine(p, wave_number=1, encounter_stats=enc, rng=rng)

        engine.start_round()
        self.assertEqual(engine.round_number, 1)
        self.assertIs(engine.next_actor(), p)

        step = engine.player_attack()
        self.assertEqual(step.kind, "attack")
        self.assertGreater(step.damage, 0)
        self.assertTrue(engine.is_victory() or engine.enemy.esta_vivo())

        while not engine.is_victory() and not engine.is_defeat():
            if not engine.round_active:
                engine.start_round()
            actor = engine.next_actor()
            if actor is None:
                engine.end_round()
                continue
            if actor is p:
                engine.player_attack()
                engine.advance_turn()
            else:
                engine.step_enemy()
                engine.advance_turn()

        self.assertTrue(engine.is_victory())
        outcome = engine.resolve_victory()
        self.assertEqual(outcome.wave, 1)
        self.assertGreater(outcome.xp, 0)
        self.assertEqual(outcome.gold, config.GOLD_REWARDS["COMUM"][1])
        self.assertEqual(p.gold, outcome.gold)

    def test_enemy_pattern_and_player_item_does_not_consume_turn(self):
        p = Player({**config.PLAYER_BASE_STATS, "hp": 15, "max_hp": 30, "speed": 10})
        p.inventory.append(Item.from_catalog("pocao"))
        enc = gerar_encontro(5, rng=random.Random(1))  # Colosso: PREPARAR -> GOLPE_FORTE -> ...
        engine = BattleEngine(p, wave_number=5, encounter_stats=enc, rng=random.Random(1))

        engine.start_round()
        self.assertIs(engine.next_actor(), p)

        step_item = engine.player_use_item(0)
        self.assertTrue(step_item.ok)
        self.assertEqual(step_item.kind, "heal")
        self.assertFalse(step_item.consumes_turn)
        self.assertEqual(p.hp, 25)
        self.assertEqual(engine.item_uses, 1)
        # Still player's turn
        self.assertIs(engine.next_actor(), p)

        step_def = engine.player_defend()
        self.assertEqual(step_def.kind, "defense")
        self.assertTrue(p.defendendo)
        engine.advance_turn()

        self.assertIs(engine.next_actor(), engine.enemy)
        step_enemy = engine.step_enemy()
        self.assertEqual(step_enemy.kind, "prepare")
        self.assertTrue(engine.enemy.preparado)
        self.assertIn("PREPAR", step_enemy.message.upper())
        self.assertIn(step_enemy.message, engine.battle_log)
        engine.advance_turn()

    def test_flee_uses_injected_rng(self):
        p = Player({**config.PLAYER_BASE_STATS, "speed": 20, "luck": 20})
        enc = gerar_encontro(1, rng=random.Random(1))

        class AlwaysLowRng:
            def randint(self, a, b):
                return a

        class AlwaysHighRng:
            def randint(self, a, b):
                return b

        eng_ok = BattleEngine(p, wave_number=1, encounter_stats=enc, rng=AlwaysLowRng())
        eng_ok.start_round()
        res_ok = eng_ok.player_flee()
        self.assertEqual(res_ok.kind, "fled")
        self.assertTrue(res_ok.ok)
        # Successful flee pauses the battle without consuming a turn or inflating turn_actions
        self.assertEqual(eng_ok.turn_actions, 0)

        eng_fail = BattleEngine(p, wave_number=1, encounter_stats=enc, rng=AlwaysHighRng())
        eng_fail.start_round()
        res_fail = eng_fail.player_flee()
        self.assertEqual(res_fail.kind, "flee_failed")
        self.assertFalse(res_fail.ok)
        self.assertEqual(eng_fail.turn_actions, 1)

    def test_player_only_exposes_equippable_slots(self):
        p = Player()
        self.assertEqual(set(p.equipamentos.keys()), {"arma", "armadura"})
        ok, msg = desequipar_item(p, "totem")
        self.assertFalse(ok)
        self.assertEqual(msg, "SLOT INVALIDO")

    def test_gerar_loot_deterministic_with_rng(self):
        e = Enemy(gerar_encontro(1, rng=random.Random(3)))
        p = Player()
        itens_a, xp_a = gerar_loot(e, p, rng=random.Random(99))
        itens_b, xp_b = gerar_loot(e, p, rng=random.Random(99))
        self.assertEqual([i.item_id for i in itens_a], [i.item_id for i in itens_b])
        self.assertEqual(xp_a, xp_b)

    def test_loot_respects_tier_progression_and_run_limits(self):
        # Tier 1 enemies must never drop Tier 2/3 items (machado, armadura_ferro, totems)
        rng = random.Random(1234)
        e1 = Enemy(gerar_encontro(1, rng=rng))
        p = Player({**config.PLAYER_BASE_STATS, "luck": 15})
        seen_t1 = set()
        for _ in range(500):
            dropped, _ = gerar_loot(e1, p, rng=rng)
            seen_t1.update(it.item_id for it in dropped)
        self.assertNotIn("machado", seen_t1)
        self.assertNotIn("armadura_ferro", seen_t1)
        self.assertNotIn("totem_vitalidade", seen_t1)
        self.assertNotIn("totem_furia", seen_t1)

        # Tier 3 enemies must not drop run-limited shop-only totem_furia repeatedly
        e12 = Enemy(gerar_encontro(12, rng=rng))
        seen_t3 = set()
        for _ in range(500):
            dropped, _ = gerar_loot(e12, p, rng=rng)
            seen_t3.update(it.item_id for it in dropped)
        self.assertIn("totem_vitalidade", seen_t3)
        self.assertNotIn("totem_furia", seen_t3)

    def test_totem_vitalidade_heals_percentage_of_max_hp(self):
        p = Player({**config.PLAYER_BASE_STATS, "hp": 10, "max_hp": 60})
        totem = Item.from_catalog("totem_vitalidade")
        self.assertIsNotNone(totem.percentual_cura)
        # 50% of 60 max HP = 30 HP (scales better than fixed 20 HP pocao_grande)
        self.assertEqual(calcular_cura(totem, p), 30)

    def test_player_defend_blocks_redundant_guard_without_wasting_turn(self):
        p = Player({**config.PLAYER_BASE_STATS, "speed": 10})
        enc = gerar_encontro(1, rng=random.Random(1))
        eng = BattleEngine(p, 1, enc, rng=random.Random(1))
        eng.start_round()

        first = eng.player_defend()
        self.assertTrue(first.ok)
        self.assertTrue(first.consumes_turn)
        self.assertTrue(p.defendendo)

        second = eng.player_defend()
        self.assertFalse(second.ok)
        self.assertFalse(second.consumes_turn)
        self.assertEqual(eng.turn_actions, 1)

    def test_attacking_lowers_attackers_own_guard_for_player_and_enemy(self):
        # Player defends on R1, then attacks on R2 -> guard must drop when attacking
        p = Player({**config.PLAYER_BASE_STATS, "speed": 10})
        enc = gerar_encontro(6, rng=random.Random(1))
        enc["archetype"] = "GUARDIAO"
        enc["name"] = "GUARDIAO"
        enc["pattern"] = config.PATTERNS["GUARDIAO"]  # DEFENDER, ATACAR, ATACAR
        eng = BattleEngine(p, 6, enc, rng=random.Random(1))

        eng.start_round()
        eng.player_defend()
        eng.advance_turn()
        eng.step_enemy()  # GUARDIAO defends
        eng.advance_turn()
        eng.end_round()
        self.assertTrue(p.defendendo)
        self.assertTrue(eng.enemy.defendendo)

        # Next round: Player attacks -> player's own guard drops immediately
        eng.start_round()
        eng.player_attack()
        self.assertFalse(p.defendendo)
        eng.advance_turn()
        # Enemy attacks while it was defending? Wait: Player already broke enemy guard above,
        # so test enemy attacking while still defending separately:
        eng.end_round()

        p2 = Player({**config.PLAYER_BASE_STATS, "speed": 1})
        enc2 = dict(enc, speed=10)
        eng2 = BattleEngine(p2, 6, enc2, rng=random.Random(1))
        eng2.start_round()
        eng2.step_enemy()  # GUARDIAO defends
        eng2.advance_turn()
        eng2.player_defend()  # Player defends instead of hitting GUARDIAO
        eng2.advance_turn()
        eng2.end_round()
        self.assertTrue(eng2.enemy.defendendo)

        eng2.start_round()
        eng2.step_enemy()  # GUARDIAO attacks -> its own guard MUST drop!
        self.assertFalse(eng2.enemy.defendendo)


if __name__ == "__main__":
    unittest.main()
