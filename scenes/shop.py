import textwrap

import pyxel

from data.items import ITEMS
from data.shop import SHOP_CATALOG, itens_disponiveis, preco_venda
from entities.item import Item
from systems.shop import comprar, preparar, vender
from systems.backgrounds import desenhar_fundo

class ShopState:
    TABS = ("COMPRAR", "VENDER", "PREPARAR")
    SLOTS = ("arma", "armadura", "totem")
    ITEMS_PER_PAGE = 3

    def __init__(
        self,
        change_state,
        player,
        session,
        registrar_transacao,
    ):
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
            return [
                f"inventory:{index}"
                for index, item in enumerate(self.player.inventory)
                if getattr(item, "item_id", None) in SHOP_CATALOG
            ]

        return [
            f"slot:{slot}"
            for slot in self.SLOTS
        ] + [
            f"item:{index}"
            for index in range(len(self.player.inventory))
        ]

    def _opcoes(self):
        # O comando para enfrentar o chefe fica fora da lista.
        return self.item_ids

    def _ajustar_selecao(self, opcoes):
        self.selected = max(
            0,
            min(self.selected, len(opcoes) - 1),
        )

    def _item(self, opcao):
        if opcao.startswith("slot:"):
            return self.player.equipamentos.get(opcao[5:])

        if opcao.startswith(("inventory:", "item:")):
            index = opcao.split(":", 1)[1]

            if (
                index.isdigit()
                and int(index) < len(self.player.inventory)
            ):
                return self.player.inventory[int(index)]

            return None

        dados = ITEMS.get(opcao)

        return Item(**dados) if dados is not None else None

    def _item_nome(self, opcao):
        item = self._item(opcao)

        if opcao.startswith("slot:"):
            slot = opcao[5:].upper()

            if item is not None:
                return f"DESEQUIPAR {slot}"

            return f"{slot}: VAZIO"

        if item is not None:
            return item.nome

        return "ITEM INDISPONIVEL"

    def _preco_texto(self, opcao):
        if self.tab == 0:
            oferta = SHOP_CATALOG[opcao]

            if (
                oferta.get("limite_partida")
                and opcao in self.session.purchased_limits
            ):
                return "LIMITE/RUN"

            estoque = self.session.stock[opcao]

            if estoque == 0:
                return "ESGOTADO"

            return f"{oferta['preco_compra']}G x{estoque}"

        if self.tab == 1:
            item = self._item(opcao)

            if item is not None:
                return f"+{preco_venda(item.item_id)}G"

            return "--"

        if opcao.startswith("slot:"):
            if self._item(opcao) is not None:
                return "RETIRAR"

            return "--"

        item = self._item(opcao)

        if item and item.tipo in ("arma", "armadura"):
            return "EQUIPAR"

        return "USAR"

    def _efeito_texto(self, opcao):
        # Usa os atributos da instancia do inventario.
        item = self._item(opcao)

        if item is None:
            if opcao.startswith("slot:"):
                return "SEM EQUIPAMENTO"

            return "SEM ITEM"

        if item.tipo == "arma":
            return f"ATK +{item.bonus_atk} EQUIPADO"

        if item.tipo == "armadura":
            return f"DEF +{item.bonus_defesa} EQUIPADO"

        efeito = (
            item.habilidade
            if item.tipo == "totem"
            else item.tipo
        )

        if efeito == "cura":
            if item.percentual_cura is not None:
                percentual = item.percentual_cura * 100
                return f"CURA {percentual:g}% HP MAX"

            return f"CURA ATE {item.valor} HP"

        if efeito == "buff_atk":
            return f"ATK +{item.valor} PERMANENTE"

        if efeito == "buff_defesa":
            return f"DEF +{item.valor} PERMANENTE"

        return "EFEITO NAO DISPONIVEL"

    def enfrentar_chefe(self):
        if self.session.fechar():
            self.change_state("BATTLE")

    def update(self):
        if self.session.closed:
            return

        esquerda = pyxel.btnp(pyxel.KEY_LEFT)
        direita = pyxel.btnp(pyxel.KEY_RIGHT)

        if esquerda or direita:
            if esquerda != direita:
                deslocamento = 1 if direita else -1

                self.tab = (
                    self.tab + deslocamento
                ) % len(self.TABS)

                self.selected = 0

            self._ajustar_selecao(self._opcoes())

            # Nao executar outra operacao no frame de troca.
            return

        if pyxel.btnp(pyxel.KEY_C):
            self.enfrentar_chefe()
            return

        opcoes = self._opcoes()
        self._ajustar_selecao(opcoes)

        if not opcoes:
            return

        cima = pyxel.btnp(pyxel.KEY_UP)
        baixo = pyxel.btnp(pyxel.KEY_DOWN)

        if cima != baixo:
            deslocamento = 1 if baixo else -1

            self.selected = (
                self.selected + deslocamento
            ) % len(opcoes)

        # Sem hold/repeat: uma operacao por pressionamento.
        confirmou = (
            pyxel.btnp(pyxel.KEY_SPACE)
            or pyxel.btnp(pyxel.KEY_RETURN)
            or pyxel.btnp(pyxel.KEY_Z)
        )

        if confirmou:
            self.confirmar(opcoes[self.selected])

    def confirmar(self, opcao):
        if self.session.closed:
            self.message = "LOJA FECHADA"
            return

        if opcao not in self._opcoes():
            self.message = "SELECAO INVALIDA"
            return

        if self.tab == 0:
            ok, self.message = comprar(
                self.player,
                self.session,
                opcao,
            )

            if ok:
                self.registrar_transacao(
                    "compra",
                    opcao,
                    1,
                    SHOP_CATALOG[opcao]["preco_compra"],
                    self.session.onda_chefe,
                )

        elif self.tab == 1:
            item = self._item(opcao)

            ok, self.message = vender(
                self.player,
                self.session,
                item,
            )

            if ok:
                self.registrar_transacao(
                    "venda",
                    item.item_id,
                    1,
                    preco_venda(item.item_id),
                    self.session.onda_chefe,
                )

        elif opcao.startswith("slot:"):
            _, self.message, _ = preparar(
                self.player,
                self.session,
                slot=opcao[5:],
            )

        else:
            _, self.message, _ = preparar(
                self.player,
                self.session,
                item=self._item(opcao),
            )

        self._ajustar_selecao(self._opcoes())

    def draw(self):
        desenhar_fundo("loja", 160, 120)
        pyxel.text(4, 3, f"LOJA {self.session.onda_chefe}", 10)
        pyxel.text(88, 3, f"OURO:{self.player.gold}"[:17], 10)

        abas = " ".join(
            f"[{tab}]" if index == self.tab else tab
            for index, tab in enumerate(self.TABS)
        )

        pyxel.text(4, 12, abas, 7)

        for index, slot in enumerate(self.SLOTS):
            item = self.player.equipamentos.get(slot)
            nome = item.nome if item is not None else "VAZIO"

            pyxel.text(4, 21 + index * 8, f"{slot.upper()}: {nome}"[:38], 6)

        opcoes = self._opcoes()
        self._ajustar_selecao(opcoes)

        inicio = (self.selected // self.ITEMS_PER_PAGE) * self.ITEMS_PER_PAGE

        if not opcoes:
            pyxel.text(6, 49, "NENHUM ITEM PARA VENDER", 6)

        pagina_opcoes = opcoes[inicio:inicio + self.ITEMS_PER_PAGE]

        for index, opcao in enumerate(pagina_opcoes, start=inicio):
            selecionado = index == self.selected
            cor = 10 if selecionado else 7
            y = 49 + (index - inicio) * 9

            preco = self._preco_texto(opcao)
            x_preco = 156 - len(preco) * 4

            limite_nome = max(1, (x_preco - 10) // 4)

            cursor = ">" if selecionado else " "
            nome = cursor + self._item_nome(opcao)

            pyxel.text(6, y, nome[:limite_nome], cor)

            pyxel.text(x_preco, y, preco, cor)

        efeito = (self._efeito_texto(opcoes[self.selected]) if opcoes else "")

        pyxel.text(6, 77, efeito[:37], 7)

        linhas_mensagem = textwrap.wrap(self.message, 37)[:2]

        for index, linha in enumerate(linhas_mensagem):
            pyxel.text(6, 85 + index * 8, linha, 10)

        pagina = (self.selected // self.ITEMS_PER_PAGE) + 1
        total = max(1, (len(opcoes) + self.ITEMS_PER_PAGE - 1) // self.ITEMS_PER_PAGE,)

        pyxel.text(6, 103, f"L/R:ABA ENTER:OK {pagina}/{total}", 6)
        pyxel.text(6, 112, "C: ENFRENTAR CHEFE", 10)