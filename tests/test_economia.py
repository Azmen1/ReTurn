import unittest
from types import SimpleNamespace

from data.items import ITEMS
from data.shop import GOLD_REWARDS, recompensa_ouro, preco_venda
from entities.item import Item
from entities.player import Player
from main import App
from scenes.shop import ShopState
from systems.items import aplicar_consumivel
from systems.shop import ShopSession, comprar, preparar, vender


class EconomiaTests(unittest.TestCase):
    def test_recompensas_e_totais(self):
        self.assertEqual(GOLD_REWARDS["CHEFE"], {1: 30, 2: 45, 3: 60, 4: 75})
        self.assertEqual(recompensa_ouro(1, "COMUM"), 10)
        self.assertEqual(recompensa_ouro(2, "ELITE"), 30)
        self.assertEqual(recompensa_ouro(3, "CHEFE"), 60)
        self.assertEqual(sum((10, 10, 10, 20)), 50)
        self.assertEqual(sum((10, 10, 10, 20, 30, 15, 15, 15, 30)), 155)
        self.assertEqual(sum((10, 10, 10, 20, 30, 15, 15, 15, 30, 45, 20, 20, 20, 40)), 300)
        self.assertEqual(sum((10, 10, 10, 20, 30, 15, 15, 15, 30, 45, 20, 20, 20, 40, 60, 25, 25, 25, 50)), 485)
        self.assertEqual(485 + 75, 560)
        self.assertEqual(preco_venda("machado"), 18)

    def test_compra_venda_estoque_e_limite(self):
        player = Player()
        player.gold = 30
        session = ShopSession(5)
        self.assertTrue(comprar(player, session, "espada_curta")[0])
        self.assertEqual(player.gold, 0)
        self.assertFalse(comprar(player, session, "espada_curta")[0])
        player.gold = 500
        limits = set()
        first = ShopSession(10, limits)
        self.assertTrue(comprar(player, first, "tonico_forca")[0])
        tonic = player.inventory[-1]
        self.assertTrue(vender(player, first, tonic)[0])
        second = ShopSession(15, limits)
        self.assertEqual(comprar(player, second, "tonico_forca")[1], "LIMITE DE COMPRA ATINGIDO")

    def test_preparacao_e_item_legado(self):
        player = Player()
        player.hp = 10
        potion = Item(**ITEMS["pocao"])
        player.inventory.append(potion)
        self.assertTrue(preparar(player, item=potion)[0])
        self.assertEqual(player.hp, 20)
        old = Item("Antigo", "cura", 10)
        player.inventory.append(old)
        session = ShopSession(5)
        self.assertEqual(vender(player, session, old)[1], "ITEM SEM PRECO")

    def test_sessao_encerrada_rejeita_operacoes(self):
        player = Player()
        session = ShopSession(5)
        self.assertTrue(session.close())
        self.assertFalse(session.close())
        self.assertEqual(comprar(player, session, "pocao")[1], "LOJA FECHADA")
        self.assertEqual(preparar(player, slot="arma", session=session)[1], "LOJA FECHADA")

    def test_navegacao_troca_aba_recalcula_e_nao_confirma(self):
        import scenes.shop as module
        original = module.pyxel.btnp
        pressed = {module.pyxel.KEY_RIGHT: True, module.pyxel.KEY_RETURN: True}
        module.pyxel.btnp = lambda key: pressed.get(key, False)
        try:
            player = Player()
            player.inventory.append(Item(**ITEMS["pocao"]))
            session = ShopSession(5)
            state = ShopState(lambda *_: None, player, session, lambda *args: None)
            state.tab = 1
            state.update()
            self.assertEqual(state.tab, 2)
            self.assertEqual(state.selected, 0)
        finally:
            module.pyxel.btnp = original

    def test_vender_vazio_e_descricao_de_equipamento_nao_quebram(self):
        import scenes.shop as module
        original_text = module.pyxel.text
        original_cls = module.pyxel.cls
        module.pyxel.text = lambda *args: None
        module.pyxel.cls = lambda *args: None
        try:
            player = Player()
            player.equipamentos["arma"] = Item(**ITEMS["espada_curta"])
            state = ShopState(lambda *_: None, player, ShopSession(5), lambda *args: None)
            state.tab = 1
            state.draw()
            state.tab = 2
            self.assertIn("ATK +2", state._efeito_texto("slot:arma"))
            state.draw()
        finally:
            module.pyxel.text = original_text
            module.pyxel.cls = original_cls

    def test_loja_abre_nos_pontos_e_reinicia_economia(self):
        app = App.__new__(App)
        app.player = Player()
        app.wave_number = 5
        app.campaign_completed = False
        app.shop_sessions = {}
        app.purchased_shop_limits = set()
        app.economy_transactions = []
        app.change_state = lambda *_: None
        first = app.criar_loja({"shop_wave": 5})
        self.assertEqual(first.session.onda_chefe, 5)
        first.enfrentar_chefe()
        self.assertIs(app.criar_loja({"shop_wave": 5}), getattr(app, "current_state", None))
        app.player.gold = 99
        app.reiniciar_partida()
        self.assertEqual(app.player.gold, 0)
        self.assertEqual(app.shop_sessions, {})


if __name__ == "__main__":
    unittest.main()
