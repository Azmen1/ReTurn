"""Telas secundárias em Pyxel (todas em 320x240 nativo): Menu, Loja, Level Up, Onda Concluída, Game Over e Vitória."""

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
    TOTAL_WAVES,
    itens_disponiveis,
    preco_venda,
)
from return_game.core.models import Item, MatchSummary, Player, WaveOutcome
from return_game.ui.assets import desenhar_fundo
from return_game.ui.visuals import (
    cancelou,
    confirmou,
    moveu_baixo,
    moveu_cima,
    moveu_direita,
    moveu_esquerda,
    painel,
    texto_centralizado,
)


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
            "ENTER/ESPACO/Z: iniciar rodada e confirmar. SETAS: escolher acao.",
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
            "ENTER, ESPACO ou Z confirma. C fecha a loja e inicia a batalha contra o chefe.",
            "SUBIR DE NIVEL: CIMA/BAIXO escolhe o atributo; ESQUERDA/DIREITA ajusta. ENTER, ESPACO ou Z confirma.",
            "RESULTADOS: ENTER ou ESPACO continua; ESQUERDA/DIREITA muda a pagina dos itens.",
        ),
    ),
)

STAT_LABELS = {"hp": "HP", "atk": "ATQ", "def_": "DEF", "speed": "VEL", "luck": "SORTE"}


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
        if self.mostrando_regras:
            if confirmou() or cancelou():
                self.mostrando_regras = False
                return None

            esquerda = moveu_esquerda()
            direita = moveu_direita()
            if esquerda != direita:
                passo = 1 if direita else -1
                self.pagina_regras = (self.pagina_regras + passo) % len(PAGINAS_REGRAS)
            return None

        opcoes = self._opcoes()
        self.selecionado %= len(opcoes)

        cima = moveu_cima()
        baixo = moveu_baixo()
        if cima != baixo:
            passo = 1 if baixo else -1
            self.selecionado = (self.selecionado + passo) % len(opcoes)
            return None

        if confirmou():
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

        texto_centralizado("SETAS: MOVER   ENTER/ESPACO: OK", 201, 6)
        texto_centralizado("UM ROGUELIKE DE COMBATE POR TURNOS", 226, 7)


