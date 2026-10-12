import unittest

from entities.enemy import Enemy
from entities.player import Player
from systems.combat import build_turn_order, calcular_dano
from systems.progression import gerar_encontro


class CombateAceitacaoTests(unittest.TestCase):
    def test_primeira_onda_sem_equipamento_quatro_ataques_e_21_hp(self):
        player = Player()
        enemy = Enemy(gerar_encontro(1))
        ataques = 0
        while player.esta_vivo() and enemy.esta_vivo():
            for ator in build_turn_order((player, enemy)):
                if not player.esta_vivo() or not enemy.esta_vivo():
                    break
                if ator is player:
                    calcular_dano(player, enemy)
                    ataques += 1
                else:
                    calcular_dano(enemy, player)
        self.assertEqual(ataques, 4)
        self.assertEqual(player.hp, 21)


if __name__ == "__main__":
    unittest.main()
