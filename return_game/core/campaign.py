"""Progressão de ondas, evolução, loja, gerenciamento de campanha e persistência."""

import json
from math import floor
import os
from pathlib import Path
import random
import sys
import time
from typing import Any

from return_game.core.battle import BattleEngine, desequipar_item, usar_item_do_inventario
from return_game.core.config import (
    ARCHETYPE_DEFINITIONS,
    BOSS_DEFINITIONS,
    COMMON_ARCHETYPES_BY_TIER,
    ELITE_ARCHETYPE_BY_TIER,
    ELITE_NAMES,
    ELITE_PATTERNS,
    ENCOUNTER_CATEGORY_MODIFIERS,
    ENCOUNTER_SEQUENCE,
    ENEMY_TIER_REFERENCES,
    INTERPOLATION_WAVES,
    ITEMS,
    PATTERNS,
    RECOVERY_PERCENT,
    SHOP_CATALOG,
    SHOP_WAVES,
    STAT_POINT_VALUE,
    TOTAL_WAVES,
    WAVE_TIER_SIZE,
    XP_BASE,
    XP_GROWTH,
    XP_REWARDS_BY_ENCOUNTER,
    itens_disponiveis,
    preco_venda,
)
from return_game.core.models import (
    Item,
    MatchSummary,
    Player,
    ShopTransaction,
    WaveOutcome,
)


def calcular_tier(wave_number: int) -> int:
    return (wave_number - 1) // WAVE_TIER_SIZE + 1


def dados_encontro(wave_number: int, rng: Any = None) -> dict[str, Any]:
    if not 1 <= wave_number <= TOTAL_WAVES:
        raise ValueError("A campanha padrao possui apenas 20 ondas")
    tier = calcular_tier(wave_number)
    position = (wave_number - 1) % WAVE_TIER_SIZE + 1
    category = ENCOUNTER_SEQUENCE[position - 1]
    rng = random if rng is None else rng

    if category == "CHEFE":
        boss = BOSS_DEFINITIONS[wave_number]
        archetype = boss["archetype"]
        name = boss["name"]
        pattern = boss["pattern"]
    elif category == "ELITE":
        candidates = ELITE_ARCHETYPE_BY_TIER[tier]
        archetype = rng.choice(candidates)
        name = ELITE_NAMES[archetype]
        pattern = ELITE_PATTERNS[archetype]
    else:
        candidates = COMMON_ARCHETYPES_BY_TIER[tier][position - 1]
        archetype = candidates if isinstance(candidates, str) else rng.choice(candidates)
        name = ARCHETYPE_DEFINITIONS[archetype]["name"]
        pattern = PATTERNS[archetype]

    return {
        "wave": wave_number,
        "tier": tier,
        "position": position,
        "category": category,
        "archetype": archetype,
        "name": name,
        "pattern": pattern,
    }


def _interpolar(referencias: dict[int, dict[str, int]], wave_number: int) -> dict[str, float]:
    marcos = INTERPOLATION_WAVES
    if not marcos:
        raise ValueError("INTERPOLATION_WAVES nao pode ser vazia")
    if any(inicio >= fim for inicio, fim in zip(marcos, marcos[1:])):
        raise ValueError("INTERPOLATION_WAVES deve estar em ordem crescente")
    ausentes = [marco for marco in marcos if marco not in referencias]
    if ausentes:
        raise ValueError(f"Referencias ausentes para marcos: {ausentes}")
    stats_esperados = set(referencias[marcos[0]])
    for marco in marcos[1:]:
        if set(referencias[marco]) != stats_esperados:
            raise ValueError(f"Referencias inconsistentes no marco: {marco}")

    if wave_number >= marcos[-1]:
        return dict(referencias[marcos[-1]])
    for inicio, fim in zip(marcos, marcos[1:]):
        if inicio <= wave_number <= fim:
            fracao = (wave_number - inicio) / (fim - inicio)
            return {
                stat: referencias[inicio][stat]
                + (referencias[fim][stat] - referencias[inicio][stat]) * fracao
                for stat in referencias[inicio]
            }
    return dict(referencias[marcos[0]])


