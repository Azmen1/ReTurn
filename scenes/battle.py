import pyxel
from entities.enemy import Enemy
from data.balance import MULTIPLICADOR_GOLPE_FORTE, TOTAL_WAVES
from systems.combat import build_turn_order, calcular_cura, calcular_dano
from systems.battle_visuals import BattleVisuals
from systems.items import usar_item_do_inventario
from systems.loot import gerar_loot
from systems.progression import gerar_encontro, verificar_level_up
from data.shop import recompensa_ouro
from systems.sprites import sprite_key_for_enemy
from systems.backgrounds import desenhar_fundo

GAME_OVER = "GAME_OVER"
LEVEL_UP = "LEVEL_UP"
MENU = "MENU"

class BattleState:
	def __init__(self, change_state, player, wave_number=1, advance_wave=None, encounter_stats=None, finish_battle=None, sprite_library=None):
		self.player = player
		self.wave_number = wave_number
		self.advance_wave = advance_wave
		self.finish_battle = finish_battle
		self.sprite_library = sprite_library
		self.visuals = BattleVisuals(sprite_library)
		self.encounter = encounter_stats or gerar_encontro(wave_number)
		self.enemy = Enemy(self.encounter)
		self.change_state = change_state
		self.round_number = 0
		self.battle_log = ["SPACE: NEXT ROUND"]
		self.turn_order = []
		self.turn_index = 0
		self.round_active = False
		self.waiting_player_action = False
		self.waiting_item_menu = False
		self.action_options = ["ATACAR", "ITEM", "DEFENDER", "FUGIR"]
		self.selected_action = 0
		self.selected_item_index = 0
		self.items_per_page = 3
		self.victory_resolved = False
		self.completion_started = False
		self.battle_result_resolved = False
		self.damage_numbers = []
		self.player_actions = 0
		self.turn_actions = 0
		self.item_uses = 0
		self.offensive_actions = 0
		self.enemy_offensive_actions = 0
		self.damage_received = 0
		self.rounds = 0
		self.entry_hp = player.hp
		self.player.defendendo = False
		self.player.contra_ataque = False

	def update(self):
		self.atualizar_numeros_dano()
		
		estava_animando = self.visuals.busy
		self.visuals.update()

        # Ignora entradas inclusive no frame que encerra a animacao.
		if estava_animando or self.visuals.busy:
			return

		if self.completion_started or self.battle_result_resolved:
			return

		if not self.player.esta_vivo():
			self.ir_para_derrota()
			return

		if not self.enemy.esta_vivo():
			self.ir_para_vitoria()
			return

		if self.waiting_player_action:
			if self.waiting_item_menu:
				self.update_item_menu()
			else:
				self.update_player_action_menu()
			
			return

		if pyxel.btnp(pyxel.KEY_SPACE) and not self.round_active:
			self.iniciar_rodada()

	def iniciar_rodada(self):
		if (
			self.visuals.busy
			or self.round_active
			or self.completion_started
			or self.battle_result_resolved
		):
			return
		self.round_number += 1
		self.rounds = self.round_number
		self.turn_order = build_turn_order((self.player, self.enemy))
		self.turn_index = 0
		self.round_active = True

		nomes = {
			self.player: "PLAYER",
			self.enemy: "ENEMY",
		}
		ordem = " -> ".join(nomes[combatente] for combatente in self.turn_order)
		self.battle_log = [f"ROUND {self.round_number}", f"ORDER: {ordem}"]
		print(f"[ROUND {self.round_number}] ORDER: {ordem}")
		self.processar_fila_turnos()

	def processar_fila_turnos(self):
		if (
			self.visuals.busy
			or self.completion_started
			or self.battle_result_resolved
		):
			return
		nomes = {
			self.player: "PLAYER",
			self.enemy: "ENEMY",
		}

		while self.round_active and self.turn_index < len(self.turn_order):
			combatente = self.turn_order[self.turn_index]

			if not combatente.esta_vivo():
				self.turn_index += 1
				continue

			alvo = self.enemy if combatente is self.player else self.player
			if not alvo.esta_vivo():
				break

			if combatente is self.player:
				self.waiting_player_action = True
				self.selected_action = 0
				self.registrar_log("ESCOLHA A ACAO")
				return

			self.executar_acao_inimigo(combatente, alvo, nomes)
			if self.visuals.busy:
				return
			if not self.player.esta_vivo():
				self.round_active = False
				self.waiting_player_action = False
				self.ir_para_derrota()
				return

			if not self.enemy.esta_vivo():
				self.round_active = False
				self.waiting_player_action = False
				self.ir_para_vitoria()
				return

			self.turn_index += 1

		self.round_active = False
		if self.player.esta_vivo() and self.enemy.esta_vivo():
			self.registrar_log("SPACE: NEXT ROUND")

	def executar_acao_inimigo(self, inimigo, alvo, nomes):
		acao = inimigo.escolher_acao()
		if acao == "DEFENDER":
			inimigo.defendendo = True
			self.registrar_log("ENEMY entrou em DEFESA")
			self.visuals.start_defense(inimigo)
		elif acao == "PREPARAR":
			pass
		elif acao == "RECOMPOR":
			inimigo.recompor()
			self.registrar_log("ENEMY RECOMPONDO")
		elif acao == "GOLPE_FORTE":
			if inimigo.preparado:
				self.enemy_offensive_actions += 1
				self.executar_ataque(inimigo, alvo, nomes, MULTIPLICADOR_GOLPE_FORTE)
			else:
				self.registrar_log("GOLPE FORTE CANCELADO")
		else:
			self.enemy_offensive_actions += 1
			self.executar_ataque(inimigo, alvo, nomes)
		inimigo.registrar_acao(acao)
		if self.visuals.busy:
			self.visuals.event.callback = self._continuar_apos_acao_inimigo

	def _continuar_apos_acao_inimigo(self):
		if not self.player.esta_vivo():
			self.round_active = False
			self.waiting_player_action = False
			self.ir_para_derrota()
			return
		if not self.enemy.esta_vivo():
			self.round_active = False
			self.waiting_player_action = False
			self.ir_para_vitoria()
			return
		self.turn_index += 1
		self.processar_fila_turnos()

	def executar_ataque(
        self,
        atacante,
        alvo,
        nomes,
        multiplicador_ataque=1.0,
    ):
		if (
            self.visuals.busy
            or not atacante.esta_vivo()
            or not alvo.esta_vivo()
        ):
			return

		hp_antes = alvo.hp

        # Capturar antes de calcular_dano consumir o contra-ataque.
		contra_ataque = getattr(
            atacante,
            "contra_ataque",
            False,
        )

		dano = calcular_dano(
            atacante,
            alvo,
            multiplicador_ataque,
        )

		if alvo is self.player:
			self.damage_received += dano
	
		if multiplicador_ataque > 1.0 and dano > 0:
			verbo = "GOLPE FORTE"
		else:
			verbo = (
                "contra-atacou"
                if contra_ataque and dano > 0
                else "atacou"
            )

		self.registrar_log(
            f"{nomes[atacante]} {verbo} {nomes[alvo]} ({dano})"
        )

		action = (
            "strong"
            if (
                multiplicador_ataque > 1
                or (contra_ataque and atacante is self.player)
            )
            else "attack"
        )

		self.visuals.start_attack(
            atacante,
            alvo,
            dano,
            action,
            hp_antes,
            on_impact=lambda: self.adicionar_numero_dano(
                alvo,
                dano,
            ),
            on_defeat=lambda: self.registrar_log(
                f"{nomes[alvo]} DERROTADO"
            ),
        )

	def adicionar_numero_dano(self, alvo, dano):
		x, y = (
            (64, 108)
            if alvo is self.player
            else (248, 50)
        )

		self.damage_numbers.append({
            "x": x,
            "y": y,
            "valor": dano,
            "tempo": 30,
        })

	def atualizar_numeros_dano(self):
		for numero in self.damage_numbers:
			numero["y"] -= 1
			numero["tempo"] -= 1
		self.damage_numbers = [numero for numero in self.damage_numbers if numero["tempo"] > 0]

	def update_player_action_menu(self):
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

		confirmou = (
			pyxel.btnp(pyxel.KEY_SPACE)
			or pyxel.btnp(pyxel.KEY_RETURN)
			or pyxel.btnp(pyxel.KEY_KP_ENTER)
			or pyxel.btnp(pyxel.GAMEPAD1_BUTTON_A)
		)
		if confirmou:
			self.executar_acao_player(self.selected_action)

	def update_item_menu(self):
		if not self.player.inventory:
			if pyxel.btnp(pyxel.KEY_ESCAPE) or pyxel.btnp(pyxel.KEY_X):
				self.waiting_item_menu = False
			if pyxel.btnp(pyxel.KEY_SPACE) or pyxel.btnp(pyxel.KEY_RETURN) or pyxel.btnp(pyxel.KEY_KP_ENTER) or pyxel.btnp(pyxel.GAMEPAD1_BUTTON_A):
				self.registrar_log("INVENTARIO VAZIO")
				self.waiting_item_menu = False
			return

		if pyxel.btnp(pyxel.KEY_UP):
			self.selected_item_index = (self.selected_item_index - 1) % len(self.player.inventory)

		if pyxel.btnp(pyxel.KEY_DOWN):
			self.selected_item_index = (self.selected_item_index + 1) % len(self.player.inventory)

		cancelou = pyxel.btnp(pyxel.KEY_ESCAPE) or pyxel.btnp(pyxel.KEY_X)
		if cancelou:
			self.waiting_item_menu = False
			return

		confirmou = (
			pyxel.btnp(pyxel.KEY_SPACE)
			or pyxel.btnp(pyxel.KEY_RETURN)
			or pyxel.btnp(pyxel.KEY_KP_ENTER)
			or pyxel.btnp(pyxel.KEY_Z)
			or pyxel.btnp(pyxel.GAMEPAD1_BUTTON_A)
		)
		if confirmou:
			self.usar_item_selecionado()

	def executar_acao_player(self, action_index):
		if self.visuals.busy or not self.waiting_player_action:
			return
		nomes = {
			self.player: "PLAYER",
			self.enemy: "ENEMY",
		}

		if action_index == 0:  # ATACAR
			self.player_actions += 1
			self.turn_actions += 1
			self.offensive_actions += 1
			self.executar_ataque(self.player, self.enemy, nomes)
			if self.visuals.busy:
				self.visuals.event.callback = self.ir_para_vitoria if not self.enemy.esta_vivo() else self.consumir_turno_player
				return
			if not self.enemy.esta_vivo():
				self.waiting_player_action = False
				self.round_active = False
				self.ir_para_vitoria()
				return
		elif action_index == 1:  # ITEM
			self.abrir_menu_itens()
			return
		elif action_index == 2:  # DEFENDER
			self.player_actions += 1
			self.turn_actions += 1
			self.player.defendendo = True

			self.registrar_log("PLAYER entrou em DEFESA")

			self.visuals.start_defense(
				self.player,
				self.consumir_turno_player,
			)

			return
		elif action_index == 3:  # FUGIR
			self.player_actions += 1
			self.turn_actions += 1
			chance = self.calcular_chance_fuga()
			sucesso = pyxel.rndi(1, 100) <= chance
			if sucesso:
				self.registrar_log(f"PLAYER conseguiu FUGIR ({chance}%)")
				self.change_state(MENU, {"batalha_suspensa": self})
				return
			self.registrar_log(f"PLAYER falhou ao FUGIR ({chance}%)")

		self.consumir_turno_player()

	def registrar_log(self, mensagem):
		self.battle_log.append(mensagem)
		print(mensagem)

	def calcular_chance_fuga(self):
		enemy_speed = max(1, self.enemy.speed)
		speed_ratio = self.player.speed / enemy_speed
		speed_bonus = int((speed_ratio - 1.0) * 25)
		luck_bonus = (self.player.luck - self.enemy.luck) * 3
		chance = 30 + speed_bonus + luck_bonus
		return max(10, min(90, chance))

	def abrir_menu_itens(self):
		self.waiting_item_menu = True
		self.selected_item_index = 0
		if self.player.inventory:
			self.registrar_log("ESCOLHA UM ITEM")
		else:
			self.registrar_log("INVENTARIO VAZIO")

	def usar_item_selecionado(self):
		if self.visuals.busy or not self.waiting_player_action:
			return
		if not self.player.inventory:
			self.waiting_item_menu = False
			return

		index = (
            self.selected_item_index
            % len(self.player.inventory)
        )

		item = self.player.inventory[index]
		hp_antes = self.player.hp

		ok, mensagem, efeito = usar_item_do_inventario(
            self.player,
            item,
        )

		self.registrar_log(mensagem)

		if not ok:
			return

		self.waiting_item_menu = False
		self.waiting_player_action = False
		self.player_actions += 1
		self.item_uses += 1

		# O item continua sem consumir o turno.
		concluir = lambda: setattr(
			self,
            "waiting_player_action",
            True,
        )

		if self.player.hp > hp_antes:
			self.visuals.start_heal(
				self.player,
				hp_antes,
				concluir,
			)
		else:
			self.visuals.start_feedback(
				self.player,
				concluir,
			)

	def consumir_turno_player(self):
		self.waiting_player_action = False
		self.waiting_item_menu = False
		self.turn_index += 1
		self.processar_fila_turnos()

	def ir_para_vitoria(self):
		if self.visuals.busy:
			return
		if self.completion_started or not self.player.esta_vivo() or self.enemy.esta_vivo():
			return
		self.completion_started = True
		self.round_active = False
		self.waiting_player_action = False
		self.waiting_item_menu = False
		payload = self.resolver_recompensa_vitoria()
		niveis_subidos = verificar_level_up(self.player)
		payload.update({
			"wave": self.wave_number,
			"entry_hp": self.entry_hp,
			"exit_hp": self.player.hp,
			"player_actions": self.player_actions,
			"offensive_actions": self.offensive_actions,
			"turn_actions": self.turn_actions,
			"item_uses": self.item_uses,
			"rounds": self.rounds,
			"enemy_offensive_actions": self.enemy_offensive_actions,
			"damage_received": self.damage_received,
			"encounter": self.encounter,
			"niveis_subidos": niveis_subidos,
		})
		if niveis_subidos > 0:
			self.change_state(LEVEL_UP, {
				"niveis_pendentes": niveis_subidos,
				"recompensas": payload,
				"completion_payload": payload,
			})
			return

		self.concluir_onda(payload)

	def ir_para_derrota(self):
		if self.visuals.busy:
			return
		if self.battle_result_resolved:
			return
		self.battle_result_resolved = True
		self.round_active = False
		self.waiting_player_action = False
		if self.finish_battle is not None:
			self.finish_battle(self)
		else:
			self.change_state(GAME_OVER)

	def concluir_onda(self, payload):
		if self.advance_wave is not None:
			self.advance_wave(payload)

	def resolver_recompensa_vitoria(self):
		if self.victory_resolved:
			return {"itens": [], "xp": 0, "gold": 0}

		itens, xp = gerar_loot(self.enemy, self.player)
		gold = recompensa_ouro(self.enemy.tier, self.enemy.category)
		self.player.inventory.extend(itens)
		self.player.xp += xp
		self.player.gold += gold
		self.player.gold_from_combat += gold
		self.victory_resolved = True

		for item in itens:
			self.registrar_log(f"LOOT: {item.nome}")
		self.registrar_log(f"XP +{xp}")
		self.registrar_log(f"OURO +{gold}")

		return {"itens": itens, "xp": xp, "gold": gold, "gold_total": self.player.gold}

	def desenhar_barra_hp(self, x, y, largura, hp, max_hp, cor):
		proporcao = max(0, min(1, hp / max_hp))
		pyxel.rect(x, y, largura, 6, 0)
		pyxel.rect(x, y, int(largura * proporcao), 6, cor)
		pyxel.rectb(x, y, largura, 6, 7)

	def estado_inimigo(self):
		if self.enemy.defendendo:
			return "GUARDA ATIVA"
		return

	def desenhar_arena(self):
		if self.sprite_library is None:
			return

		poses = (
			(self.player, "player", 64, 160, 1),
			(
				self.enemy,
				sprite_key_for_enemy(self.enemy),
				248,
				102,
				-1,
			),
		)

		for entity, key, x, y, facing in poses:
			action, frame, shift = self.visuals.animation(
				entity,
				key,
				facing,
			)

			visible, drop = self.visuals.appearance(entity)

			if visible:
				self.sprite_library.draw(
					key,
					action,
					frame,
					x + shift,
					y + drop,
					facing,
				)

			effect = self.visuals.effect(entity)

			if effect == "impact":
				pyxel.line(
					x - 9, y - 36,
					x + 9, y - 18,
					10,
				)
				pyxel.line(
					x - 9, y - 18,
					x + 9, y - 36,
					7,
				)

			elif effect in ("heal", "feedback"):
				color = 11 if effect == "heal" else 10
				radius = 12 + self.visuals.clock % 8

				pyxel.circb(
					x,
					y - 25,
					radius,
					color,
				)

			if visible and (
				effect == "defense"
				or getattr(entity, "defendendo", False)
			):
				pyxel.rectb(
					x - 20,
					y - 40,
					40,
					36,
					12,
				)

	def draw(self):
		desenhar_fundo("batalha")
		pyxel.text(10, 8, "BATALHA", 10)
		pyxel.text(205, 8, f"ONDA {self.wave_number}/{TOTAL_WAVES} T{self.enemy.tier}", 10)
		pyxel.text(10, 24, self.enemy.name, 8)
		pyxel.text(10, 36, f"NIVEL {self.enemy.level}  {self.enemy.category}", 7)
		self.desenhar_barra_hp(10, 48, 120, self.visuals.hp(self.enemy, self.enemy.hp), self.enemy.max_hp, 8)
		pyxel.text(10, 61, f"HP {self.visuals.hp(self.enemy, self.enemy.hp)}/{self.enemy.max_hp}", 7)
		pyxel.text(196, 126, "PLAYER", 10)
		self.desenhar_barra_hp(196, 140, 114, self.visuals.hp(self.player, self.player.hp), self.player.max_hp, 11)
		pyxel.text(196, 153, f"HP {self.visuals.hp(self.player, self.player.hp)}/{self.player.max_hp}", 7)
		pyxel.text(196, 164, f"NIVEL {self.player.level}  OURO {self.player.gold}", 7)
		bonus_atk = sum(getattr(item, "bonus_atk", 0) for item in self.player.equipamentos.values())
		bonus_defesa = sum(getattr(item, "bonus_defesa", 0) for item in self.player.equipamentos.values())
		pyxel.text(196, 176, f"ATK {self.player.atk + bonus_atk}  DEF {self.player.def_ + bonus_defesa}  SPD {self.player.speed}", 7)
		self.desenhar_arena()
		for numero in self.damage_numbers:
			pyxel.text(numero["x"], numero["y"], f"-{numero['valor']}", 8)
		for idx, line in enumerate(self.battle_log[-1:]):
			pyxel.text(10, 186, line[:74], 7)
		if self.waiting_player_action and not self.visuals.busy:
			if self.waiting_item_menu:
				pyxel.rect(8, 194, 304, 44, 0)
				pyxel.rectb(8, 194, 304, 44, 7)
				pyxel.text(18, 198, "ITENS", 10)
				pyxel.text(218, 198, f"OURO: {self.player.gold}", 10)
				if not self.player.inventory:
					pyxel.text(130, 216, "VAZIO", 5)
				else:
					inicio = (self.selected_item_index // self.items_per_page) * self.items_per_page
					fim = inicio + self.items_per_page
					for idx, item in enumerate(self.player.inventory[inicio:fim], start=inicio):
						cursor = ">" if idx == self.selected_item_index else " "
						pyxel.text(18, 210 + (idx - inicio) * 9, f"{cursor}{item.nome[:22]}", 10 if idx == self.selected_item_index else 7)
					item = self.player.inventory[self.selected_item_index]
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
				pyxel.text(238, 232, "ESC: VOLTAR", 6)
			else:
				pyxel.rect(8, 194, 304, 44, 0)
				pyxel.rectb(8, 194, 304, 44, 7)
				for idx, option in enumerate(self.action_options):
					color = 10 if idx == self.selected_action else 7
					column = idx % 2
					row = idx // 2
					x = 30 + column * 145
					y = 204 + row * 17
					pyxel.rectb(x, y, 130, 12, color)
					pyxel.text(x + 8, y + 3, option, color)