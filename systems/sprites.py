from dataclasses import dataclass
from pathlib import Path

import pyxel
from PIL import Image as PNGImage


ASSETS_ROOT = Path(__file__).resolve().parents[1] / "assets"
TRANSPARENT = 16


@dataclass(frozen=True)
class SpriteSpec:
    folder: str
    idle: str
    attack: str
    strong: str | None = None
    guard: str | None = None
    cell: int = 192
    anchor: tuple = (96, 132)
    scale: float = 0.75


SPRITE_SPECS = {
    "player": SpriteSpec(
        "Blue Units/Warrior",
        "Warrior_Idle.png",
        "Warrior_Attack1.png",
        "Warrior_Attack2.png",
        "Warrior_Guard.png",
    ),
    "basico": SpriteSpec(
        "Red Units/Warrior",
        "Warrior_Idle.png",
        "Warrior_Attack1.png",
        guard="Warrior_Guard.png",
    ),
    "guardiao": SpriteSpec(
        "Red Units/Warrior",
        "Warrior_Idle.png",
        "Warrior_Attack1.png",
        guard="Warrior_Guard.png",
    ),
    "bruto": SpriteSpec(
        "Red Units/Pawn",
        "Pawn_Idle Axe.png",
        "Pawn_Interact Axe.png",
        anchor=(96, 128),
        scale=0.8,
    ),
    "duelista": SpriteSpec(
        "Black Units/Pawn",
        "Pawn_Idle Knife.png",
        "Pawn_Interact Knife.png",
        anchor=(96, 128),
        scale=0.8,
    ),
    "colosso": SpriteSpec(
        "Purple Units/Pawn",
        "Pawn_Idle Axe.png",
        "Pawn_Interact Axe.png",
        anchor=(96, 128),
        scale=1.0,
    ),
    "sentinela": SpriteSpec(
        "Purple Units/Lancer",
        "Lancer_Idle.png",
        "Lancer_Right_Attack.png",
        guard="Lancer_Right_Defence.png",
        cell=320,
        anchor=(160, 197),
        scale=0.5,
    ),
    "espadachim": SpriteSpec(
        "Purple Units/Pawn",
        "Pawn_Idle Knife.png",
        "Pawn_Interact Knife.png",
        anchor=(96, 128),
        scale=0.9,
    ),
    "comandante": SpriteSpec(
        "Yellow Units/Warrior",
        "Warrior_Idle.png",
        "Warrior_Attack1.png",
        "Warrior_Attack2.png",
        "Warrior_Guard.png",
        scale=0.85,
    ),
}

BOSS_SPRITES = {
    5: "colosso",
    10: "sentinela",
    15: "espadachim",
    20: "comandante",
}


def pixels(image):
    return getattr(image, "get_flattened_data", image.getdata)()


@dataclass
class SpriteSheet:
    path: Path
    cell: int
    image: object
    frames: int


class SpriteLibrary:
    def __init__(self, specs=None):
        self.specs = SPRITE_SPECS if specs is None else specs
        self.sheets = {}

        sources = {}
        paths = {}

        for key, spec in self.specs.items():
            for action in ("idle", "attack", "strong", "guard"):
                filename = getattr(spec, action)

                if not filename:
                    continue

                path = ASSETS_ROOT / spec.folder / filename

                if path not in sources:
                    with PNGImage.open(path) as source:
                        sources[path] = source.convert("RGBA")

                rgba = sources[path]

                if rgba.height != spec.cell or rgba.width % spec.cell:
                    raise ValueError(
                        f"Grade invalida ({spec.cell}x{spec.cell}): {path}"
                    )

                paths[key, action] = path

        # Uma unica paleta para todos os PNGs.
        colors = sorted({
            pixel[:3]
            for image in sources.values()
            for pixel in pixels(image)
            if pixel[3] >= 128
        })

        # 16 cores da interface + 1 transparente + 239 dos sprites.
        if len(colors) > 239:
            raise ValueError(
                "Os PNGs excedem 239 cores opacas; "
                "reduza a paleta conjuntamente."
            )

        pyxel.colors[:] = list(pyxel.colors)[:16] + [0] + [
            (r << 16) | (g << 8) | b
            for r, g, b in colors
        ]

        indices = {
            rgb: index + 17
            for index, rgb in enumerate(colors)
        }

        images = {}

        for path, rgba in sources.items():
            image = pyxel.Image(rgba.width, rgba.height)

            # A transparencia depende do alfa, nao da cor RGB.
            image.data_ptr()[:] = bytes(
                indices[pixel[:3]]
                if pixel[3] >= 128
                else TRANSPARENT
                for pixel in pixels(rgba)
            )

            images[path] = image

        for (key, action), path in paths.items():
            cell = self.specs[key].cell
            image = images[path]

            self.sheets[key, action] = SpriteSheet(
                path,
                cell,
                image,
                image.width // cell,
            )

    def sheet(self, key, action="idle"):
        alternatives = (
            ("strong", "attack", "idle")
            if action == "strong"
            else (action, "idle")
        )

        return next(
            self.sheets[key, candidate]
            for candidate in alternatives
            if (key, candidate) in self.sheets
        )

    def frame_count(self, key, action="idle"):
        return self.sheet(key, action).frames

    def draw(
        self,
        key,
        action,
        frame,
        x,
        foot_y,
        facing=1,
        scale=None,
    ):
        spec = self.specs[key]
        sheet = self.sheet(key, action)

        if action == "idle":
            frame = int(frame) % sheet.frames
        else:
            frame = max(0, min(int(frame), sheet.frames - 1))

        scale = spec.scale if scale is None else float(scale)

        if scale <= 0:
            raise ValueError(
                "Use escala positiva e facing=-1 para espelhar."
            )

        cell = sheet.cell

        anchor_x = (
            cell - spec.anchor[0]
            if facing < 0
            else spec.anchor[0]
        )

        # O Pyxel aplica a escala em torno do centro do recorte.
        dx = x - anchor_x * scale - cell * (1 - scale) / 2
        dy = foot_y - spec.anchor[1] * scale - cell * (1 - scale) / 2

        pyxel.blt(
            round(dx),
            round(dy),
            sheet.image,
            frame * cell,
            0,
            -cell if facing < 0 else cell,
            cell,
            TRANSPARENT,
            scale=scale,
        )


def sprite_key_for_enemy(enemy):
    boss = BOSS_SPRITES.get(getattr(enemy, "wave", None))

    if boss:
        return boss

    return {
        "BASICO": "basico",
        "BRUTO": "bruto",
        "GUARDIAO": "guardiao",
        "DUELISTA": "duelista",
    }.get(getattr(enemy, "archetype", "BASICO"), "basico")