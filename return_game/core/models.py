"""Entidades de domínio e contratos explícitos entre o núcleo e a interface."""

from dataclasses import dataclass, field
from typing import Any

from return_game.core.config import ENEMY_BASE_STATS, ITEMS, PLAYER_BASE_STATS


class Item:
    def __init__(
        self,
        nome: str,
        tipo: str,
        valor: int = 0,
        *,
        item_id: str | None = None,
        bonus_atk: int = 0,
        bonus_defesa: int = 0,
        habilidade: str | None = None,
        percentual_cura: float | None = None,
    ):
        self.item_id = item_id
        self.nome = nome
        self.tipo = tipo
        self.valor = valor
        self.bonus_atk = int(bonus_atk)
        self.bonus_defesa = int(bonus_defesa)
        self.habilidade = habilidade
        self.percentual_cura = percentual_cura
        self.efeito = {
            "item_id": item_id,
            "tipo": tipo,
            "valor": valor,
            "habilidade": habilidade,
            "percentual_cura": percentual_cura,
        }

    @classmethod
    def from_catalog(cls, item_id: str) -> "Item":
        return cls(**ITEMS[item_id])

    def __repr__(self) -> str:
        return f"Item(nome={self.nome!r}, tipo={self.tipo!r}, valor={self.valor!r})"


class Player:
    def __init__(self, stats: dict[str, Any] | None = None):
        base_stats = PLAYER_BASE_STATS if stats is None else stats

        self.hp = base_stats["hp"]
        self.max_hp = base_stats["max_hp"]
        self.atk = base_stats["atk"]
        self.def_ = base_stats["def_"]
        self.speed = base_stats["speed"]
        self.luck = base_stats["luck"]
        self.level = base_stats["level"]
        self.xp = base_stats["xp"]
        self.gold = 0
        self.gold_from_combat = 0
        self.gold_from_sales = 0
        self.gold_spent = 0
        self.inventory: list[Item] = []
        self.defendendo = False
        self.contra_ataque = False
        self.equipamentos: dict[str, Item | None] = {
            "arma": None,
            "armadura": None,
        }

    def esta_vivo(self) -> bool:
        return self.hp > 0

    def ataque_total(self) -> int:
        bonus = sum(getattr(item, "bonus_atk", 0) for item in self.equipamentos.values())
        return max(0, int(self.atk + bonus))

    def defesa_total(self) -> int:
        bonus = sum(getattr(item, "bonus_defesa", 0) for item in self.equipamentos.values())
        return max(0, int(self.def_ + bonus))


class Enemy:
    def __init__(self, stats: dict[str, Any] | None = None):
        base_stats = ENEMY_BASE_STATS if stats is None else stats

        self.hp = base_stats["hp"]
        self.max_hp = base_stats["max_hp"]
        self.atk = base_stats["atk"]
        self.def_ = base_stats["def_"]
        self.speed = base_stats["speed"]
        self.luck = base_stats["luck"]
        self.level = base_stats["level"]
        self.wave = base_stats.get("wave")
        self.tier = base_stats.get("tier", self.level)
        self.position = base_stats.get("position")
        self.category = base_stats.get("category", "COMUM")
        self.archetype = base_stats.get("archetype", "BASICO")
        self.name = base_stats.get("name", "INIMIGO")
        self.pattern = tuple(base_stats.get("pattern", ("ATACAR",)))
        self.xp_reward = int(base_stats.get("xp_reward", 0))
        self.pattern_index = 0
        self.preparado = False
        self.defendendo = False
        self.contra_ataque = False

    def esta_vivo(self) -> bool:
        return self.hp > 0

    def ataque_total(self) -> int:
        return max(0, int(self.atk))

    def defesa_total(self) -> int:
        return max(0, int(self.def_))

    def escolher_acao(self) -> str:
        return self.pattern[self.pattern_index % len(self.pattern)]

    def registrar_acao(self, acao: str) -> None:
        if acao == "PREPARAR":
            self.preparado = True
        elif acao == "GOLPE_FORTE":
            self.preparado = False
        self.pattern_index = (self.pattern_index + 1) % len(self.pattern)

    def recompor(self) -> None:
        self.defendendo = False


@dataclass
class BattleStepResult:
    """Resultado explícito de uma ação resolvida pelo BattleEngine."""

    kind: str  # attack, defense, prepare, recover, heal, feedback, fled, flee_failed, noop
    actor: Any = None
    target: Any = None
    damage: int = 0
    action_style: str = "attack"
    hp_before: int = 0
    hp_after: int = 0
    message: str = ""
    defeated_target: bool = False
    consumes_turn: bool = True
    ok: bool = True
    attacker_was_defending: bool = False
    attacker_was_countering: bool = False
    target_was_defending: bool = False
    target_had_counter: bool = False


@dataclass
class WaveOutcome:
    """Resumo estruturado do encerramento de uma onda vencida."""

    wave: int
    encounter: dict[str, Any]
    xp: int = 0
    gold: int = 0
    gold_total: int = 0
    itens: list[Item] = field(default_factory=list)
    niveis_subidos: int = 0
    player_actions: int = 0
    offensive_actions: int = 0
    turn_actions: int = 0
    item_uses: int = 0
    rounds: int = 0
    enemy_offensive_actions: int = 0
    damage_received: int = 0
    entry_hp: int = 0
    exit_hp: int = 0
    hp_recovered: int = 0
    abrir_loja: bool = False
    shop_wave: int | None = None
    campanha_concluida: bool = False
    duration_seconds: float | None = None
    finalizado: bool = False


@dataclass(frozen=True)
class ShopTransaction:
    tipo: str
    item_id: str
    quantidade: int
    preco: int
    loja: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "tipo": self.tipo,
            "item_id": self.item_id,
            "quantidade": self.quantidade,
            "preco": self.preco,
            "loja": self.loja,
        }


@dataclass
class MatchSummary:
    """Resumo final de partida (vitória ou derrota), pronto para UI e JSON."""

    result: str
    final_wave: int
    waves_won: int
    duration_seconds: float
    encounters: list[dict[str, Any]]
    ouro_combate: int
    ouro_vendas: int
    ouro_gasto: int
    saldo_final: int
    transacoes: list[ShopTransaction] = field(default_factory=list)
    xp: int = 0
    itens: list[Item] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "result": self.result,
            "final_wave": self.final_wave,
            "waves_won": self.waves_won,
            "duration_seconds": self.duration_seconds,
            "encounters": list(self.encounters),
            "economia": {
                "ouro_combate": self.ouro_combate,
                "ouro_vendas": self.ouro_vendas,
                "ouro_gasto": self.ouro_gasto,
                "saldo_final": self.saldo_final,
                "transacoes": [t.to_dict() for t in self.transacoes],
            },
        }
