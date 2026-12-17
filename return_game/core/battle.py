"""Regras de combate, uso de itens, geração de loot e motor de batalha puro."""

from math import ceil, floor
import random
from typing import Any, Iterable

from return_game.core.config import (
    ARMOR_ITEMS,
    CONSUMABLE_ITEMS,
    DANO_MINIMO,
    DEFESA_ESCALA,
    MULTIPLICADOR_CONTRA_ATAQUE,
    MULTIPLICADOR_DEFENDER,
    MULTIPLICADOR_GOLPE_FORTE,
    TOTEM_ITEMS,
    WEAPON_ITEMS,
    recompensa_ouro,
)
from return_game.core.models import BattleStepResult, Enemy, Item, Player, WaveOutcome


def build_turn_order(combatants: Iterable[Any]) -> list[Any]:
    return sorted(
        combatants,
        key=lambda entity: (entity.speed, entity.luck),
        reverse=True,
    )


def obter_ataque_total(combatente: Any) -> int:
    if hasattr(combatente, "ataque_total"):
        return combatente.ataque_total()
    equipamentos = getattr(combatente, "equipamentos", {})
    bonus = sum(getattr(item, "bonus_atk", 0) for item in equipamentos.values())
    return max(0, int(combatente.atk + bonus))


def obter_defesa_total(combatente: Any) -> int:
    if hasattr(combatente, "defesa_total"):
        return combatente.defesa_total()
    equipamentos = getattr(combatente, "equipamentos", {})
    bonus = sum(getattr(item, "bonus_defesa", 0) for item in equipamentos.values())
    return max(0, int(combatente.def_ + bonus))


def aplicar_dano(alvo: Any, dano: int) -> int:
    """Retorna o HP efetivamente perdido, sem incluir excesso de dano."""
    hp_anterior = max(0, int(alvo.hp))
    dano_aplicado = min(hp_anterior, max(0, int(dano)))
    alvo.hp = hp_anterior - dano_aplicado
    return dano_aplicado


def calcular_cura(item: Any, alvo: Any) -> int:
    """Calcula a cura efetiva sem permitir ressurreição ou excesso de HP."""
    if getattr(alvo, "hp", 0) <= 0:
        return 0
    percentual = getattr(item, "percentual_cura", None)
    if percentual is None:
        potencial = int(getattr(item, "valor", 0))
    else:
        potencial = ceil(float(percentual) * int(alvo.max_hp))
    return min(max(0, potencial), max(0, int(alvo.max_hp) - int(alvo.hp)))


def calcular_dano_bruto(atacante: Any, alvo: Any, multiplicador_ataque: float = 1.0) -> int:
    """Prevê o dano após mitigação, sem alterar HP nem consumir efeitos."""
    if atacante.hp <= 0 or alvo.hp <= 0:
        return 0

    ataque = obter_ataque_total(atacante)
    defesa = obter_defesa_total(alvo)
    if ataque == 0:
        return 0

    multiplicador_contra = (
        MULTIPLICADOR_CONTRA_ATAQUE if getattr(atacante, "contra_ataque", False) else 1.0
    )
    dano = ataque * max(multiplicador_ataque, multiplicador_contra)
    dano *= DEFESA_ESCALA / (DEFESA_ESCALA + defesa)

    if getattr(alvo, "defendendo", False):
        dano *= MULTIPLICADOR_DEFENDER

    # Arredonda uma única vez: 2.5 -> 3. Ataques positivos causam ao menos 1.
    return max(DANO_MINIMO, floor(dano + 0.5))


def calcular_dano(atacante: Any, alvo: Any, multiplicador_ataque: float = 1.0) -> int:
    """Resolve um ataque completo e retorna o HP efetivamente removido."""
    dano = calcular_dano_bruto(atacante, alvo, multiplicador_ataque)
    if dano <= 0:
        return 0

    estava_defendendo = getattr(alvo, "defendendo", False)
    dano_aplicado = aplicar_dano(alvo, dano)

    # O bônus vale para um ataque e não se acumula.
    atacante.contra_ataque = False

    if estava_defendendo:
        # A guarda protege o próximo golpe, mesmo em outra rodada.
        alvo.defendendo = False
        alvo.contra_ataque = alvo.hp > 0

    return dano_aplicado


def slot_equipamento(item: Item) -> str | None:
    if item.tipo in ("arma", "armadura"):
        return item.tipo
    return None


def equipar_item(player: Player, item: Item) -> tuple[bool, str]:
    slot = slot_equipamento(item)
    if slot is None:
        return False, "ITEM NAO EQUIPAVEL"
    anterior = player.equipamentos[slot]
    player.equipamentos[slot] = item
    if anterior is not None:
        player.inventory.append(anterior)
    return True, f"PLAYER equipou {item.nome}"