def _referencias_por_onda() -> dict[int, dict[str, int]]:
    return {wave: ENEMY_TIER_REFERENCES[calcular_tier(wave)] for wave in INTERPOLATION_WAVES}


def arredondar_atributo(valor: float, minimo: int) -> int:
    return max(minimo, int(floor(valor + 0.5)))


def gerar_encontro(wave_number: int, rng: Any = None) -> dict[str, Any]:
    dados = dados_encontro(wave_number, rng)
    base = _interpolar(_referencias_por_onda(), wave_number)
    modificador = ENCOUNTER_CATEGORY_MODIFIERS[dados["category"]]
    arquetipo = ARCHETYPE_DEFINITIONS[dados["archetype"]]

    stats: dict[str, Any] = {}
    for stat, valor in base.items():
        valor_modificado = valor * modificador.get(stat, 1.0)
        if stat == "speed":
            valor_modificado += arquetipo["speed"]
        else:
            valor_modificado *= arquetipo.get(stat, 1.0)
        limite = 1 if stat in ("hp", "atk", "speed") else 0
        stats[stat] = arredondar_atributo(valor_modificado, limite)

    stats["max_hp"] = stats["hp"]
    xp_padrao = min(
        valor
        for (onda, _), valor in XP_REWARDS_BY_ENCOUNTER.items()
        if onda == wave_number
    )
    stats["xp_reward"] = XP_REWARDS_BY_ENCOUNTER.get(
        (wave_number, dados["archetype"]),
        xp_padrao,
    )
    stats["level"] = dados["tier"]
    stats.update(dados)
    return stats


def xp_necessario(level: int) -> int:
    return XP_BASE + (level - 1) * XP_GROWTH


def verificar_level_up(player: Player) -> int:
    """Sobe o player de nível enquanto tiver XP suficiente e retorna níveis ganhos."""
    niveis_subidos = 0
    while player.xp >= xp_necessario(player.level):
        player.xp -= xp_necessario(player.level)
        player.level += 1
        niveis_subidos += 1
    return niveis_subidos


def aplicar_pontos_nivel(player: Player, distribuicao: dict[str, int]) -> None:
    """Aplica pontos distribuídos no level-up aos atributos do jogador."""
    for stat, pontos in distribuicao.items():
        if pontos <= 0:
            continue
        incremento = pontos * STAT_POINT_VALUE[stat]
        if stat == "hp":
            player.max_hp += incremento
            player.hp += incremento
        else:
            setattr(player, stat, getattr(player, stat) + incremento)


class ShopSession:
    def __init__(self, onda_chefe: int, purchased_limits: set[str] | None = None):
        if type(onda_chefe) is not int or onda_chefe not in SHOP_WAVES:
            raise ValueError("A loja so existe antes das ondas 5, 10, 15 e 20")

        self.onda_chefe = onda_chefe
        self.stock = {
            item_id: SHOP_CATALOG[item_id]["estoque"]
            for item_id in itens_disponiveis(self.onda_chefe)
        }
        self.purchased_limits = purchased_limits if purchased_limits is not None else set()
        self.closed = False

    def available(self, item_id: str) -> bool:
        return item_id in self.stock

    def fechar(self) -> bool:
        """Retorna True somente na primeira saída desta visita."""
        if self.closed:
            return False
        self.closed = True
        return True


def comprar(player: Player, session: ShopSession, item_id: str) -> tuple[bool, str]:
    if session.closed:
        return False, "LOJA FECHADA"

    oferta = SHOP_CATALOG.get(item_id)
    if oferta is None or not session.available(item_id):
        return False, "OFERTA INDISPONIVEL"

    if session.stock[item_id] <= 0:
        return False, "ESTOQUE ESGOTADO"

    if oferta.get("limite_partida") and item_id in session.purchased_limits:
        return False, "LIMITE DE COMPRA ATINGIDO"

    preco = oferta["preco_compra"]
    if player.gold < preco:
        return False, "OURO INSUFICIENTE"

    item = Item(**ITEMS[item_id])
    player.gold -= preco
    player.gold_spent += preco
    player.inventory.append(item)

    session.stock[item_id] -= 1
    if oferta.get("limite_partida"):
        session.purchased_limits.add(item_id)

    return True, f"COMPRADO {item.nome}"


