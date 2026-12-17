"""Controlador de animações de batalha e utilitários visuais compartilhados."""

from dataclasses import dataclass, field
import pyxel


ATTACK_FRAMES = 24
IMPACT_FRAMES = 6
HP_FRAMES = 16
DEATH_FRAMES = 18
PAUSE_FRAMES = 8
DEFENSE_FRAMES = 24
ITEM_FRAMES = 24

HP_START = ATTACK_FRAMES + IMPACT_FRAMES
DEATH_START = HP_START + HP_FRAMES


def pressionou(*teclas: int) -> bool:
    return any(pyxel.btnp(tecla) for tecla in teclas)


def confirmou() -> bool:
    return pressionou(
        pyxel.KEY_RETURN,
        pyxel.KEY_KP_ENTER,
        pyxel.KEY_SPACE,
        pyxel.KEY_Z,
        pyxel.GAMEPAD1_BUTTON_A,
    )


def cancelou() -> bool:
    return pressionou(
        pyxel.KEY_ESCAPE,
        pyxel.KEY_X,
        pyxel.GAMEPAD1_BUTTON_B,
    )


def moveu_cima() -> bool:
    return pressionou(pyxel.KEY_UP, pyxel.GAMEPAD1_BUTTON_DPAD_UP)


def moveu_baixo() -> bool:
    return pressionou(pyxel.KEY_DOWN, pyxel.GAMEPAD1_BUTTON_DPAD_DOWN)


def moveu_esquerda() -> bool:
    return pressionou(pyxel.KEY_LEFT, pyxel.GAMEPAD1_BUTTON_DPAD_LEFT)


def moveu_direita() -> bool:
    return pressionou(pyxel.KEY_RIGHT, pyxel.GAMEPAD1_BUTTON_DPAD_RIGHT)


def texto_centralizado(texto: str, y: int, cor: int = 7, largura_tela: int = 320) -> None:
    x = (largura_tela - len(texto) * 4) // 2
    pyxel.text(x, y, texto, cor)


def painel(x: int, y: int, largura: int, altura: int) -> None:
    pyxel.rect(x + 3, y + 3, largura, altura, 0)
    pyxel.rect(x, y, largura, altura, 1)
    pyxel.rectb(x, y, largura, altura, 5)
    pyxel.rectb(x + 2, y + 2, largura - 4, altura - 4, 13)


@dataclass
class VisualEvent:
    kind: str
    attacker: object
    target: object
    action: str = "idle"
    hp_before: int = 0
    hp_after: int = 0
    duration: int = 1
    elapsed: int = 0
    callback: object = None
    on_impact: object = None
    on_defeat: object = None
    status_before: dict[object, tuple[bool, bool]] = field(default_factory=dict)


