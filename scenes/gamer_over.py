import pyxel
from systems.backgrounds import desenhar_fundo

def ouro_final(payload):
    payload = payload or {}

    if "gold_total" in payload:
        return int(payload["gold_total"])

    return int(
        payload.get("economia", {}).get("saldo_final", 0)
    )


class GameOverState:
    def __init__(self, payload=None):
        self.gold = ouro_final(payload)

    def update(self):
        if pyxel.btnp(pyxel.KEY_SPACE):
            print("Reiniciando para MENU")

    def draw(self):
        desenhar_fundo("final", 160, 120)

        pyxel.text(
            40,
            44,
            "GAME OVER",
            7,
        )

        pyxel.text(
            26,
            60,
            f"OURO FINAL: {self.gold}",
            10,
        )

        pyxel.text(
            22,
            84,
            "SPACE: VOLTAR AO MENU",
            6,
        )


class WaveCompleteState:
    def __init__(self, change_state, payload=None):
        self.change_state = change_state
        self.payload = payload or {}
        self.loot_page = 0
        self.items_per_page = 3

    def update(self):
        itens = self.payload.get("itens", [])

        max_page = max(
            0,
            (len(itens) - 1) // self.items_per_page,
        )

        if pyxel.btnp(pyxel.KEY_LEFT):
            self.loot_page = max(
                0,
                self.loot_page - 1,
            )

        if pyxel.btnp(pyxel.KEY_RIGHT):
            self.loot_page = min(
                max_page,
                self.loot_page + 1,
            )

        if pyxel.btnp(pyxel.KEY_SPACE):
            if self.payload.get("abrir_loja"):
                self.change_state(
                    "SHOP",
                    {
                        "shop_wave": self.payload.get(
                            "shop_wave"
                        )
                    },
                )
            else:
                self.change_state("BATTLE")

    def draw(self):
        desenhar_fundo("final", 160, 120)

        wave = self.payload.get("wave", 0)

        pyxel.text(
            42,
            28,
            f"ONDA {wave} VENCIDA",
            7,
        )

        pyxel.text(
            18,
            42,
            f"XP: +{self.payload.get('xp', 0)}",
            6,
        )

        pyxel.text(
            100,
            42,
            f"OURO: +{self.payload.get('gold', 0)}",
            10,
        )

        pyxel.text(
            18,
            52,
            f"ACOES: {self.payload.get('player_actions', 0)}",
            6,
        )

        if self.payload.get("hp_recovered", 0):
            pyxel.text(
                18,
                62,
                f"HP RECUPERADO: +{self.payload['hp_recovered']}",
                10,
            )

        itens = self.payload.get("itens", [])
        inicio = self.loot_page * self.items_per_page

        pagina = itens[
            inicio:inicio + self.items_per_page
        ]

        pyxel.text(18, 72, "LOOT:", 10)

        if pagina:
            for indice, item in enumerate(pagina):
                pyxel.text(
                    42,
                    72 + indice * 8,
                    item.nome[:19],
                    7,
                )

            if len(itens) > self.items_per_page:
                total_paginas = (
                    len(itens) - 1
                ) // self.items_per_page + 1

                pyxel.text(
                    122,
                    72,
                    f"{self.loot_page + 1}/{total_paginas}",
                    6,
                )
        else:
            pyxel.text(42, 72, "NENHUM", 5)

        proximo = (
            "SPACE: IR A LOJA"
            if self.payload.get("abrir_loja")
            else "SPACE: PROXIMA ONDA"
        )

        pyxel.text(20, 108, proximo, 6)


class VictoryState:
    def __init__(self, payload=None):
        payload = payload or {}

        self.payload = payload
        self.gold = ouro_final(payload)
        self.xp = int(payload.get("xp", 0))
        self.itens = payload.get("itens", [])

        self.loot_page = 0
        self.items_per_page = 3

    def update(self):
        max_page = max(
            0,
            (len(self.itens) - 1) // self.items_per_page,
        )

        if pyxel.btnp(pyxel.KEY_LEFT):
            self.loot_page = max(
                0,
                self.loot_page - 1,
            )

        if pyxel.btnp(pyxel.KEY_RIGHT):
            self.loot_page = min(
                max_page,
                self.loot_page + 1,
            )

        if pyxel.btnp(pyxel.KEY_SPACE):
            print("Reiniciando para MENU")

    def draw(self):
        desenhar_fundo("final", 160, 120)
        pyxel.text(48, 12, "VITORIA", 7)
        pyxel.text(
            8,
            28,
            f"XP GANHO: {self.xp}",
            6,
        )

        pyxel.text(
            8,
            40,
            f"OURO FINAL: {self.gold}",
            10,
        )

        inicio = self.loot_page * self.items_per_page

        pagina = self.itens[
            inicio:inicio + self.items_per_page
        ]

        pyxel.text(8, 54, "LOOT:", 10)

        if pagina:
            for indice, item in enumerate(pagina):
                pyxel.text(
                    8,
                    66 + indice * 8,
                    item.nome[:35],
                    10,
                )

            if len(self.itens) > self.items_per_page:
                total_paginas = (
                    len(self.itens) - 1
                ) // self.items_per_page + 1

                pyxel.text(
                    116,
                    54,
                    f"{self.loot_page + 1}/{total_paginas}",
                    6,
                )

                pyxel.text(
                    8,
                    92,
                    "L/R: PAGINA DO LOOT",
                    6,
                )
        else:
            pyxel.text(8, 66, "NENHUM", 5)

        duracao = self.payload.get("duration_seconds")

        if duracao is not None:
            pyxel.text(
                8,
                104,
                f"DURACAO: {duracao}s",
                6,
            )

        pyxel.text(
            22,
            112,
            "SPACE: VOLTAR AO MENU",
            6,
        )