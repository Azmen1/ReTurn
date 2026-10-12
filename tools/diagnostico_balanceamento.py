"""Simulacao headless; a politica nao consulta o proximo estado do inimigo."""
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data.balance import LEVEL_UP_POINTS, STAT_POINT_VALUE, RECOVERY_PERCENT
from data.items import ITEMS
from data.shop import recompensa_ouro
from entities.enemy import Enemy
from entities.item import Item
from entities.player import Player
from systems.combat import build_turn_order, calcular_cura, calcular_dano
from systems.loot import gerar_loot
from systems.progression import gerar_encontro, xp_necessario
from systems.shop import ShopSession, comprar

BUILDS = {
    "ofensiva": ("atk", "atk", "atk", "hp", "def_"),
    "defensiva": ("def_", "def_", "def_", "hp", "atk"),
    "equilibrada": ("atk", "def_", "hp"),
    "velocidade": ("atk", "hp", "def_", "speed"),
}


def criar_jogador():
    return Player()


def aplicar_nivel(player, build, nivel):
    ciclo = BUILDS[build]
    for indice in range(LEVEL_UP_POINTS):
        stat = ciclo[((nivel - 2) * LEVEL_UP_POINTS + indice) % len(ciclo)]
        ganho = STAT_POINT_VALUE[stat]
        if stat == "hp":
            player.max_hp += ganho
            player.hp += ganho
        else:
            setattr(player, stat, getattr(player, stat) + ganho)


def atualizar_progressao(player, xp, build):
    player.xp += xp
    while player.xp >= xp_necessario(player.level):
        player.xp -= xp_necessario(player.level)
        player.level += 1
        aplicar_nivel(player, build, player.level)


def equipar_loot(player, itens):
    for item in itens:
        if item.tipo in ("arma", "armadura"):
            slot = item.tipo
            atual = player.equipamentos[slot]
            bonus = item.bonus_atk if slot == "arma" else item.bonus_defesa
            atual_bonus = 0 if atual is None else (atual.bonus_atk if slot == "arma" else atual.bonus_defesa)
            if bonus > atual_bonus:
                if atual is not None:
                    player.inventory.append(atual)
                player.equipamentos[slot] = item
            else:
                player.inventory.append(item)
        else:
            player.inventory.append(item)


def visitar_loja_antes_do_chefe(player, onda_chefe, limites):
    session = ShopSession(onda_chefe, limites)
    if player.equipamentos["arma"] is None and player.gold >= 30:
        comprar(player, session, "espada_curta")
    if player.equipamentos["armadura"] is None and player.gold >= 30:
        comprar(player, session, "colete")
    if player.hp < player.max_hp and player.gold >= 15:
        comprar(player, session, "pocao")
    session.close()


def lutar(player, encontro):
    player.defendendo = False
    player.contra_ataque = False
    enemy = Enemy(encontro)
    resultado = {"venceu": False, "ataques": 0, "turnos": 0, "itens": 0, "inimigo": 0, "dano": 0}
    for _ in range(100):
        if not player.esta_vivo() or not enemy.esta_vivo():
            break
        for ator in build_turn_order((player, enemy)):
            if not player.esta_vivo() or not enemy.esta_vivo():
                break
            if ator is player:
                item = next((item for item in player.inventory if item.tipo == "cura" and player.hp <= player.max_hp * 0.35), None)
                if item is not None:
                    cura = calcular_cura(item, player)
                    if cura:
                        player.inventory.remove(item)
                        player.hp += cura
                        resultado["itens"] += 1
                resultado["turnos"] += 1
                resultado["ataques"] += 1
                calcular_dano(player, enemy)
            else:
                acao = enemy.escolher_acao()
                if acao == "DEFENDER":
                    enemy.defendendo = True
                elif acao == "PREPARAR":
                    pass
                elif acao == "RECOMPOR":
                    enemy.recompor()
                elif acao == "GOLPE_FORTE" and enemy.preparado:
                    resultado["inimigo"] += 1
                    resultado["dano"] += calcular_dano(enemy, player, 1.75)
                elif acao == "ATACAR":
                    resultado["inimigo"] += 1
                    resultado["dano"] += calcular_dano(enemy, player)
                enemy.registrar_acao(acao)
    resultado["venceu"] = enemy.hp <= 0 and player.hp > 0
    resultado["hp"] = max(0, player.hp)
    return resultado


def campanha(seed, build):
    random.seed(seed)
    player = criar_jogador()
    derrotas = None
    resultados = []
    limites = set()
    for wave in range(1, 21):
        encontro = gerar_encontro(wave, random)
        resultado = lutar(player, encontro)
        resultados.append(resultado)
        if not resultado["venceu"]:
            derrotas = wave
            break
        itens, xp = gerar_loot(Enemy(encontro), player)
        equipar_loot(player, itens)
        player.gold += recompensa_ouro(encontro["tier"], encontro["category"])
        player.gold = max(0, player.gold)
        atualizar_progressao(player, xp, build)
        if wave + 1 in (5, 10, 15, 20):
            visitar_loja_antes_do_chefe(player, wave + 1, limites)
        if wave % 5 == 0 and wave < 20:
            recuperacao = (player.max_hp * RECOVERY_PERCENT + 99) // 100
            player.hp = min(player.max_hp, player.hp + recuperacao)
    return derrotas, resultados, player


def main():
    print("POLITICA: ataque simples; usa uma pocao quando HP <= 35%; equipa apenas drops melhores; sem conhecer padroes.")
    for build in BUILDS:
        vitorias = 0
        derrotas = Counter()
        turnos_vitoria = []
        turnos_derrota = []
        for seed in range(100):
            derrota, resultados, player = campanha(seed, build)
            if derrota is None:
                vitorias += 1
                turnos_vitoria.extend(resultado["turnos"] for resultado in resultados)
            else:
                derrotas[derrota] += 1
                turnos_derrota.append(sum(resultado["turnos"] for resultado in resultados))
        media_v = sum(turnos_vitoria) / len(turnos_vitoria) if turnos_vitoria else 0
        media_d = sum(turnos_derrota) / len(turnos_derrota) if turnos_derrota else 0
        print(f"{build}: vitorias={vitorias}/100 derrotas={dict(derrotas)} turnos_vitoria={media_v:.2f} turnos_derrota={media_d:.2f}")


if __name__ == "__main__":
    main()
