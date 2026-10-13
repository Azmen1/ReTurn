import textwrap

import pyxel
from systems.backgrounds import desenhar_fundo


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

def pressionou(*teclas):
    return any(pyxel.btnp(tecla) for tecla in teclas)


def texto_centralizado(texto, y, cor=7):
    x = (320 - len(texto) * 4) // 2
    pyxel.text(x, y, texto, cor)

def painel(x, y, largura, altura):
    # Sombra.
    pyxel.rect(x + 3, y + 3, largura, altura, 0)

    # Preenchimento e bordas.
    pyxel.rect(x, y, largura, altura, 1)
    pyxel.rectb(x, y, largura, altura, 5)
    pyxel.rectb(x + 2, y + 2, largura - 4, altura - 4, 13)

class MenuState:
    def __init__(self):
        self.selecionado = 0
        self.mostrando_regras = False
        self.pagina_regras = 0
        self.continuar = False
        self.logo = None

    def update(self):
        confirmar = pressionou(
            pyxel.KEY_RETURN,
            pyxel.KEY_KP_ENTER,
            pyxel.KEY_SPACE,
            pyxel.KEY_Z,
            pyxel.GAMEPAD1_BUTTON_A,
        )

        if self.mostrando_regras:
            if confirmar or pressionou(
                pyxel.KEY_ESCAPE,
                pyxel.KEY_X,
                pyxel.GAMEPAD1_BUTTON_B,
            ):
                self.mostrando_regras = False
                return

            esquerda = pressionou(
                pyxel.KEY_LEFT,
                pyxel.GAMEPAD1_BUTTON_DPAD_LEFT,
            )

            direita = pressionou(
                pyxel.KEY_RIGHT,
                pyxel.GAMEPAD1_BUTTON_DPAD_RIGHT,
            )

            if esquerda != direita:
                passo = 1 if direita else -1

                self.pagina_regras = (
                    self.pagina_regras + passo
                ) % len(PAGINAS_REGRAS)

            return

        cima = pressionou(
            pyxel.KEY_UP,
            pyxel.GAMEPAD1_BUTTON_DPAD_UP,
        )

        baixo = pressionou(
            pyxel.KEY_DOWN,
            pyxel.GAMEPAD1_BUTTON_DPAD_DOWN,
        )

        if cima != baixo:
            passo = 1 if baixo else -1
            self.selecionado = (
                self.selecionado + passo
            ) % 3

            return

        if confirmar:
            if self.selecionado == 0:
                return "INICIAR"

            if self.selecionado == 1:
                self.mostrando_regras = True
                self.pagina_regras = 0
                return

            return "SAIR"

    def desenhar_titulo(self):
        # Criado apenas no primeiro desenho,
        # quando o Pyxel ja foi inicializado.
        if self.logo is None:
            self.logo = pyxel.Image(24, 8)
            self.logo.cls(0)
            self.logo.text(0, 1, "ReTurn", 10)

        # Titulo ampliado e centralizado.
        pyxel.blt(148, 56, self.logo, 0, 0, 24, 8, 0, scale=4)

    def desenhar_regras(self):
        painel(24, 16, 272, 208)

        texto_centralizado("REGRAS DO JOGO", 29, 10)

        pyxel.line(40, 44, 279, 44, 5)

        titulo, paragrafos = PAGINAS_REGRAS[self.pagina_regras]

        texto_centralizado(titulo, 56, 7)

        y = 76

        for paragrafo in paragrafos:
            for linha in textwrap.wrap(
                paragrafo,
                width=59,
            ):
                pyxel.text(42, y, linha, 7)
                y += 9

            y += 5

        pyxel.line(40, 194, 279, 194, 5)

        texto_centralizado("< >: PAGINAS   ESC/ENTER: VOLTAR", 202, 6)
        texto_centralizado(f"{self.pagina_regras + 1} / {len(PAGINAS_REGRAS)}", 214, 10)

    def draw(self):
        desenhar_fundo("menu")

        if self.mostrando_regras:
            self.desenhar_regras()
            return

        painel(62, 24, 196, 192)

        self.desenhar_titulo()

        texto_centralizado("CADA TURNO CONTA", 82, 6)

        pyxel.line(84, 95, 235, 95, 5)

        opcoes = ("CONTINUAR" if self.continuar else "INICIAR", "REGRAS", "SAIR DO JOGO")

        for indice, opcao in enumerate(opcoes):
            y = 108 + indice * 28
            ativo = indice == self.selecionado
            cor = 10 if ativo else 7

            pyxel.rect(82, y, 156, 22, 5 if ativo else 1)
            pyxel.rectb(82, y, 156, 22, 10 if ativo else 5)
            texto_centralizado(opcao, y + 8, cor)

            if ativo:
                pyxel.text(91, y + 8, ">", 10)
                pyxel.text(225, y + 8, "<", 10)

        texto_centralizado("SETAS: MOVER   ENTER/SPACE: OK", 201, 6)

        texto_centralizado("UM ROGUELIKE DE COMBATE POR TURNOS", 226, 7)