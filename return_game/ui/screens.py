"""Telas secundárias em Pyxel: Menu, Loja, Level Up, Onda Concluída, Game Over e Vitória."""

import textwrap
import pyxel

from return_game.core.campaign import (
    ShopSession,
    aplicar_pontos_nivel,
    comprar,
    preparar,
    vender,
)
from return_game.core.config import (
    ITEMS,
    LEVEL_UP_POINTS,
    SHOP_CATALOG,
    STAT_POINT_VALUE,
    STATS_DISPONIVEIS,
    itens_disponiveis,
    preco_venda,
)
from return_game.core.models import Item, MatchSummary, Player, WaveOutcome
from return_game.ui.assets import desenhar_fundo
from return_game.ui.visuals import painel, pressionou, texto_centralizado


PAGINAS_REGRAS = (
    (
        "A PARTIDA",
        (
            "Venca 20 ondas. A cada 5 ondas ha um chefe.",
            "Inimigos comuns e elites variam. Os atributos aumentam ao longo da partida.",
            "Vitorias rendem XP, ouro e itens. Ao subir de nivel, distribua pontos nos atributos.",
            "Antes de cada chefe, visite a loja. Depois de vence-lo, recupere parte do HP.",
            "Se o HP chegar a zero, a partida termina.",
        ),
    ),
    (
        "COMBATE",
        (
            "SPACE: iniciar a rodada. SETAS: escolher acao. ENTER ou SPACE: confirmar.",
            "Maior velocidade age primeiro; sorte desempata.",
            "ATACAR causa dano. DEFENDER reduz o proximo golpe e fortalece seu ataque seguinte.",
            "ITEM usa ou equipa sem gastar o turno. ESC ou X fecha o inventario.",
            "FUGIR pode falhar. Se funcionar, volta ao menu e permite continuar a mesma batalha.",
        ),
    ),
    (
        "LOJA E PROGRESSO",
        (
            "LOJA: ESQUERDA/DIREITA troca de aba. CIMA/BAIXO seleciona um item.",
            "ENTER, SPACE ou Z confirma. C fecha a loja e inicia a batalha contra o chefe.",
            "LEVEL UP: CIMA/BAIXO escolhe o atributo; ESQUERDA/DIREITA distribui pontos. ENTER, SPACE ou Z confirma depois de usar todos.",
            "RESULTADOS: SPACE continua; ESQUERDA/DIREITA muda a pagina dos itens recebidos.",
        ),
    ),
)

STAT_LABELS = {"hp": "HP", "atk": "ATK", "def_": "DEF", "speed": "SPD", "luck": "LUCK"}