class ShopScene:
    TABS = ("COMPRAR", "VENDER", "PREPARAR")
    SLOTS = ("arma", "armadura")
    ITEMS_PER_PAGE = 5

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
                return "LIMITE MAX"
            estoque = self.session.stock[opcao]
            return "ESGOTADO" if estoque == 0 else f"{oferta['preco_compra']} OURO x{estoque}"

        if self.tab == 1:
            item = self._item(opcao)
            return f"+{preco_venda(item.item_id)} OURO" if item is not None else "--"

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
            return f"ATQ +{item.bonus_atk} EQUIPADO"
        if item.tipo == "armadura":
            return f"DEF +{item.bonus_defesa} EQUIPADO"

        efeito = item.habilidade if item.tipo == "totem" else item.tipo
        if efeito == "cura":
            if item.percentual_cura is not None:
                return f"CURA {item.percentual_cura * 100:g}% HP MAX"
            return f"CURA ATE {item.valor} HP"
        if efeito == "buff_atk":
            return f"ATQ +{item.valor} PERMANENTE"
        if efeito == "buff_defesa":
            return f"DEF +{item.valor} PERMANENTE"
        return "EFEITO NAO DISPONIVEL"

    def enfrentar_chefe(self) -> None:
        if self.session.fechar():
            self.on_exit()

    def update(self) -> None:
        if self.session.closed:
            return

        esquerda = moveu_esquerda()
        direita = moveu_direita()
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

        cima = moveu_cima()
        baixo = moveu_baixo()
        if cima != baixo:
            deslocamento = 1 if baixo else -1
            self.selected = (self.selected + deslocamento) % len(opcoes)

        if confirmou():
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
        desenhar_fundo("loja")
        painel(14, 10, 292, 220)

        pyxel.text(24, 19, f"LOJA - ONDA {self.session.onda_chefe}", 10)
        ouro_txt = f"OURO: {self.player.gold}"
        pyxel.text(296 - len(ouro_txt) * 4, 19, ouro_txt, 10)
        pyxel.line(24, 29, 295, 29, 5)

        abas = "   ".join(
            f"[{tab}]" if index == self.tab else tab
            for index, tab in enumerate(self.TABS)
        )
        texto_centralizado(abas, 34, 7)

        # Resumo de atributos e equipamentos do jogador
        pyxel.rect(24, 44, 272, 25, 0)
        pyxel.rectb(24, 44, 272, 25, 5)
        pyxel.text(
            30,
            48,
            f"HP {self.player.hp}/{self.player.max_hp}   ATQ {self.player.ataque_total()}   DEF {self.player.defesa_total()}   VEL {self.player.speed}"[:64],
            11,
        )
        arma = self.player.equipamentos["arma"]
        armadura = self.player.equipamentos["armadura"]
        arma_nome = arma.nome if arma is not None else "VAZIO"
        armadura_nome = armadura.nome if armadura is not None else "VAZIO"
        pyxel.text(30, 59, f"ARMA: {arma_nome[:18]}   ARMADURA: {armadura_nome[:18]}"[:64], 6)

        opcoes = self.item_ids
        self._ajustar_selecao(opcoes)
        inicio = (self.selected // self.ITEMS_PER_PAGE) * self.ITEMS_PER_PAGE

        if not opcoes:
            vazio = "NENHUM ITEM PARA VENDER" if self.tab == 1 else "NENHUM ITEM DISPONIVEL"
            texto_centralizado(vazio, 104, 6)

        for index, opcao in enumerate(opcoes[inicio : inicio + self.ITEMS_PER_PAGE], start=inicio):
            selecionado = index == self.selected
            cor = 10 if selecionado else 7
            y = 77 + (index - inicio) * 13

            if selecionado:
                pyxel.rect(24, y - 2, 272, 10, 5)

            preco = self._preco_texto(opcao)
            x_preco = 292 - len(preco) * 4
            limite_nome = max(1, (x_preco - 32) // 4)
            cursor = ">" if selecionado else " "
            nome = cursor + self._item_nome(opcao)

            pyxel.text(28, y, nome[:limite_nome], cor)
            pyxel.text(x_preco, y, preco, cor)

        pyxel.line(24, 145, 295, 145, 5)
        efeito = self._efeito_texto(opcoes[self.selected]) if opcoes else ""
        pyxel.text(26, 151, f"EFEITO: {efeito}"[:66] if efeito else "", 7)

        for index, linha in enumerate(textwrap.wrap(self.message, 66)[:2]):
            pyxel.text(26, 164 + index * 9, linha, 10)

        pyxel.line(24, 190, 295, 190, 5)
        pagina = (self.selected // self.ITEMS_PER_PAGE) + 1
        total = max(1, (len(opcoes) + self.ITEMS_PER_PAGE - 1) // self.ITEMS_PER_PAGE)
        texto_centralizado(f"< >: ABA   ENTER/Z: OK   PAG {pagina}/{total}", 197, 6)
        texto_centralizado("C: SAIR DA LOJA E ENFRENTAR CHEFE", 210, 10)


class LevelUpScene:
    def __init__(self, player: Player, niveis_pendentes: int, outcome: WaveOutcome, on_done):
        self.player = player
        self.niveis_pendentes = int(niveis_pendentes)
        self.outcome = outcome
        self.on_done = on_done
        self.pontos_restantes = LEVEL_UP_POINTS
        self.selecionado = 0
        self.distribuido = {stat: 0 for stat in STATS_DISPONIVEIS}
        self.aviso = ""

    def _valor_atual(self, stat: str) -> int:
        if stat == "hp":
            return int(self.player.max_hp)
        return int(getattr(self.player, stat))

    def update(self) -> None:
        cima = moveu_cima()
        baixo = moveu_baixo()
        if cima != baixo:
            passo = 1 if baixo else -1
            self.selecionado = (self.selecionado + passo) % len(STATS_DISPONIVEIS)
            self.aviso = ""

        stat = STATS_DISPONIVEIS[self.selecionado]
        esquerda = moveu_esquerda()
        direita = moveu_direita()
        if esquerda != direita:
            if direita and self.pontos_restantes > 0:
                self.distribuido[stat] += 1
                self.pontos_restantes -= 1
                self.aviso = ""
            elif esquerda and self.distribuido[stat] > 0:
                self.distribuido[stat] -= 1
                self.pontos_restantes += 1
                self.aviso = ""

        if confirmou():
            if self.pontos_restantes == 0:
                aplicar_pontos_nivel(self.player, self.distribuido)
                self.on_done(self.niveis_pendentes - 1, self.outcome)
            else:
                self.aviso = "DISTRIBUA TODOS OS PONTOS ANTES DE CONFIRMAR"

    def draw(self) -> None:
        desenhar_fundo("final")
        painel(28, 16, 264, 208)

        nivel_exibido = max(1, self.player.level - self.niveis_pendentes + 1)
        titulo = f"SUBIU DE NIVEL! NIVEL {nivel_exibido}"
        if self.niveis_pendentes > 1:
            titulo += f" (+{self.niveis_pendentes - 1} PEND.)"
        texto_centralizado(titulo, 26, 10)
        pyxel.line(44, 38, 275, 38, 5)

        cor_pts = 10 if self.pontos_restantes > 0 else 11
        texto_centralizado(f"PONTOS RESTANTES: {self.pontos_restantes}", 46, cor_pts)

        for idx, stat in enumerate(STATS_DISPONIVEIS):
            y = 66 + idx * 20
            ativo = idx == self.selecionado
            if ativo:
                pyxel.rect(44, y - 3, 232, 12, 5)
            cursor = ">" if ativo else " "
            cor = 10 if ativo else 7
            atual = self._valor_atual(stat)
            ganho = self.distribuido[stat] * STAT_POINT_VALUE[stat]
            if ganho > 0:
                linha = f"{cursor} {STAT_LABELS[stat]:5s} : {atual:3d} -> {atual + ganho:3d} (+{ganho})"
            else:
                linha = f"{cursor} {STAT_LABELS[stat]:5s} : {atual:3d} (+0)"
            pyxel.text(52, y, linha, cor)

        if self.aviso:
            texto_centralizado(self.aviso[:58], 168, 14)

        pyxel.line(44, 184, 275, 184, 5)
        texto_centralizado("CIMA/BAIXO: ATRIBUTO   ESQ/DIR: AJUSTAR", 192, 6)
        texto_centralizado(
            "ENTER / ESPACO / Z: CONFIRMAR",
            204,
            11 if self.pontos_restantes == 0 else 6,
        )


class WaveCompleteScene:
    ITEMS_PER_PAGE = 4

    def __init__(self, outcome: WaveOutcome, on_continue):
        self.outcome = outcome
        self.on_continue = on_continue
        self.loot_page = 0

    def update(self) -> None:
        itens = self.outcome.itens
        max_page = max(0, (len(itens) - 1) // self.ITEMS_PER_PAGE)

        if moveu_esquerda():
            self.loot_page = max(0, self.loot_page - 1)
        if moveu_direita():
            self.loot_page = min(max_page, self.loot_page + 1)

        if confirmou():
            self.on_continue(self.outcome)

    def draw(self) -> None:
        desenhar_fundo("final")
        painel(28, 16, 264, 208)

        texto_centralizado(f"ONDA {self.outcome.wave} VENCIDA", 28, 10)
        pyxel.line(44, 40, 275, 40, 5)

        pyxel.text(48, 50, f"XP GANHO: +{self.outcome.xp}", 6)
        pyxel.text(180, 50, f"OURO: +{self.outcome.gold}", 10)
        pyxel.text(48, 64, f"ACOES: {self.outcome.player_actions}   RODADAS: {self.outcome.rounds}", 7)

        if self.outcome.hp_recovered:
            pyxel.text(48, 78, f"HP RECUPERADO APOS CHEFE: +{self.outcome.hp_recovered}", 11)

        pyxel.line(44, 92, 275, 92, 5)
        itens = self.outcome.itens
        inicio = self.loot_page * self.ITEMS_PER_PAGE
        pagina = itens[inicio : inicio + self.ITEMS_PER_PAGE]
        pyxel.text(48, 100, "RECOMPENSAS:", 10)

        if pagina:
            for indice, item in enumerate(pagina):
                pyxel.text(56, 114 + indice * 12, f"- {item.nome[:46]}", 7)
            if len(itens) > self.ITEMS_PER_PAGE:
                total_paginas = (len(itens) - 1) // self.ITEMS_PER_PAGE + 1
                pyxel.text(244, 100, f"{self.loot_page + 1}/{total_paginas}", 6)
                texto_centralizado("< >: PAGINA DE ITENS", 168, 6)
        else:
            pyxel.text(56, 114, "NENHUM", 5)

        pyxel.line(44, 186, 275, 186, 5)
        proximo = (
            "ENTER / ESPACO: IR A LOJA"
            if self.outcome.abrir_loja
            else "ENTER / ESPACO: PROXIMA ONDA"
        )
        texto_centralizado(proximo, 198, 10)


class GameOverScene:
    def __init__(self, summary: MatchSummary | None = None):
        self.summary = summary
        self.gold = summary.saldo_final if summary is not None else 0

    def update(self) -> None:
        pass

    def draw(self) -> None:
        desenhar_fundo("final")
        painel(36, 28, 248, 184)

        texto_centralizado("FIM DE JOGO", 44, 14)
        pyxel.line(54, 58, 265, 58, 5)

        if self.summary is not None:
            texto_centralizado(f"ONDA ALCANCADA: {self.summary.final_wave}/{TOTAL_WAVES}", 74, 7)
            texto_centralizado(f"ONDAS VENCIDAS: {self.summary.waves_won}", 92, 7)
            texto_centralizado(f"OURO FINAL: {self.gold}", 110, 10)
            texto_centralizado(f"DURACAO: {self.summary.duration_seconds}s", 128, 6)
        else:
            texto_centralizado(f"OURO FINAL: {self.gold}", 96, 10)

        pyxel.line(54, 158, 265, 158, 5)
        texto_centralizado("ENTER / ESPACO: VOLTAR AO MENU", 174, 6)


class VictoryScene:
    ITEMS_PER_PAGE = 4

    def __init__(self, summary: MatchSummary | None = None):
        self.summary = summary
        self.gold = summary.saldo_final if summary is not None else 0
        self.xp = summary.xp if summary is not None else 0
        self.itens = summary.itens if summary is not None else []
        self.duration_seconds = summary.duration_seconds if summary is not None else None
        self.loot_page = 0

    def update(self) -> None:
        max_page = max(0, (len(self.itens) - 1) // self.ITEMS_PER_PAGE)
        if moveu_esquerda():
            self.loot_page = max(0, self.loot_page - 1)
        if moveu_direita():
            self.loot_page = min(max_page, self.loot_page + 1)

    def draw(self) -> None:
        desenhar_fundo("final")
        painel(28, 16, 264, 208)

        texto_centralizado("VITORIA!", 26, 10)
        texto_centralizado(f"CAMPANHA CONCLUIDA ({TOTAL_WAVES}/{TOTAL_WAVES} ONDAS)", 39, 11)
        pyxel.line(44, 51, 275, 51, 5)

        pyxel.text(48, 60, f"OURO FINAL: {self.gold}", 10)
        pyxel.text(168, 60, f"XP ONDA FINAL: +{self.xp}", 6)
        if self.duration_seconds is not None:
            pyxel.text(48, 74, f"DURACAO TOTAL: {self.duration_seconds}s", 7)

        pyxel.line(44, 88, 275, 88, 5)
        inicio = self.loot_page * self.ITEMS_PER_PAGE
        pagina = self.itens[inicio : inicio + self.ITEMS_PER_PAGE]
        pyxel.text(48, 96, "RECOMPENSAS DO CHEFE:", 10)

        if pagina:
            for indice, item in enumerate(pagina):
                pyxel.text(56, 110 + indice * 12, f"- {item.nome[:46]}", 7)
            if len(self.itens) > self.ITEMS_PER_PAGE:
                total_paginas = (len(self.itens) - 1) // self.ITEMS_PER_PAGE + 1
                pyxel.text(244, 96, f"{self.loot_page + 1}/{total_paginas}", 6)
                texto_centralizado("< >: PAGINA DE ITENS", 166, 6)
        else:
            pyxel.text(56, 110, "NENHUM", 5)

        pyxel.line(44, 186, 275, 186, 5)
        texto_centralizado("ENTER / ESPACO: VOLTAR AO MENU", 198, 6)