def vender(player: Player, session: ShopSession, item: Item) -> tuple[bool, str]:
    if session.closed:
        return False, "LOJA FECHADA"

    if item not in player.inventory:
        return False, "ITEM NAO ESTA NO INVENTARIO"

    item_id = getattr(item, "item_id", None)
    if item_id not in SHOP_CATALOG:
        return False, "ITEM SEM PRECO"

    preco = preco_venda(item_id)
    player.inventory.remove(item)
    player.gold += preco
    player.gold_from_sales += preco
    return True, f"VENDIDO {item.nome} (+{preco} OURO)"


def preparar(
    player: Player,
    session: ShopSession,
    item: Item | None = None,
    slot: str | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    if session.closed:
        return False, "LOJA FECHADA", None

    if item is not None:
        return usar_item_do_inventario(player, item)

    if slot is not None:
        ok, mensagem = desequipar_item(player, slot)
        return ok, mensagem, None

    return False, "SELECAO INVALIDA", None


def default_save_path() -> Path:
    """Resolve um caminho gravável para o histórico de partidas."""
    if getattr(sys, "frozen", False):
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        return base / "return_game" / "matches.json"

    repo_data = Path(__file__).resolve().parents[2] / "data"
    if repo_data.exists() and os.access(repo_data, os.W_OK):
        return repo_data / "matches.json"

    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "return_game" / "matches.json"


class Campaign:
    """Estado completo e regras de uma campanha de 20 ondas (sem Pyxel)."""

    def __init__(self, save_path: Path | str | None = None, rng: Any = None):
        self.save_path = Path(save_path) if save_path is not None else default_save_path()
        self.rng = random if rng is None else rng
        self.reset()

    def reset(self) -> None:
        self.player = Player()
        self.wave_number = 1
        self.batalha_suspensa: BattleEngine | None = None
        self.match_log: list[dict[str, Any]] = []
        self.waves_won = 0
        self.campaign_completed = False
        self.match_closed = False
        self.last_match_summary: MatchSummary | None = None
        self.shop_sessions: dict[int, ShopSession] = {}
        self.purchased_shop_limits: set[str] = set()
        self.economy_transactions: list[ShopTransaction] = []
        self.match_started_at = time.monotonic()

    @property
    def has_suspended_battle(self) -> bool:
        return self.batalha_suspensa is not None

    def suspend_battle(self, battle: BattleEngine | None) -> None:
        self.batalha_suspensa = battle

    def create_battle(self, encounter_stats: dict[str, Any] | None = None) -> BattleEngine:
        if self.batalha_suspensa is not None:
            battle = self.batalha_suspensa
            self.batalha_suspensa = None
            return battle
        return BattleEngine(
            self.player,
            wave_number=self.wave_number,
            encounter_stats=encounter_stats,
            rng=self.rng,
        )

    def open_shop(self, wave: int, outcome: WaveOutcome | None) -> ShopSession | None:
        if (
            type(wave) is not int
            or wave not in SHOP_WAVES
            or wave != self.wave_number
            or self.match_closed
            or self.campaign_completed
            or not self.player.esta_vivo()
            or self.batalha_suspensa is not None
        ):
            return None

        if outcome is None or (
            not outcome.finalizado
            or not outcome.abrir_loja
            or outcome.wave != wave - 1
            or outcome.shop_wave != wave
        ):
            return None

        session = self.shop_sessions.get(wave)
        if session is not None and session.closed:
            return None

        if session is None:
            session = ShopSession(wave, self.purchased_shop_limits)
            self.shop_sessions[wave] = session
        return session

    def record_transaction(
        self,
        tipo: str,
        item_id: str,
        quantidade: int,
        preco: int,
        loja: int,
    ) -> None:
        self.economy_transactions.append(
            ShopTransaction(
                tipo=tipo,
                item_id=item_id,
                quantidade=quantidade,
                preco=preco,
                loja=loja,
            )
        )

    def complete_wave(self, outcome: WaveOutcome) -> WaveOutcome:
        if self.campaign_completed or outcome.wave != self.wave_number or outcome.finalizado:
            return outcome

        self.match_log.append(
            {
                "wave": outcome.wave,
                "tier": outcome.encounter["tier"],
                "category": outcome.encounter["category"],
                "archetype": outcome.encounter["archetype"],
                "pattern": list(outcome.encounter["pattern"]),
                "result": "VITORIA",
                "actions": outcome.player_actions,
                "offensive_actions": outcome.offensive_actions,
                "turn_actions": outcome.turn_actions,
                "item_uses": outcome.item_uses,
                "rounds": outcome.rounds,
                "enemy_offensive_actions": outcome.enemy_offensive_actions,
                "damage_received": outcome.damage_received,
                "entry_hp": outcome.entry_hp,
                "exit_hp": outcome.exit_hp,
            }
        )
        self.waves_won += 1

        if self.wave_number == TOTAL_WAVES:
            self.campaign_completed = True
            outcome.campanha_concluida = True
            outcome.duration_seconds = round(time.monotonic() - self.match_started_at, 1)
            outcome.finalizado = True
            self._close_match(
                "VITORIA",
                self.wave_number,
                xp=outcome.xp,
                itens=outcome.itens,
            )
            return outcome

        if self.wave_number % WAVE_TIER_SIZE == 0:
            antes = self.player.hp
            cura = (self.player.max_hp * RECOVERY_PERCENT + 99) // 100
            self.player.hp = min(self.player.max_hp, self.player.hp + cura)
            outcome.hp_recovered = self.player.hp - antes

        self.wave_number += 1
        if self.wave_number in SHOP_WAVES:
            outcome.abrir_loja = True
            outcome.shop_wave = self.wave_number

        outcome.finalizado = True
        return outcome

    def record_defeat(self, battle: BattleEngine) -> MatchSummary:
        if self.match_closed and self.last_match_summary is not None:
            return self.last_match_summary

        self.match_log.append(
            {
                "wave": battle.wave_number,
                "tier": battle.enemy.tier,
                "category": battle.enemy.category,
                "archetype": battle.enemy.archetype,
                "pattern": list(battle.enemy.pattern),
                "result": "DERROTA",
                "actions": battle.player_actions,
                "offensive_actions": battle.offensive_actions,
                "turn_actions": battle.turn_actions,
                "item_uses": battle.item_uses,
                "rounds": battle.rounds,
                "enemy_offensive_actions": battle.enemy_offensive_actions,
                "damage_received": battle.damage_received,
                "entry_hp": battle.entry_hp,
                "exit_hp": max(0, battle.player.hp),
            }
        )
        return self._close_match("DERROTA", battle.wave_number)

    def _close_match(
        self,
        result: str,
        final_wave: int,
        *,
        xp: int = 0,
        itens: list[Item] | None = None,
    ) -> MatchSummary:
        if self.match_closed and self.last_match_summary is not None:
            return self.last_match_summary

        self.match_closed = True
        summary = MatchSummary(
            result=result,
            final_wave=final_wave,
            waves_won=self.waves_won,
            duration_seconds=round(time.monotonic() - self.match_started_at, 1),
            encounters=list(self.match_log),
            ouro_combate=self.player.gold_from_combat,
            ouro_vendas=self.player.gold_from_sales,
            ouro_gasto=self.player.gold_spent,
            saldo_final=self.player.gold,
            transacoes=list(self.economy_transactions),
            xp=xp,
            itens=list(itens or []),
        )
        self.last_match_summary = summary
        self.save_match(summary)
        return summary

    def save_match(self, summary: MatchSummary) -> bool:
        try:
            self.save_path.parent.mkdir(parents=True, exist_ok=True)
            try:
                with open(self.save_path, "r", encoding="utf-8") as arquivo:
                    loaded = json.load(arquivo)
                historico = loaded if isinstance(loaded, list) else []
            except (FileNotFoundError, json.JSONDecodeError):
                historico = []

            historico.append(summary.to_dict())
            with open(self.save_path, "w", encoding="utf-8") as arquivo:
                json.dump(historico, arquivo, ensure_ascii=False, indent=2)
            return True
        except (OSError, TypeError):
            return False