class BattleVisuals:
    def __init__(self, sprite_library=None):
        self.sprite_library = sprite_library
        self.event: VisualEvent | None = None
        self.display_hp: dict[object, int] = {}
        self.hidden: set[object] = set()
        self.clock = 0

    @property
    def busy(self) -> bool:
        return self.event is not None

    def set_hp(self, entity, value: float) -> None:
        self.display_hp[entity] = max(0, min(entity.max_hp, round(value)))

    def hp(self, entity, actual: int) -> int:
        return max(0, min(entity.max_hp, self.display_hp.get(entity, int(actual))))

    def is_defending(self, entity) -> bool:
        event = self.event
        if (
            event
            and event.kind == "attack"
            and event.elapsed < ATTACK_FRAMES
            and entity in event.status_before
        ):
            return event.status_before[entity][0]
        return bool(getattr(entity, "defendendo", False))

    def has_counter(self, entity) -> bool:
        event = self.event
        if (
            event
            and event.kind == "attack"
            and event.elapsed < ATTACK_FRAMES
            and entity in event.status_before
        ):
            return event.status_before[entity][1]
        return bool(getattr(entity, "contra_ataque", False))

    def _start(self, event: VisualEvent) -> None:
        if self.busy:
            raise RuntimeError("Ja existe uma apresentacao em andamento.")
        self.event = event

    def start_attack(
        self,
        attacker,
        target,
        damage: int,
        action: str,
        hp_before: int,
        callback=None,
        on_impact=None,
        on_defeat=None,
        status_before: dict[object, tuple[bool, bool]] | None = None,
    ) -> None:
        self.set_hp(target, hp_before)
        duration = DEATH_START + PAUSE_FRAMES
        if target.hp <= 0:
            duration += DEATH_FRAMES

        self._start(
            VisualEvent(
                "attack",
                attacker,
                target,
                action,
                hp_before,
                target.hp,
                duration,
                callback=callback,
                on_impact=on_impact,
                on_defeat=on_defeat,
                status_before=dict(status_before) if status_before else {},
            )
        )

    def start_defense(self, defender, callback=None) -> None:
        self._start(
            VisualEvent(
                "defense",
                defender,
                defender,
                "guard",
                duration=DEFENSE_FRAMES,
                callback=callback,
            )
        )

    def start_heal(self, target, hp_before: int, callback=None) -> None:
        self.set_hp(target, hp_before)
        self._start(
            VisualEvent(
                "heal",
                target,
                target,
                hp_before=hp_before,
                hp_after=target.hp,
                duration=ITEM_FRAMES,
                callback=callback,
            )
        )

    def start_feedback(self, target, callback=None) -> None:
        self.set_hp(target, target.hp)
        self._start(
            VisualEvent(
                "feedback",
                target,
                target,
                duration=ITEM_FRAMES,
                callback=callback,
            )
        )

    def update(self) -> None:
        self.clock += 1
        event = self.event
        if event is None:
            return

        event.elapsed += 1
        t = event.elapsed

        if event.kind == "attack":
            if t == ATTACK_FRAMES and event.on_impact:
                event.on_impact()

            progress = max(0.0, min(1.0, (t - HP_START) / HP_FRAMES))
            self.set_hp(
                event.target,
                event.hp_before + (event.hp_after - event.hp_before) * progress,
            )

            if t == DEATH_START and event.hp_after <= 0 and event.on_defeat:
                event.on_defeat()

            if event.hp_after <= 0 and t >= DEATH_START + DEATH_FRAMES:
                self.hidden.add(event.target)

        elif event.kind == "heal":
            progress = min(1.0, t / event.duration)
            self.set_hp(
                event.target,
                event.hp_before + (event.hp_after - event.hp_before) * progress,
            )

        if t >= event.duration:
            self.event = None
            if event.callback:
                event.callback()

    def animation(self, entity, sprite_key: str, facing: int = 1) -> tuple[str, int, int]:
        event = self.event
        if event:
            if entity is event.attacker:
                if event.kind == "attack" and event.elapsed < ATTACK_FRAMES:
                    count = (
                        self.sprite_library.frame_count(sprite_key, event.action)
                        if self.sprite_library
                        else 1
                    )
                    frame = min(count - 1, event.elapsed * count // ATTACK_FRAMES)
                    progress = event.elapsed / ATTACK_FRAMES
                    shift = round(8 * (1 - abs(2 * progress - 1)))
                    return event.action, frame, facing * shift

                if event.kind == "defense":
                    count = (
                        self.sprite_library.frame_count(sprite_key, "guard")
                        if self.sprite_library
                        else 1
                    )
                    frame = min(count - 1, event.elapsed * count // event.duration)
                    return "guard", frame, 0

            if (
                entity is event.target
                and event.kind == "attack"
                and ATTACK_FRAMES <= event.elapsed < HP_START
            ):
                return "idle", self.clock // 6, -facing * 3

        if self.is_defending(entity):
            count = (
                self.sprite_library.frame_count(sprite_key, "guard")
                if self.sprite_library
                else 1
            )
            return "guard", (self.clock // 8) % max(1, count), 0

        return "idle", self.clock // 6, 0

    def appearance(self, entity) -> tuple[bool, int]:
        if entity in self.hidden:
            return False, 0

        event = self.event
        if event and event.kind == "attack" and entity is event.target:
            t = event.elapsed
            if ATTACK_FRAMES <= t < HP_START:
                return t % 2 == 0, 0
            if event.hp_after <= 0 and t >= DEATH_START:
                progress = min(1.0, (t - DEATH_START) / DEATH_FRAMES)
                visible = progress < 1 and t % 4 < 2
                return visible, round(12 * progress)

        return True, 0

    def effect(self, entity) -> str:
        event = self.event
        if event and entity is event.target:
            if event.kind == "attack":
                if ATTACK_FRAMES <= event.elapsed < HP_START:
                    return "impact"
                return ""
            return event.kind
        return ""
