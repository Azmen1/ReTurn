"""Cena de batalha em Pyxel: apenas entrada do usuário, animações e renderização."""

import pyxel

from return_game.core.battle import BattleEngine, calcular_cura
from return_game.core.config import TOTAL_WAVES
from return_game.core.models import BattleStepResult
from return_game.ui.assets import desenhar_fundo, sprite_key_for_enemy
from return_game.ui.visuals import BattleVisuals, pressionou


class BattleScene:
    ACTION_OPTIONS = ("ATACAR", "ITEM", "DEFENDER", "FUGIR")
    ITEMS_PER_PAGE = 3

    def __init__(
        self,
        engine: BattleEngine,
        on_victory,
        on_defeat,
        on_flee,
        sprite_library=None,
    ):
        self.engine = engine
        self.player = engine.player
        self.enemy = engine.enemy
        self.on_victory = on_victory
        self.on_defeat = on_defeat
        self.on_flee = on_flee
        self.sprite_library = sprite_library
        self.visuals = BattleVisuals(sprite_library)

        self.waiting_player_action = (
            engine.round_active and engine.next_actor() is engine.player
        )
        self.waiting_item_menu = False
        self.selected_action = 0
        self.selected_item_index = 0
        self.completion_started = False
        self.battle_result_resolved = False
        self.damage_numbers: list[dict[str, int]] = []

    def update(self) -> None:
        self._atualizar_numeros_dano()

        estava_animando = self.visuals.busy
        self.visuals.update()

        # Ignora entradas inclusive no frame que encerra a animação.
        if estava_animando or self.visuals.busy:
            return

        if self.completion_started or self.battle_result_resolved:
            return

        if self.engine.is_defeat():
            self._ir_para_derrota()
            return

        if self.engine.is_victory():
            self._ir_para_vitoria()
            return

        if self.waiting_player_action:
            if self.waiting_item_menu:
                self._update_item_menu()
            else:
                self._update_player_action_menu()
            return

        if pyxel.btnp(pyxel.KEY_SPACE) and not self.engine.round_active:
            self.engine.start_round()
            self._processar_fila_turnos()

    def _processar_fila_turnos(self) -> None:
        if self.visuals.busy or self.completion_started or self.battle_result_resolved:
            return

        while self.engine.round_active:
            if self.engine.is_defeat():
                self.engine.round_active = False
                self.waiting_player_action = False
                self._ir_para_derrota()
                return
            if self.engine.is_victory():
                self.engine.round_active = False
                self.waiting_player_action = False
                self._ir_para_vitoria()
                return

            actor = self.engine.next_actor()
            if actor is None:
                break

            if actor is self.player:
                self.waiting_player_action = True
                self.selected_action = 0
                self.engine.registrar_log("ESCOLHA A ACAO")
                return

            step = self.engine.step_enemy()
            if self._animar_passo(step, self._apos_turno_inimigo):
                return

            if self.engine.is_defeat():
                self.engine.round_active = False
                self.waiting_player_action = False
                self._ir_para_derrota()
                return
            if self.engine.is_victory():
                self.engine.round_active = False
                self.waiting_player_action = False
                self._ir_para_vitoria()
                return

            self.engine.advance_turn()

        self.engine.end_round()

    def _animar_passo(self, step: BattleStepResult, callback) -> bool:
        if step.kind == "attack":
            alvo_nome = "PLAYER" if step.target is self.player else "ENEMY"
            self.visuals.start_attack(
                step.actor,
                step.target,
                step.damage,
                step.action_style,
                step.hp_before,
                callback=callback,
                on_impact=lambda: self._adicionar_numero_dano(step.target, step.damage),
                on_defeat=lambda: self.engine.registrar_log(f"{alvo_nome} DERROTADO"),
            )
            return True

        if step.kind == "defense":
            self.visuals.start_defense(step.actor, callback=callback)
            return True

        if step.kind == "heal":
            self.visuals.start_heal(step.target, step.hp_before, callback=callback)
            return True

        if step.kind in ("feedback", "prepare", "recover", "flee_failed"):
            alvo = step.actor if step.actor is not None else step.target
            self.visuals.start_feedback(alvo, callback=callback)
            return True

        return False

    def _apos_turno_inimigo(self) -> None:
        if self.engine.is_defeat():
            self.engine.round_active = False
            self.waiting_player_action = False
            self._ir_para_derrota()
            return
        if self.engine.is_victory():
            self.engine.round_active = False
            self.waiting_player_action = False
            self._ir_para_vitoria()
            return
        self.engine.advance_turn()
        self._processar_fila_turnos()

    def _consumir_turno_player(self) -> None:
        self.waiting_player_action = False
        self.waiting_item_menu = False
        self.engine.advance_turn()
        self._processar_fila_turnos()

    def _update_player_action_menu(self) -> None:
        row = self.selected_action // 2
        column = self.selected_action % 2

        if pyxel.btnp(pyxel.KEY_UP):
            row = (row - 1) % 2
        if pyxel.btnp(pyxel.KEY_DOWN):
            row = (row + 1) % 2
        if pyxel.btnp(pyxel.KEY_LEFT):
            column = (column - 1) % 2
        if pyxel.btnp(pyxel.KEY_RIGHT):
            column = (column + 1) % 2

        self.selected_action = row * 2 + column

        if pressionou(
            pyxel.KEY_SPACE,
            pyxel.KEY_RETURN,
            pyxel.KEY_KP_ENTER,
            pyxel.GAMEPAD1_BUTTON_A,
        ):
            self._executar_acao_player(self.selected_action)

    def _update_item_menu(self) -> None:
        if not self.player.inventory:
            if pressionou(pyxel.KEY_ESCAPE, pyxel.KEY_X):
                self.waiting_item_menu = False
            elif pressionou(
                pyxel.KEY_SPACE,
                pyxel.KEY_RETURN,
                pyxel.KEY_KP_ENTER,
                pyxel.GAMEPAD1_BUTTON_A,
            ):
                self.engine.registrar_log("INVENTARIO VAZIO")
                self.waiting_item_menu = False
            return

        if pyxel.btnp(pyxel.KEY_UP):
            self.selected_item_index = (self.selected_item_index - 1) % len(self.player.inventory)
        if pyxel.btnp(pyxel.KEY_DOWN):
            self.selected_item_index = (self.selected_item_index + 1) % len(self.player.inventory)

        if pressionou(pyxel.KEY_ESCAPE, pyxel.KEY_X):
            self.waiting_item_menu = False
            return

        if pressionou(
            pyxel.KEY_SPACE,
            pyxel.KEY_RETURN,
            pyxel.KEY_KP_ENTER,
            pyxel.KEY_Z,
            pyxel.GAMEPAD1_BUTTON_A,
        ):
            self._usar_item_selecionado()

    def _executar_acao_player(self, action_index: int) -> None:
        if self.visuals.busy or not self.waiting_player_action:
            return

        if action_index == 0:  # ATACAR
            step = self.engine.player_attack()
            callback = self._ir_para_vitoria if self.engine.is_victory() else self._consumir_turno_player
            if self._animar_passo(step, callback):
                return
            if self.engine.is_victory():
                self.waiting_player_action = False
                self.engine.round_active = False
                self._ir_para_vitoria()
                return
            self._consumir_turno_player()

        elif action_index == 1:  # ITEM
            self.waiting_item_menu = True
            self.selected_item_index = 0
            self.engine.registrar_log("ESCOLHA UM ITEM" if self.player.inventory else "INVENTARIO VAZIO")

        elif action_index == 2:  # DEFENDER
            step = self.engine.player_defend()
            self._animar_passo(step, self._consumir_turno_player)

        elif action_index == 3:  # FUGIR
            step = self.engine.player_flee()
            if step.kind == "fled":
                self.on_flee(self.engine)
                return
            self.waiting_player_action = False
            if self._animar_passo(step, self._consumir_turno_player):
                return
            self._consumir_turno_player()

    def _usar_item_selecionado(self) -> None:
        if self.visuals.busy or not self.waiting_player_action:
            return
        if not self.player.inventory:
            self.waiting_item_menu = False
            return

        step = self.engine.player_use_item(self.selected_item_index)
        if not step.ok:
            return

        self.waiting_item_menu = False
        self.waiting_player_action = False
        self._animar_passo(step, lambda: setattr(self, "waiting_player_action", True))

    def _ir_para_vitoria(self) -> None:
        if self.visuals.busy or self.completion_started or not self.engine.is_victory():
            return
        self.completion_started = True
        self.waiting_player_action = False
        self.waiting_item_menu = False
        outcome = self.engine.resolve_victory()
        self.on_victory(outcome)

    def _ir_para_derrota(self) -> None:
        if self.visuals.busy or self.battle_result_resolved:
            return
        self.battle_result_resolved = True
        self.engine.round_active = False
        self.waiting_player_action = False
        self.on_defeat(self.engine)

    def _adicionar_numero_dano(self, alvo, dano: int) -> None:
        x, y = (64, 108) if alvo is self.player else (248, 50)
        self.damage_numbers.append({"x": x, "y": y, "valor": dano, "tempo": 30})

    def _atualizar_numeros_dano(self) -> None:
        for numero in self.damage_numbers:
            numero["y"] -= 1
            numero["tempo"] -= 1
        self.damage_numbers = [n for n in self.damage_numbers if n["tempo"] > 0]

    def _desenhar_barra_hp(self, x: int, y: int, largura: int, hp: int, max_hp: int, cor: int) -> None:
        proporcao = max(0.0, min(1.0, hp / max_hp)) if max_hp > 0 else 0.0
        preenchido = max(1, int(largura * proporcao)) if hp > 0 and max_hp > 0 else 0
        pyxel.rect(x, y, largura, 6, 0)
        pyxel.rect(x, y, preenchido, 6, cor)
        pyxel.rectb(x, y, largura, 6, 7)

    def _status_combatente(self, entity) -> tuple[str, int] | None:
        if getattr(entity, "preparado", False):
            return "PREPARADO!", 9
        if getattr(entity, "defendendo", False):
            return "GUARDA ATIVA", 12
        if getattr(entity, "contra_ataque", False):
            return "CONTRA-ATAQUE", 10
        return None

    def _desenhar_arena(self) -> None:
        if self.sprite_library is None:
            return

        poses = (
            (self.player, "player", 64, 160, 1),
            (self.enemy, sprite_key_for_enemy(self.enemy), 248, 102, -1),
        )

        for entity, key, x, y, facing in poses:
            action, frame, shift = self.visuals.animation(entity, key, facing)
            visible, drop = self.visuals.appearance(entity)

            if visible:
                self.sprite_library.draw(key, action, frame, x + shift, y + drop, facing)

            effect = self.visuals.effect(entity)
            if effect == "impact":
                pyxel.line(x - 9, y - 36, x + 9, y - 18, 10)
                pyxel.line(x - 9, y - 18, x + 9, y - 36, 7)
            elif effect in ("heal", "feedback"):
                color = 11 if effect == "heal" else 10
                radius = 12 + self.visuals.clock % 8
                pyxel.circb(x, y - 25, radius, color)

            if visible and (effect == "defense" or getattr(entity, "defendendo", False)):
                pyxel.rectb(x - 20, y - 40, 40, 36, 12)

    def draw(self) -> None:
        desenhar_fundo("batalha")
        pyxel.text(10, 8, "BATALHA", 10)
        pyxel.text(205, 8, f"ONDA {self.engine.wave_number}/{TOTAL_WAVES} T{self.enemy.tier}", 10)
        pyxel.text(10, 24, self.enemy.name, 8)
        pyxel.text(10, 36, f"NIVEL {self.enemy.level}  {self.enemy.category}", 7)

        enemy_hp = self.visuals.hp(self.enemy, self.enemy.hp)
        self._desenhar_barra_hp(10, 48, 120, enemy_hp, self.enemy.max_hp, 8)
        pyxel.text(10, 61, f"HP {enemy_hp}/{self.enemy.max_hp}", 7)
        enemy_status = self._status_combatente(self.enemy)
        if enemy_status is not None:
            pyxel.text(10, 71, enemy_status[0], enemy_status[1])

        player_status = self._status_combatente(self.player)
        if player_status is not None:
            pyxel.text(196, 116, player_status[0], player_status[1])
        pyxel.text(196, 126, "PLAYER", 10)
        player_hp = self.visuals.hp(self.player, self.player.hp)
        self._desenhar_barra_hp(196, 140, 114, player_hp, self.player.max_hp, 11)
        pyxel.text(196, 153, f"HP {player_hp}/{self.player.max_hp}", 7)
        pyxel.text(196, 164, f"NIVEL {self.player.level}  OURO {self.player.gold}", 7)
        pyxel.text(
            196,
            176,
            f"ATK {self.player.ataque_total()}  DEF {self.player.defesa_total()}  SPD {self.player.speed}",
            7,
        )

        self._desenhar_arena()

        for numero in self.damage_numbers:
            pyxel.text(numero["x"], numero["y"], f"-{numero['valor']}", 8)

        for line in self.engine.battle_log[-1:]:
            pyxel.text(10, 186, line[:74], 7)

        if self.waiting_player_action and not self.visuals.busy:
            if self.waiting_item_menu:
                self._desenhar_menu_itens()
            else:
                self._desenhar_menu_acoes()

    def _desenhar_menu_itens(self) -> None:
        pyxel.rect(8, 194, 304, 44, 0)
        pyxel.rectb(8, 194, 304, 44, 7)
        pyxel.text(18, 198, "ITENS", 10)
        pyxel.text(218, 198, f"OURO: {self.player.gold}", 10)

        if not self.player.inventory:
            pyxel.text(130, 216, "VAZIO", 5)
        else:
            sel = self.selected_item_index % len(self.player.inventory)
            inicio = (sel // self.ITEMS_PER_PAGE) * self.ITEMS_PER_PAGE
            fim = inicio + self.ITEMS_PER_PAGE
            for idx, item in enumerate(self.player.inventory[inicio:fim], start=inicio):
                cursor = ">" if idx == sel else " "
                cor = 10 if idx == sel else 7
                pyxel.text(18, 210 + (idx - inicio) * 9, f"{cursor}{item.nome[:22]}", cor)

            item = self.player.inventory[sel]
            if item.tipo == "arma":
                resumo = f"ATK +{item.bonus_atk}"
            elif item.tipo == "armadura":
                resumo = f"DEF +{item.bonus_defesa}"
            elif item.tipo == "cura" or item.habilidade == "cura":
                resumo = f"CURA +{calcular_cura(item, self.player)} HP"
            elif item.tipo == "buff_atk" or item.habilidade == "buff_atk":
                resumo = f"ATK +{item.valor}"
            elif item.tipo == "buff_defesa" or item.habilidade == "buff_defesa":
                resumo = f"DEF +{item.valor}"
            else:
                resumo = item.tipo
            pyxel.text(178, 210, resumo[:18], 10)
            if len(self.player.inventory) > self.ITEMS_PER_PAGE:
                pagina = (sel // self.ITEMS_PER_PAGE) + 1
                total = (len(self.player.inventory) + self.ITEMS_PER_PAGE - 1) // self.ITEMS_PER_PAGE
                pyxel.text(178, 229, f"PAG {pagina}/{total}", 6)

        pyxel.text(238, 229, "ESC: VOLTAR", 6)

    def _desenhar_menu_acoes(self) -> None:
        pyxel.rect(8, 194, 304, 44, 0)
        pyxel.rectb(8, 194, 304, 44, 7)
        for idx, option in enumerate(self.ACTION_OPTIONS):
            color = 10 if idx == self.selected_action else 7
            column = idx % 2
            row = idx // 2
            x = 30 + column * 145
            y = 204 + row * 17
            pyxel.rectb(x, y, 130, 12, color)
            pyxel.text(x + 8, y + 3, option, color)
