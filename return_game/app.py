"""Inicialização da janela Pyxel, transições de cena e ligação entre core e ui."""

from pathlib import Path
from typing import Any
import pyxel

from return_game.core.battle import BattleEngine
from return_game.core.campaign import Campaign
from return_game.core.config import TOTAL_WAVES
from return_game.core.models import MatchSummary, WaveOutcome
from return_game.ui.assets import SpriteLibrary, carregar_fundos
from return_game.ui.battle_view import BattleScene
from return_game.ui.screens import (
    GameOverScene,
    LevelUpScene,
    MenuScene,
    ShopScene,
    VictoryScene,
    WaveCompleteScene,
)

MENU = "MENU"
BATTLE = "BATTLE"
GAME_OVER = "GAME_OVER"
VICTORY = "VICTORY"
LEVEL_UP = "LEVEL_UP"
SHOP = "SHOP"
WAVE_COMPLETE = "WAVE_COMPLETE"

TRANSITION_FRAMES = 20
TRANSITION_MIDDLE = TRANSITION_FRAMES // 2

LEGACY_SCENES = (ShopScene, GameOverScene, VictoryScene, WaveCompleteScene)


class App:
    def __init__(
        self,
        *,
        save_path: Path | str | None = None,
        rng: Any = None,
        auto_run: bool = True,
    ):
        self.campaign = Campaign(save_path=save_path, rng=rng)
        self.state_factories = {
            MENU: self._criar_menu,
            BATTLE: self.criar_batalha,
            GAME_OVER: lambda summary=None: GameOverScene(summary),
            VICTORY: lambda summary=None: VictoryScene(summary),
            LEVEL_UP: self._criar_level_up,
            SHOP: self.criar_loja,
            WAVE_COMPLETE: self._criar_resultado_onda,
        }
        self.current_state = self._criar_menu()
        self.pending_state: str | None = None
        self.pending_payload: Any = None
        self.transition_frame = 0
        self.sprite_library: SpriteLibrary | None = None

        pyxel.init(320, 240, title="ReTurn", display_scale=4, quit_key=pyxel.KEY_NONE)
        self.sprite_library = SpriteLibrary()
        carregar_fundos()
        self.legacy_canvas = pyxel.Image(160, 120)

        if auto_run:
            pyxel.run(self.update, self.draw)

    def _criar_menu(self, payload=None) -> MenuScene:
        return MenuScene(continuar=self.campaign.has_suspended_battle)

    def criar_batalha(self, payload=None):
        if self.campaign.campaign_completed:
            return VictoryScene(self.campaign.last_match_summary)
        engine = self.campaign.create_battle()
        return BattleScene(
            engine=engine,
            on_victory=self._on_battle_victory,
            on_defeat=self._on_battle_defeat,
            on_flee=self._on_battle_flee,
            sprite_library=self.sprite_library,
        )

    def _criar_level_up(self, payload) -> LevelUpScene:
        niveis_pendentes, outcome = payload
        return LevelUpScene(
            player=self.campaign.player,
            niveis_pendentes=niveis_pendentes,
            outcome=outcome,
            on_done=self._on_level_up_done,
        )

    def _criar_resultado_onda(self, outcome: WaveOutcome):
        if not outcome.finalizado:
            self.campaign.complete_wave(outcome)
        if outcome.campanha_concluida:
            return VictoryScene(self.campaign.last_match_summary)
        return WaveCompleteScene(outcome=outcome, on_continue=self._on_wave_complete_continue)

    def criar_loja(self, payload=None):
        if isinstance(self.current_state, ShopScene):
            return self.current_state
        if not isinstance(self.current_state, WaveCompleteScene):
            return self.current_state

        wave = payload if isinstance(payload, int) else self.campaign.wave_number
        session = self.campaign.open_shop(wave, self.current_state.outcome)
        if session is None:
            return self.current_state

        return ShopScene(
            player=self.campaign.player,
            session=session,
            on_transaction=self.campaign.record_transaction,
            on_exit=lambda: self.change_state(BATTLE),
        )

    def _on_battle_victory(self, outcome: WaveOutcome) -> None:
        if outcome.wave >= TOTAL_WAVES:
            self.campaign.complete_wave(outcome)
            self.change_state(VICTORY, self.campaign.last_match_summary)
            return
        if outcome.niveis_subidos > 0:
            self.change_state(LEVEL_UP, (outcome.niveis_subidos, outcome))
            return
        self.campaign.complete_wave(outcome)
        if outcome.campanha_concluida:
            self.change_state(VICTORY, self.campaign.last_match_summary)
        else:
            self.change_state(WAVE_COMPLETE, outcome)

    def _on_level_up_done(self, restantes: int, outcome: WaveOutcome) -> None:
        if restantes > 0:
            self.change_state(LEVEL_UP, (restantes, outcome))
            return
        self.change_state(WAVE_COMPLETE, outcome)

    def _on_wave_complete_continue(self, outcome: WaveOutcome) -> None:
        if outcome.abrir_loja and outcome.shop_wave is not None:
            self.change_state(SHOP, outcome.shop_wave)
        else:
            self.change_state(BATTLE)

    def _on_battle_defeat(self, engine: BattleEngine) -> None:
        summary: MatchSummary = self.campaign.record_defeat(engine)
        self.change_state(GAME_OVER, summary)

    def _on_battle_flee(self, engine: BattleEngine) -> None:
        self.campaign.suspend_battle(engine)
        self.change_state(MENU)

    def change_state(self, state_name: str, payload: Any = None) -> None:
        self.pending_state = state_name
        self.pending_payload = payload
        self.transition_frame = 1

    def update(self) -> None:
        if self.transition_frame:
            self.transition_frame += 1
            if self.transition_frame == TRANSITION_MIDDLE and self.pending_state is not None:
                self.current_state = self.state_factories[self.pending_state](self.pending_payload)
            if self.transition_frame >= TRANSITION_FRAMES:
                self.transition_frame = 0
                self.pending_state = None
                self.pending_payload = None
            return

        if isinstance(self.current_state, MenuScene):
            self.current_state.continuar = self.campaign.has_suspended_battle
            acao = self.current_state.update()
            if acao == "INICIAR":
                if not self.campaign.has_suspended_battle:
                    self.campaign.reset()
                self.change_state(BATTLE)
            elif acao == "NOVA_PARTIDA":
                self.campaign.reset()
                self.change_state(BATTLE)
            elif acao == "SAIR":
                pyxel.quit()
            return

        if isinstance(self.current_state, (GameOverScene, VictoryScene)):
            if pyxel.btnp(pyxel.KEY_SPACE):
                self.campaign.reset()
                self.change_state(MENU)
                return

        self.current_state.update()

    def draw(self) -> None:
        self.current_state.draw()

        if isinstance(self.current_state, LEGACY_SCENES):
            self.legacy_canvas.blt(0, 0, pyxel.screen, 0, 0, 160, 120)
            # Compensa a escala em torno do centro do recorte.
            pyxel.blt(80, 60, self.legacy_canvas, 0, 0, 160, 120, scale=2)

        if self.transition_frame:
            if self.transition_frame <= TRANSITION_MIDDLE:
                largura = 320 * self.transition_frame // TRANSITION_MIDDLE
            else:
                largura = 320 * (TRANSITION_FRAMES - self.transition_frame) // TRANSITION_MIDDLE
            pyxel.rect(0, 0, largura, 240, 0)


def run() -> None:
    App()