def desequipar_item(player: Player, slot: str) -> tuple[bool, str]:
    if slot not in ("arma", "armadura"):
        return False, "SLOT INVALIDO"
    item = player.equipamentos.get(slot)
    if item is None:
        return False, "SLOT VAZIO"
    player.equipamentos[slot] = None
    player.inventory.append(item)
    return True, f"PLAYER desequipou {item.nome}"


def aplicar_consumivel(player: Player, item: Item) -> tuple[bool, str, dict[str, Any]]:
    if item.tipo == "cura" or (item.tipo == "totem" and item.habilidade == "cura"):
        cura = calcular_cura(item, player)
        if cura <= 0:
            return False, "SEM HP PARA RECUPERAR", {"tipo": "cura", "valor": 0}
        player.hp += cura
        return True, f"PLAYER usou {item.nome} (+{cura} HP)", {"tipo": "cura", "valor": cura}

    if item.tipo == "buff_atk" or (item.tipo == "totem" and item.habilidade == "buff_atk"):
        player.atk += int(item.valor)
        return (
            True,
            f"PLAYER usou {item.nome} (+{item.valor} ATK)",
            {"tipo": "buff_atk", "valor": int(item.valor)},
        )

    if item.tipo == "buff_defesa" or (item.tipo == "totem" and item.habilidade == "buff_defesa"):
        player.def_ += int(item.valor)
        return (
            True,
            f"PLAYER usou {item.nome} (+{item.valor} DEF)",
            {"tipo": "buff_defesa", "valor": int(item.valor)},
        )

    return False, "ITEM NAO UTILIZAVEL", {"tipo": item.tipo, "valor": 0}


def usar_item_do_inventario(player: Player, item: Item) -> tuple[bool, str, dict[str, Any] | None]:
    if item not in player.inventory:
        return False, "ITEM NAO ESTA NO INVENTARIO", None
    if slot_equipamento(item) is not None:
        ok, mensagem = equipar_item(player, item)
        if ok:
            player.inventory.remove(item)
        return ok, mensagem, {"tipo": "equipamento", "valor": 0}
    ok, mensagem, efeito = aplicar_consumivel(player, item)
    if ok:
        player.inventory.remove(item)
    return ok, mensagem, efeito


def gerar_loot(enemy: Enemy, player: Player | None = None, rng: Any = None) -> tuple[list[Item], int]:
    """Gera itens e XP obtidos ao derrotar um inimigo."""
    rng = random if rng is None else rng
    luck = int(getattr(player if player is not None else enemy, "luck", 0))
    nivel = int(getattr(enemy, "level", 1))
    xp = int(getattr(enemy, "xp_reward", 0))
    if xp <= 0:
        xp = max(
            1,
            8 + (nivel * 4) + int(getattr(enemy, "atk", 0)) + int(getattr(enemy, "def_", 0)) // 2,
        )

    itens: list[Item] = []

    chance_pocao = min(85, 35 + (nivel * 8) + (luck * 3))
    if rng.randint(1, 100) <= chance_pocao:
        itens.append(Item(**CONSUMABLE_ITEMS["pocao"]))

    chance_extra = min(40, max(0, (nivel - 2) * 12))
    if rng.randint(1, 100) <= chance_extra:
        itens.append(Item(**CONSUMABLE_ITEMS["pocao_grande"]))

    chance_equipamento = min(55, 10 + (nivel * 8) + (luck * 2))
    if rng.randint(1, 100) <= chance_equipamento:
        catalogo = WEAPON_ITEMS if rng.randint(0, 1) == 0 else ARMOR_ITEMS
        itens.append(Item(**rng.choice(list(catalogo.values()))))

    chance_totem = min(35, max(0, (nivel - 1) * 8 + luck))
    if rng.randint(1, 100) <= chance_totem:
        itens.append(Item(**rng.choice(list(TOTEM_ITEMS.values()))))

    return itens, xp