class MenuScene:
    def __init__(self, continuar: bool = False):
        self.selecionado = 0
        self.mostrando_regras = False
        self.pagina_regras = 0
        self.continuar = continuar
        self.logo = None

    def _opcoes(self) -> tuple[tuple[str, str], ...]:
        if self.continuar:
            return (
                ("CONTINUAR", "INICIAR"),
                ("NOVA PARTIDA", "NOVA_PARTIDA"),
                ("REGRAS", "REGRAS"),
                ("SAIR DO JOGO", "SAIR"),
            )
        return (
            ("INICIAR", "INICIAR"),
            ("REGRAS", "REGRAS"),
            ("SAIR DO JOGO", "SAIR"),
        )

    def update(self) -> str | None:
        confirmar = pressionou(
            pyxel.KEY_RETURN,
            pyxel.KEY_KP_ENTER,
            pyxel.KEY_SPACE,
            pyxel.KEY_Z,
            pyxel.GAMEPAD1_BUTTON_A,
        )

        if self.mostrando_regras:
            if confirmar or pressionou(pyxel.KEY_ESCAPE, pyxel.KEY_X, pyxel.GAMEPAD1_BUTTON_B):
                self.mostrando_regras = False
                return None

            esquerda = pressionou(pyxel.KEY_LEFT, pyxel.GAMEPAD1_BUTTON_DPAD_LEFT)
            direita = pressionou(pyxel.KEY_RIGHT, pyxel.GAMEPAD1_BUTTON_DPAD_RIGHT)
            if esquerda != direita:
                passo = 1 if direita else -1
                self.pagina_regras = (self.pagina_regras + passo) % len(PAGINAS_REGRAS)
            return None

        opcoes = self._opcoes()
        self.selecionado %= len(opcoes)

        cima = pressionou(pyxel.KEY_UP, pyxel.GAMEPAD1_BUTTON_DPAD_UP)
        baixo = pressionou(pyxel.KEY_DOWN, pyxel.GAMEPAD1_BUTTON_DPAD_DOWN)
        if cima != baixo:
            passo = 1 if baixo else -1
            self.selecionado = (self.selecionado + passo) % len(opcoes)
            return None

        if confirmar:
            _, acao = opcoes[self.selecionado]
            if acao == "REGRAS":
                self.mostrando_regras = True
                self.pagina_regras = 0
                return None
            return acao
        return None

    def _desenhar_titulo(self) -> None:
        if self.logo is None:
            self.logo = pyxel.Image(24, 8)
            self.logo.cls(0)
            self.logo.text(0, 1, "ReTurn", 10)
        pyxel.blt(148, 56, self.logo, 0, 0, 24, 8, 0, scale=4)

    def _desenhar_regras(self) -> None:
        painel(24, 16, 272, 208)
        texto_centralizado("REGRAS DO JOGO", 29, 10)
        pyxel.line(40, 44, 279, 44, 5)

        titulo, paragrafos = PAGINAS_REGRAS[self.pagina_regras]
        texto_centralizado(titulo, 56, 7)

        y = 76
        for paragrafo in paragrafos:
            for linha in textwrap.wrap(paragrafo, width=59):
                pyxel.text(42, y, linha, 7)
                y += 9
            y += 5

        pyxel.line(40, 194, 279, 194, 5)
        texto_centralizado("< >: PAGINAS   ESC/ENTER: VOLTAR", 202, 6)
        texto_centralizado(f"{self.pagina_regras + 1} / {len(PAGINAS_REGRAS)}", 214, 10)

    def draw(self) -> None:
        desenhar_fundo("menu")
        if self.mostrando_regras:
            self._desenhar_regras()
            return

        painel(62, 24, 196, 192)
        self._desenhar_titulo()
        texto_centralizado("CADA TURNO CONTA", 82, 6)
        pyxel.line(84, 95, 235, 95, 5)

        opcoes = self._opcoes()
        self.selecionado %= len(opcoes)
        altura_botao = 19 if len(opcoes) > 3 else 22
        espacamento = 23 if len(opcoes) > 3 else 28
        y_inicio = 104 if len(opcoes) > 3 else 108

        for indice, (rotulo, _) in enumerate(opcoes):
            y = y_inicio + indice * espacamento
            ativo = indice == self.selecionado
            cor = 10 if ativo else 7
            offset_texto = (altura_botao - 5) // 2
            pyxel.rect(82, y, 156, altura_botao, 5 if ativo else 1)
            pyxel.rectb(82, y, 156, altura_botao, 10 if ativo else 5)
            texto_centralizado(rotulo, y + offset_texto, cor)
            if ativo:
                pyxel.text(91, y + offset_texto, ">", 10)
                pyxel.text(225, y + offset_texto, "<", 10)

        texto_centralizado("SETAS: MOVER   ENTER/SPACE: OK", 201, 6)
        texto_centralizado("UM ROGUELIKE DE COMBATE POR TURNOS", 226, 7)


