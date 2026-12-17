"""Cena de batalha em Pyxel: apenas entrada do usuário, animações e renderização."""

import pyxel

from return_game.core.battle import BattleEngine, calcular_cura
from return_game.core.config import TOTAL_WAVES
from return_game.core.models import BattleStepResult
from return_game.ui.assets import desenhar_fundo, sprite_key_for_enemy
from return_game.ui.visuals import (
    BattleVisuals,
    cancelou,
    confirmou,
    moveu_baixo,
    moveu_cima,
    moveu_direita,
    moveu_esquerda,
    texto_centralizado,
)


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

        if confirmou() and not self.engine.round_active:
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
            alvo_nome = "JOGADOR" if step.target is self.player else "INIMIGO"
            self.visuals.start_attack(
                step.actor,
                step.target,
                step.damage,
                step.action_style,
                step.hp_before,
                callback=callback,
                on_impact=lambda: self._adicionar_numero_dano(step.target, step.damage),
                on_defeat=lambda: self.engine.registrar_log(f"{alvo_nome} DERROTADO"),
                status_before={
                    step.actor: (False, step.attacker_was_countering),
                    step.target: (step.target_was_defending, step.target_had_counter),
                },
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

        if moveu_cima():
            row = (row - 1) % 2
        if moveu_baixo():
            row = (row + 1) % 2
        if moveu_esquerda():
            column = (column - 1) % 2
        if moveu_direita():
            column = (column + 1) % 2

        self.selected_action = row * 2 + column

        if confirmou():
            self._executar_acao_player(self.selected_action)

    def _update_item_menu(self) -> None:
        if not self.player.inventory:
            if cancelou():
                self.waiting_item_menu = False
            elif confirmou():
                self.engine.registrar_log("INVENTARIO VAZIO")
                self.waiting_item_menu = False
            return

        if moveu_cima():
            self.selected_item_index = (self.selected_item_index - 1) % len(self.player.inventory)
        if moveu_baixo():
            self.selected_item_index = (self.selected_item_index + 1) % len(self.player.inventory)

        if cancelou():
            self.waiting_item_menu = False
            return

        if confirmou():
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
            if not step.ok:
                return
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
        if alvo is self.player:
            x, y, tempo = 64, 120, 24
        else:
            x, y, tempo = 248, 50, 24
        self.damage_numbers.append({"x": x, "y": y, "valor": dano, "tempo": tempo})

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
        preparado = bool(getattr(entity, "preparado", False))
        defendendo = self.visuals.is_defending(entity)
        contra = self.visuals.has_counter(entity)

        if preparado and contra:
            return "PREPARADO+CONTRA", 9
        if preparado:
            return "PREPARADO!", 9
        if defendendo and contra:
            return "GUARDA + CONTRA", 10
        if defendendo:
            return "GUARDA ATIVA", 12
        if contra:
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
                escala = None
                if entity is self.enemy and self.enemy.category == "ELITE":
                    escala = self.sprite_library.specs[key].scale * 1.12
                self.sprite_library.draw(key, action, frame, x + shift, y + drop, facing, scale=escala)

            effect = self.visuals.effect(entity)
            if effect == "impact":
                pyxel.line(x - 9, y - 36, x + 9, y - 18, 10)
                pyxel.line(x - 9, y - 18, x + 9, y - 36, 7)
            elif effect in ("heal", "feedback"):
                color = 11 if effect == "heal" else 10
                radius = 12 + self.visuals.clock % 8
                pyxel.circb(x, y - 25, radius, color)

            if visible and (effect == "defense" or self.visuals.is_defending(entity)):
                pyxel.rectb(x - 20, y - 40, 40, 36, 12)

    def draw(self) -> None:
        desenhar_fundo("batalha")

        # Desenha a arena antes dos paineis para evitar sobreposicao sobre o HUD.
        self._desenhar_arena()

        pyxel.rect(6, 4, 308, 11, 0)
        pyxel.text(10, 7, "BATALHA", 10)
        onda_txt = f"ONDA {self.engine.wave_number}/{TOTAL_WAVES} T{self.enemy.tier}"
        pyxel.text(310 - len(onda_txt) * 4, 7, onda_txt, 10)

        # Painel de status do inimigo
        pyxel.rect(6, 18, 134, 62, 1)
        pyxel.rectb(6, 18, 134, 62, 10 if self.enemy.category == "ELITE" else 5)
        cor_nome = 10 if self.enemy.category == "ELITE" else (9 if self.enemy.category == "CHEFE" else 14)
        pyxel.text(11, 22, self.enemy.name[:30], cor_nome)
        pyxel.text(11, 33, f"NIVEL {self.enemy.level}  {self.enemy.category}", 7)

        enemy_hp = self.visuals.hp(self.enemy, self.enemy.hp)
        self._desenhar_barra_hp(11, 44, 122, enemy_hp, self.enemy.max_hp, 8)
        pyxel.text(11, 54, f"HP {enemy_hp}/{self.enemy.max_hp}", 7)
        enemy_status = self._status_combatente(self.enemy)
        if enemy_status is not None:
            pyxel.text(11, 66, enemy_status[0], enemy_status[1])

        # Painel de status do jogador
        pyxel.rect(190, 110, 124, 70, 1)
        pyxel.rectb(190, 110, 124, 70, 5)
        player_status = self._status_combatente(self.player)
        if player_status is not None:
            pyxel.text(196, 114, player_status[0], player_status[1])
        pyxel.text(196, 123, "JOGADOR", 10)
        player_hp = self.visuals.hp(self.player, self.player.hp)
        self._desenhar_barra_hp(196, 134, 112, player_hp, self.player.max_hp, 11)
        pyxel.text(196, 144, f"HP {player_hp}/{self.player.max_hp}", 7)
        pyxel.text(196, 155, f"NIVEL {self.player.level}  OURO {self.player.gold}", 7)
        pyxel.text(
            196,
            166,
            f"ATQ {self.player.ataque_total()}  DEF {self.player.defesa_total()}  VEL {self.player.speed}",
            7,
        )

        for numero in self.damage_numbers:
            pyxel.text(numero["x"], numero["y"], f"-{numero['valor']}", 14)

        pyxel.rect(8, 183, 304, 9, 0)
        for line in self.engine.battle_log[-1:]:
            pyxel.text(12, 185, line[:74], 7)

        if self.waiting_player_action and not self.visuals.busy:
            if self.waiting_item_menu:
                self._desenhar_menu_itens()
            else:
                self._desenhar_menu_acoes()
        elif (
            not self.visuals.busy
            and not self.engine.round_active
            and not self.completion_started
            and not self.battle_result_resolved
            and self.player.esta_vivo()
            and self.enemy.esta_vivo()
        ):
            pyxel.rect(8, 194, 304, 44, 0)
            pyxel.rectb(8, 194, 304, 44, 5)
            texto_centralizado("ENTER / ESPACO: INICIAR RODADA", 213, 10)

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
                resumo = f"ATQ +{item.bonus_atk}"
            elif item.tipo == "armadura":
                resumo = f"DEF +{item.bonus_defesa}"
            elif item.tipo == "cura" or item.habilidade == "cura":
                resumo = f"CURA +{calcular_cura(item, self.player)} HP"
            elif item.tipo == "buff_atk" or item.habilidade == "buff_atk":
                resumo = f"ATQ +{item.valor}"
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