class BattleEngine:
    """Orquestrador puro de uma batalha (independente de Pyxel e animações)."""

    def __init__(
        self,
        player: Player,
        wave_number: int = 1,
        encounter_stats: dict[str, Any] | None = None,
        rng: Any = None,
    ):
        from return_game.core.campaign import gerar_encontro

        self.rng = random if rng is None else rng
        self.player = player
        self.wave_number = wave_number
        self.encounter = encounter_stats if encounter_stats is not None else gerar_encontro(wave_number, rng=self.rng)
        self.enemy = Enemy(self.encounter)

        self.round_number = 0
        self.rounds = 0
        self.turn_order: list[Any] = []
        self.turn_index = 0
        self.round_active = False
        self.battle_log: list[str] = ["SPACE: NEXT ROUND"]

        self.victory_resolved = False
        self.player_actions = 0
        self.turn_actions = 0
        self.item_uses = 0
        self.offensive_actions = 0
        self.enemy_offensive_actions = 0
        self.damage_received = 0
        self.entry_hp = player.hp

        self.player.defendendo = False
        self.player.contra_ataque = False

    def is_victory(self) -> bool:
        return self.player.esta_vivo() and not self.enemy.esta_vivo()

    def is_defeat(self) -> bool:
        return not self.player.esta_vivo()

    def registrar_log(self, mensagem: str) -> None:
        self.battle_log.append(mensagem)

    def _nome(self, combatente: Any) -> str:
        return "PLAYER" if combatente is self.player else "ENEMY"

    def start_round(self) -> list[Any]:
        if self.round_active or not self.player.esta_vivo() or not self.enemy.esta_vivo():
            return self.turn_order
        self.round_number += 1
        self.rounds = self.round_number
        self.turn_order = build_turn_order((self.player, self.enemy))
        self.turn_index = 0
        self.round_active = True
        ordem = " -> ".join(self._nome(c) for c in self.turn_order)
        self.battle_log = [f"ROUND {self.round_number}", f"ORDER: {ordem}"]
        return self.turn_order

    def next_actor(self) -> Player | Enemy | None:
        if not self.round_active:
            return None
        while self.turn_index < len(self.turn_order):
            combatente = self.turn_order[self.turn_index]
            if not combatente.esta_vivo():
                self.turn_index += 1
                continue
            alvo = self.enemy if combatente is self.player else self.player
            if not alvo.esta_vivo():
                return None
            return combatente
        return None

    def advance_turn(self) -> None:
        self.turn_index += 1

    def end_round(self) -> None:
        self.round_active = False
        if self.player.esta_vivo() and self.enemy.esta_vivo():
            self.registrar_log("SPACE: NEXT ROUND")

    def _resolve_attack(
        self,
        atacante: Player | Enemy,
        alvo: Player | Enemy,
        multiplicador_ataque: float = 1.0,
    ) -> BattleStepResult:
        if not atacante.esta_vivo() or not alvo.esta_vivo():
            return BattleStepResult(kind="noop", actor=atacante, target=alvo, ok=False)

        hp_antes = alvo.hp
        contra_ataque = getattr(atacante, "contra_ataque", False)
        dano = calcular_dano(atacante, alvo, multiplicador_ataque)

        if alvo is self.player:
            self.damage_received += dano

        if multiplicador_ataque > 1.0 and dano > 0:
            verbo = "GOLPE FORTE"
        elif contra_ataque and dano > 0:
            verbo = "contra-atacou"
        else:
            verbo = "atacou"

        msg = f"{self._nome(atacante)} {verbo} {self._nome(alvo)} ({dano})"
        self.registrar_log(msg)

        action_style = (
            "strong"
            if (multiplicador_ataque > 1.0 or (contra_ataque and atacante is self.player))
            else "attack"
        )

        return BattleStepResult(
            kind="attack",
            actor=atacante,
            target=alvo,
            damage=dano,
            action_style=action_style,
            hp_before=hp_antes,
            hp_after=alvo.hp,
            message=msg,
            defeated_target=not alvo.esta_vivo(),
            consumes_turn=True,
            ok=True,
        )

    def player_attack(self) -> BattleStepResult:
        self.player_actions += 1
        self.turn_actions += 1
        self.offensive_actions += 1
        return self._resolve_attack(self.player, self.enemy)

    def player_defend(self) -> BattleStepResult:
        self.player_actions += 1
        self.turn_actions += 1
        self.player.defendendo = True
        msg = "PLAYER entrou em DEFESA"
        self.registrar_log(msg)
        return BattleStepResult(
            kind="defense",
            actor=self.player,
            target=self.player,
            hp_before=self.player.hp,
            hp_after=self.player.hp,
            message=msg,
            consumes_turn=True,
            ok=True,
        )

    def calcular_chance_fuga(self) -> int:
        enemy_speed = max(1, self.enemy.speed)
        speed_ratio = self.player.speed / enemy_speed
        speed_bonus = int((speed_ratio - 1.0) * 25)
        luck_bonus = (self.player.luck - self.enemy.luck) * 3
        chance = 30 + speed_bonus + luck_bonus
        return max(10, min(90, chance))

    def player_flee(self) -> BattleStepResult:
        chance = self.calcular_chance_fuga()
        sucesso = self.rng.randint(1, 100) <= chance
        if sucesso:
            msg = f"PLAYER conseguiu FUGIR ({chance}%)"
            self.registrar_log(msg)
            return BattleStepResult(
                kind="fled",
                actor=self.player,
                target=self.enemy,
                message=msg,
                consumes_turn=False,
                ok=True,
            )
        self.player_actions += 1
        self.turn_actions += 1
        msg = f"PLAYER falhou ao FUGIR ({chance}%)"
        self.registrar_log(msg)
        return BattleStepResult(
            kind="flee_failed",
            actor=self.player,
            target=self.enemy,
            message=msg,
            consumes_turn=True,
            ok=False,
        )

    def player_use_item(self, index: int) -> BattleStepResult:
        if not self.player.inventory:
            return BattleStepResult(
                kind="noop",
                actor=self.player,
                target=self.player,
                message="INVENTARIO VAZIO",
                consumes_turn=False,
                ok=False,
            )

        item = self.player.inventory[index % len(self.player.inventory)]
        hp_antes = self.player.hp
        ok, mensagem, _ = usar_item_do_inventario(self.player, item)
        self.registrar_log(mensagem)

        if not ok:
            return BattleStepResult(
                kind="noop",
                actor=self.player,
                target=self.player,
                hp_before=hp_antes,
                hp_after=self.player.hp,
                message=mensagem,
                consumes_turn=False,
                ok=False,
            )

        self.player_actions += 1
        self.item_uses += 1
        kind = "heal" if self.player.hp > hp_antes else "feedback"
        return BattleStepResult(
            kind=kind,
            actor=self.player,
            target=self.player,
            hp_before=hp_antes,
            hp_after=self.player.hp,
            message=mensagem,
            consumes_turn=False,
            ok=True,
        )

    def step_enemy(self) -> BattleStepResult:
        inimigo = self.enemy
        acao = inimigo.escolher_acao()

        if acao == "DEFENDER":
            inimigo.defendendo = True
            msg = "ENEMY entrou em DEFESA"
            self.registrar_log(msg)
            result = BattleStepResult(
                kind="defense",
                actor=inimigo,
                target=inimigo,
                hp_before=inimigo.hp,
                hp_after=inimigo.hp,
                message=msg,
            )
        elif acao == "PREPARAR":
            msg = "ENEMY PREPAROU GOLPE FORTE"
            self.registrar_log(msg)
            result = BattleStepResult(
                kind="prepare",
                actor=inimigo,
                target=inimigo,
                hp_before=inimigo.hp,
                hp_after=inimigo.hp,
                message=msg,
            )
        elif acao == "RECOMPOR":
            inimigo.recompor()
            msg = "ENEMY RECOMPONDO"
            self.registrar_log(msg)
            result = BattleStepResult(
                kind="recover",
                actor=inimigo,
                target=inimigo,
                hp_before=inimigo.hp,
                hp_after=inimigo.hp,
                message=msg,
            )
        elif acao == "GOLPE_FORTE":
            if inimigo.preparado:
                self.enemy_offensive_actions += 1
                result = self._resolve_attack(inimigo, self.player, MULTIPLICADOR_GOLPE_FORTE)
            else:
                msg = "GOLPE FORTE CANCELADO"
                self.registrar_log(msg)
                result = BattleStepResult(
                    kind="noop",
                    actor=inimigo,
                    target=self.player,
                    message=msg,
                )
        else:
            self.enemy_offensive_actions += 1
            result = self._resolve_attack(inimigo, self.player)

        inimigo.registrar_acao(acao)
        return result

    def resolve_victory(self) -> WaveOutcome:
        from return_game.core.campaign import verificar_level_up

        if self.victory_resolved:
            itens, xp, gold = [], 0, 0
            niveis_subidos = 0
        else:
            itens, xp = gerar_loot(self.enemy, self.player, rng=self.rng)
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
            niveis_subidos = verificar_level_up(self.player)

        self.round_active = False
        return WaveOutcome(
            wave=self.wave_number,
            encounter=self.encounter,
            xp=xp,
            gold=gold,
            gold_total=self.player.gold,
            itens=itens,
            niveis_subidos=niveis_subidos,
            player_actions=self.player_actions,
            offensive_actions=self.offensive_actions,
            turn_actions=self.turn_actions,
            item_uses=self.item_uses,
            rounds=self.rounds,
            enemy_offensive_actions=self.enemy_offensive_actions,
            damage_received=self.damage_received,
            entry_hp=self.entry_hp,
            exit_hp=self.player.hp,
        )