class ShopScene:
    TABS = ("COMPRAR", "VENDER", "PREPARAR")
    SLOTS = ("arma", "armadura")
    ITEMS_PER_PAGE = 3

    def __init__(
        self,
        player: Player,
        session: ShopSession,
        on_transaction,
        on_exit,
    ):
        self.player = player
        self.session = session
        self.on_transaction = on_transaction
        self.on_exit = on_exit
        self.tab = 0
        self.selected = 0
        self.message = "ESCOLHA UMA OPERACAO"

    @property
    def item_ids(self) -> list[str]:
        if self.tab == 0:
            return itens_disponiveis(self.session.onda_chefe)
        if self.tab == 1:
            return [
                f"inventory:{index}"
                for index, item in enumerate(self.player.inventory)
                if getattr(item, "item_id", None) in SHOP_CATALOG
            ]
        return [f"slot:{slot}" for slot in self.SLOTS] + [
            f"item:{index}" for index in range(len(self.player.inventory))
        ]

    def _ajustar_selecao(self, opcoes: list[str]) -> None:
        self.selected = max(0, min(self.selected, len(opcoes) - 1))

    def _item(self, opcao: str) -> Item | None:
        if opcao.startswith("slot:"):
            return self.player.equipamentos.get(opcao[5:])
        if opcao.startswith(("inventory:", "item:")):
            index = opcao.split(":", 1)[1]
            if index.isdigit() and int(index) < len(self.player.inventory):
                return self.player.inventory[int(index)]
            return None
        dados = ITEMS.get(opcao)
        return Item(**dados) if dados is not None else None

    def _item_nome(self, opcao: str) -> str:
        item = self._item(opcao)
        if opcao.startswith("slot:"):
            slot = opcao[5:].upper()
            return f"DESEQUIPAR {slot}" if item is not None else f"{slot}: VAZIO"
        return item.nome if item is not None else "ITEM INDISPONIVEL"

    def _preco_texto(self, opcao: str) -> str:
        if self.tab == 0:
            oferta = SHOP_CATALOG[opcao]
            if oferta.get("limite_partida") and opcao in self.session.purchased_limits:
                return "LIMITE/RUN"
            estoque = self.session.stock[opcao]
            return "ESGOTADO" if estoque == 0 else f"{oferta['preco_compra']}G x{estoque}"

        if self.tab == 1:
            item = self._item(opcao)
            return f"+{preco_venda(item.item_id)}G" if item is not None else "--"

        if opcao.startswith("slot:"):
            return "RETIRAR" if self._item(opcao) is not None else "--"

        item = self._item(opcao)
        if item and item.tipo in ("arma", "armadura"):
            return "EQUIPAR"
        return "USAR"

    def _efeito_texto(self, opcao: str) -> str:
        item = self._item(opcao)
        if item is None:
            return "SEM EQUIPAMENTO" if opcao.startswith("slot:") else "SEM ITEM"
        if item.tipo == "arma":
            return f"ATK +{item.bonus_atk} EQUIPADO"
        if item.tipo == "armadura":
            return f"DEF +{item.bonus_defesa} EQUIPADO"

        efeito = item.habilidade if item.tipo == "totem" else item.tipo
        if efeito == "cura":
            if item.percentual_cura is not None:
                return f"CURA {item.percentual_cura * 100:g}% HP MAX"
            return f"CURA ATE {item.valor} HP"
        if efeito == "buff_atk":
            return f"ATK +{item.valor} PERMANENTE"
        if efeito == "buff_defesa":
            return f"DEF +{item.valor} PERMANENTE"
        return "EFEITO NAO DISPONIVEL"

    def enfrentar_chefe(self) -> None:
        if self.session.fechar():
            self.on_exit()

    def update(self) -> None:
        if self.session.closed:
            return

        esquerda = pyxel.btnp(pyxel.KEY_LEFT)
        direita = pyxel.btnp(pyxel.KEY_RIGHT)
        if esquerda or direita:
            if esquerda != direita:
                deslocamento = 1 if direita else -1
                self.tab = (self.tab + deslocamento) % len(self.TABS)
                self.selected = 0
            self._ajustar_selecao(self.item_ids)
            return

        if pyxel.btnp(pyxel.KEY_C):
            self.enfrentar_chefe()
            return

        opcoes = self.item_ids
        self._ajustar_selecao(opcoes)
        if not opcoes:
            return

        cima = pyxel.btnp(pyxel.KEY_UP)
        baixo = pyxel.btnp(pyxel.KEY_DOWN)
        if cima != baixo:
            deslocamento = 1 if baixo else -1
            self.selected = (self.selected + deslocamento) % len(opcoes)

        if pressionou(pyxel.KEY_SPACE, pyxel.KEY_RETURN, pyxel.KEY_Z):
            self.confirmar(opcoes[self.selected])

    def confirmar(self, opcao: str) -> None:
        if self.session.closed:
            self.message = "LOJA FECHADA"
            return

        if opcao not in self.item_ids:
            self.message = "SELECAO INVALIDA"
            return

        if self.tab == 0:
            ok, self.message = comprar(self.player, self.session, opcao)
            if ok:
                self.on_transaction(
                    "compra",
                    opcao,
                    1,
                    SHOP_CATALOG[opcao]["preco_compra"],
                    self.session.onda_chefe,
                )
        elif self.tab == 1:
            item = self._item(opcao)
            ok, self.message = vender(self.player, self.session, item)
            if ok and item is not None:
                self.on_transaction(
                    "venda",
                    item.item_id,
                    1,
                    preco_venda(item.item_id),
                    self.session.onda_chefe,
                )
        elif opcao.startswith("slot:"):
            _, self.message, _ = preparar(self.player, self.session, slot=opcao[5:])
        else:
            _, self.message, _ = preparar(self.player, self.session, item=self._item(opcao))

        self._ajustar_selecao(self.item_ids)

    def draw(self) -> None:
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

        pyxel.text(
            4,
            37,
            f"HP:{self.player.hp}/{self.player.max_hp} ATK:{self.player.ataque_total()} DEF:{self.player.defesa_total()}"[:38],
            11,
        )

        opcoes = self.item_ids
        self._ajustar_selecao(opcoes)
        inicio = (self.selected // self.ITEMS_PER_PAGE) * self.ITEMS_PER_PAGE

        if not opcoes:
            vazio = "NENHUM ITEM PARA VENDER" if self.tab == 1 else "NENHUM ITEM DISPONIVEL"
            pyxel.text(6, 49, vazio, 6)

        for index, opcao in enumerate(opcoes[inicio : inicio + self.ITEMS_PER_PAGE], start=inicio):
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

        efeito = self._efeito_texto(opcoes[self.selected]) if opcoes else ""
        pyxel.text(6, 77, efeito[:37], 7)

        for index, linha in enumerate(textwrap.wrap(self.message, 37)[:2]):
            pyxel.text(6, 85 + index * 8, linha, 10)

        pagina = (self.selected // self.ITEMS_PER_PAGE) + 1
        total = max(1, (len(opcoes) + self.ITEMS_PER_PAGE - 1) // self.ITEMS_PER_PAGE)
        pyxel.text(6, 103, f"L/R:ABA ENTER:OK {pagina}/{total}", 6)
        pyxel.text(6, 112, "C: ENFRENTAR CHEFE", 10)


class LevelUpScene:
    def __init__(self, player: Player, niveis_pendentes: int, outcome: WaveOutcome, on_done):
        self.player = player
        self.niveis_pendentes = int(niveis_pendentes)
        self.outcome = outcome
        self.on_done = on_done
        self.pontos_restantes = LEVEL_UP_POINTS
        self.selecionado = 0
        self.distribuido = {stat: 0 for stat in STATS_DISPONIVEIS}

    def update(self) -> None:
        if pyxel.btnp(pyxel.KEY_UP):
            self.selecionado = (self.selecionado - 1) % len(STATS_DISPONIVEIS)
        if pyxel.btnp(pyxel.KEY_DOWN):
            self.selecionado = (self.selecionado + 1) % len(STATS_DISPONIVEIS)

        stat = STATS_DISPONIVEIS[self.selecionado]
        if pyxel.btnp(pyxel.KEY_RIGHT) and self.pontos_restantes > 0:
            self.distribuido[stat] += 1
            self.pontos_restantes -= 1
        if pyxel.btnp(pyxel.KEY_LEFT) and self.distribuido[stat] > 0:
            self.distribuido[stat] -= 1
            self.pontos_restantes += 1

        if (
            pressionou(
                pyxel.KEY_SPACE,
                pyxel.KEY_RETURN,
                pyxel.KEY_KP_ENTER,
                pyxel.KEY_Z,
                pyxel.GAMEPAD1_BUTTON_A,
            )
            and self.pontos_restantes == 0
        ):
            aplicar_pontos_nivel(self.player, self.distribuido)
            self.on_done(self.niveis_pendentes - 1, self.outcome)

    def draw(self) -> None:
        desenhar_fundo("final")
        nivel_exibido = max(1, self.player.level - self.niveis_pendentes + 1)
        texto_centralizado(f"LEVEL UP! Nivel {nivel_exibido}", 16, 10, 320)
        pyxel.text(16, 40, f"Pontos restantes: {self.pontos_restantes}", 10)

        for idx, stat in enumerate(STATS_DISPONIVEIS):
            cursor = ">" if idx == self.selecionado else " "
            cor = 10 if idx == self.selecionado else 7
            ganho = self.distribuido[stat] * STAT_POINT_VALUE[stat]
            pyxel.text(
                16,
                72 + idx * 20,
                f"{cursor} {STAT_LABELS[stat]}: {self.distribuido[stat]} (+{ganho})",
                cor,
            )

        pyxel.text(16, 200, "LEFT/RIGHT: ajustar", 6)
        pyxel.text(16, 216, "ENTER/Z: confirmar", 6)


class WaveCompleteScene:
    ITEMS_PER_PAGE = 3

    def __init__(self, outcome: WaveOutcome, on_continue):
        self.outcome = outcome
        self.on_continue = on_continue
        self.loot_page = 0

    def update(self) -> None:
        itens = self.outcome.itens
        max_page = max(0, (len(itens) - 1) // self.ITEMS_PER_PAGE)

        if pyxel.btnp(pyxel.KEY_LEFT):
            self.loot_page = max(0, self.loot_page - 1)
        if pyxel.btnp(pyxel.KEY_RIGHT):
            self.loot_page = min(max_page, self.loot_page + 1)

        if pyxel.btnp(pyxel.KEY_SPACE):
            self.on_continue(self.outcome)

    def draw(self) -> None:
        desenhar_fundo("final", 160, 120)
        texto_centralizado(f"ONDA {self.outcome.wave} VENCIDA", 28, 7, 160)
        pyxel.text(18, 42, f"XP: +{self.outcome.xp}", 6)
        pyxel.text(100, 42, f"OURO: +{self.outcome.gold}", 10)
        pyxel.text(18, 52, f"ACOES: {self.outcome.player_actions}", 6)

        if self.outcome.hp_recovered:
            pyxel.text(18, 62, f"HP RECUPERADO: +{self.outcome.hp_recovered}", 10)

        itens = self.outcome.itens
        inicio = self.loot_page * self.ITEMS_PER_PAGE
        pagina = itens[inicio : inicio + self.ITEMS_PER_PAGE]
        pyxel.text(18, 72, "LOOT:", 10)

        if pagina:
            for indice, item in enumerate(pagina):
                pyxel.text(42, 72 + indice * 8, item.nome[:19], 7)
            if len(itens) > self.ITEMS_PER_PAGE:
                total_paginas = (len(itens) - 1) // self.ITEMS_PER_PAGE + 1
                pyxel.text(122, 72, f"{self.loot_page + 1}/{total_paginas}", 6)
        else:
            pyxel.text(42, 72, "NENHUM", 5)

        proximo = "SPACE: IR A LOJA" if self.outcome.abrir_loja else "SPACE: PROXIMA ONDA"
        texto_centralizado(proximo, 108, 6, 160)


class GameOverScene:
    def __init__(self, summary: MatchSummary | None = None):
        self.summary = summary
        self.gold = summary.saldo_final if summary is not None else 0

    def update(self) -> None:
        pass

    def draw(self) -> None:
        desenhar_fundo("final", 160, 120)
        texto_centralizado("GAME OVER", 44, 7, 160)
        texto_centralizado(f"OURO FINAL: {self.gold}", 60, 10, 160)
        texto_centralizado("SPACE: VOLTAR AO MENU", 84, 6, 160)


class VictoryScene:
    ITEMS_PER_PAGE = 3

    def __init__(self, summary: MatchSummary | None = None):
        self.summary = summary
        self.gold = summary.saldo_final if summary is not None else 0
        self.xp = summary.xp if summary is not None else 0
        self.itens = summary.itens if summary is not None else []
        self.duration_seconds = summary.duration_seconds if summary is not None else None
        self.loot_page = 0

    def update(self) -> None:
        max_page = max(0, (len(self.itens) - 1) // self.ITEMS_PER_PAGE)
        if pyxel.btnp(pyxel.KEY_LEFT):
            self.loot_page = max(0, self.loot_page - 1)
        if pyxel.btnp(pyxel.KEY_RIGHT):
            self.loot_page = min(max_page, self.loot_page + 1)

    def draw(self) -> None:
        desenhar_fundo("final", 160, 120)
        texto_centralizado("VITORIA", 12, 7, 160)
        pyxel.text(8, 28, f"XP GANHO: {self.xp}", 6)
        pyxel.text(8, 40, f"OURO FINAL: {self.gold}", 10)

        inicio = self.loot_page * self.ITEMS_PER_PAGE
        pagina = self.itens[inicio : inicio + self.ITEMS_PER_PAGE]
        pyxel.text(8, 54, "LOOT:", 10)

        if pagina:
            for indice, item in enumerate(pagina):
                pyxel.text(8, 66 + indice * 8, item.nome[:35], 10)
            if len(self.itens) > self.ITEMS_PER_PAGE:
                total_paginas = (len(self.itens) - 1) // self.ITEMS_PER_PAGE + 1
                pyxel.text(116, 54, f"{self.loot_page + 1}/{total_paginas}", 6)
                pyxel.text(8, 92, "L/R: PAGINA DO LOOT", 6)
        else:
            pyxel.text(8, 66, "NENHUM", 5)

        if self.duration_seconds is not None:
            pyxel.text(8, 104, f"DURACAO: {self.duration_seconds}s", 6)

        texto_centralizado("SPACE: VOLTAR AO MENU", 112, 6, 160)
