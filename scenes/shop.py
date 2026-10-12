import pyxel

from data.items import ITEMS
from data.shop import SHOP_CATALOG, itens_disponiveis, preco_venda
from systems.shop import comprar, preparar, vender


class ShopState:
    TABS = ("COMPRAR", "VENDER", "PREPARAR")

    def __init__(self, change_state, player, session, registrar_transacao):
        self.change_state = change_state
        self.player = player
        self.session = session
        self.registrar_transacao = registrar_transacao
        self.tab = 0
        self.selected = 0
        self.message = "ESCOLHA UMA OPERACAO"

    @property
    def item_ids(self):
        if self.tab == 0:
            return itens_disponiveis(self.session.onda_chefe)
        if self.tab == 1:
            return [f"inventory:{index}" for index, item in enumerate(self.player.inventory) if getattr(item, "item_id", None) in SHOP_CATALOG]
        return ["slot:arma", "slot:armadura", "slot:totem"] + [
            f"item:{index}" for index, item in enumerate(self.player.inventory)
        ]

    def _opcoes(self):
        return self.item_ids

    def _ajustar_selecao(self, opcoes=None):
        opcoes = self._opcoes() if opcoes is None else opcoes
        self.selected = max(0, min(self.selected, len(opcoes) - 1)) if opcoes else 0

    def _item_nome(self, item_id):
        if item_id.startswith("slot:"):
            slot = item_id[5:]
            item = self.player.equipamentos.get(slot)
            return f"{slot.upper()}: {item.nome}" if item is not None else f"{slot.upper()}: VAZIO"
        if item_id.startswith("inventory:"):
            item = self.player.inventory[int(item_id[10:])]
            return item.nome
        if item_id.startswith("item:"):
            item = self.player.inventory[int(item_id[5:])]
            return item.nome
        return ITEMS[item_id]["nome"]

    def _preco_texto(self, item_id):
        if self.tab == 0:
            oferta = SHOP_CATALOG[item_id]
            limite = " LIMITE" if oferta.get("limite_partida") and item_id in self.session.purchased_limits else ""
            return f"{oferta['preco_compra']}G EST:{self.session.stock[item_id]}{limite}"
        if self.tab == 1:
            item = self.player.inventory[int(item_id[10:])]
            return f"VENDA {preco_venda(item.item_id)}G"
        if item_id.startswith("slot:"):
            return "DESEQUIPAR" if self.player.equipamentos.get(item_id[5:]) is not None else "SLOT VAZIO"
        return "EQUIPAR / USAR"

    def _efeito_texto(self, item_id):
        if item_id.startswith("slot:"):
            item = self.player.equipamentos.get(item_id[5:])
            return self._efeito_item(item) if item is not None else "NENHUM EQUIPAMENTO"
        if item_id.startswith("inventory:") or item_id.startswith("item:"):
            index = int(item_id.split(":", 1)[1])
            item = self.player.inventory[index]
            return self._efeito_item(item)
        return self._efeito_item(ITEMS.get(item_id))

    def _efeito_item(self, item):
        if item is None:
            return "EFEITO DESCONHECIDO"
        if isinstance(item, dict):
            tipo = item.get("tipo")
            bonus_atk = item.get("bonus_atk", 0)
            bonus_defesa = item.get("bonus_defesa", 0)
            habilidade = item.get("habilidade")
            valor = item.get("valor", 0)
        else:
            tipo = item.tipo
            bonus_atk = getattr(item, "bonus_atk", 0)
            bonus_defesa = getattr(item, "bonus_defesa", 0)
            habilidade = getattr(item, "habilidade", None)
            valor = getattr(item, "valor", 0)
        if tipo == "arma":
            return f"ATK +{bonus_atk}"
        if tipo == "armadura":
            return f"DEF +{bonus_defesa}"
        if tipo == "cura" or habilidade == "cura":
            return f"CURA +{valor}"
        if tipo == "buff_atk" or habilidade == "buff_atk":
            return f"ATK +{valor} PERMANENTE"
        if tipo == "buff_defesa" or habilidade == "buff_defesa":
            return f"DEF +{valor} PERMANENTE"
        return str(tipo)

    def update(self):
        esquerda = pyxel.btnp(pyxel.KEY_LEFT)
        direita = pyxel.btnp(pyxel.KEY_RIGHT)
        if esquerda != direita:
            self.tab = (self.tab - 1) % len(self.TABS)
            if direita:
                self.tab = (self.tab + 2) % len(self.TABS)
            self.selected = 0
            return

        opcoes = self._opcoes()
        if opcoes:
            cima = pyxel.btnp(pyxel.KEY_UP)
            baixo = pyxel.btnp(pyxel.KEY_DOWN)
            if cima != baixo:
                self.selected = (self.selected + (-1 if cima else 1)) % len(opcoes)
            self.selected = max(0, min(self.selected, len(opcoes) - 1))
        else:
            self.selected = 0
        self._ajustar_selecao(opcoes)

        if pyxel.btnp(pyxel.KEY_C):
            self.enfrentar_chefe()
            return

        confirmou = pyxel.btnp(pyxel.KEY_SPACE) or pyxel.btnp(pyxel.KEY_RETURN) or pyxel.btnp(pyxel.KEY_Z)
        if confirmou and opcoes and 0 <= self.selected < len(opcoes):
            self.confirmar(opcoes[self.selected])

    def enfrentar_chefe(self):
        if self.session.close():
            self.change_state("BATTLE")

    def confirmar(self, opcao):
        if self.session.closed or opcao not in self._opcoes():
            self.message = "LOJA FECHADA" if self.session.closed else "SELECAO INVALIDA"
            return
        if self.tab == 0:
            ok, mensagem = comprar(self.player, self.session, opcao)
            if ok:
                self.registrar_transacao("compra", opcao, 1, SHOP_CATALOG[opcao]["preco_compra"], self.session.onda_chefe)
            self.message = mensagem
        elif self.tab == 1:
            item = self.player.inventory[int(opcao[10:])] if opcao.startswith("inventory:") else None
            item_id = item.item_id if item is not None else None
            ok, mensagem = vender(self.player, self.session, item) if item is not None else (False, "ITEM NAO ESTA NO INVENTARIO")
            if ok:
                self.registrar_transacao("venda", item_id, 1, preco_venda(item_id), self.session.onda_chefe)
            self.message = mensagem
            self._ajustar_selecao()
        else:
            if opcao.startswith("slot:"):
                ok, mensagem, _ = preparar(self.player, slot=opcao[5:], session=self.session)
            else:
                item = self.player.inventory[int(opcao[5:])]
                ok, mensagem, _ = preparar(self.player, item=item, session=self.session)
            self.message = mensagem
            self._ajustar_selecao()

    def draw(self):
        pyxel.cls(1)
        pyxel.text(4, 4, "LOJA", 10)
        pyxel.text(82, 4, f"OURO: {self.player.gold}", 10)
        pyxel.text(4, 14, "  ".join(f"[{tab}]" if index == self.tab else tab for index, tab in enumerate(self.TABS)), 7)
        opcoes = self._opcoes()
        self._ajustar_selecao(opcoes)
        if not opcoes:
            pyxel.text(8, 32, "INVENTARIO VAZIO" if self.tab == 1 else "SEM OFERTAS", 6)
        inicio = (self.selected // 3) * 3
        for index, opcao in enumerate(opcoes[inicio:inicio + 3], start=inicio):
            cor = 10 if index == self.selected else 7
            nome = self._item_nome(opcao)
            pyxel.text(6, 31 + (index - inicio) * 14, (">" if index == self.selected else " ") + nome[:18], cor)
            pyxel.text(91, 31 + (index - inicio) * 14, self._preco_texto(opcao)[:17], cor)
        if opcoes and 0 <= self.selected < len(opcoes):
            pyxel.text(6, 68, self._efeito_texto(opcoes[self.selected])[:34], 7)
        pyxel.text(6, 78, self.message[:32], 10)
        pyxel.text(6, 92, "ARROWS: NAVEGAR  L/R: ABA", 6)
        pyxel.text(6, 102, "ENTER: CONFIRMAR", 6)
        pyxel.text(88, 102, "C: CHEFE", 6)
        if self.session.closed:
            pyxel.text(6, 113, "LOJA FECHADA", 8)
