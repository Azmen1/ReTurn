"""Carregamento e renderização de sprites e fundos com gerenciamento unificado de paleta."""

from dataclasses import dataclass
from pathlib import Path
import sys

import pyxel
from PIL import Image as PNGImage, ImageOps


def resolve_assets_root() -> Path:
    """Resolve a pasta assets tanto em desenvolvimento quanto em executável empacotado."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidate = Path(meipass) / "assets"
        if candidate.is_dir():
            return candidate
    return Path(__file__).resolve().parents[2] / "assets"


ASSETS_ROOT = resolve_assets_root()
TRANSPARENT = 16

ARQUIVOS_FUNDO = {
    "menu": "menu.png",
    "loja": "loja.png",
    "batalha": "batalha.png",
    "final": "final.png",
}

FUNDOS: dict[tuple[str, int, int], object] = {}


@dataclass(frozen=True)
class SpriteSpec:
    folder: str
    idle: str
    attack: str
    strong: str | None = None
    guard: str | None = None
    cell: int = 192
    anchor: tuple[int, int] = (96, 132)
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


def _pixels(image):
    return getattr(image, "get_flattened_data", image.getdata)()


@dataclass
class SpriteSheet:
    path: Path
    cell: int
    image: object
    frames: int


class SpriteLibrary:
    def __init__(self, specs=None, assets_root: Path | None = None):
        self.specs = SPRITE_SPECS if specs is None else specs
        self.assets_root = ASSETS_ROOT if assets_root is None else Path(assets_root)
        self.sheets: dict[tuple[str, str], SpriteSheet] = {}

        sources = {}
        paths = {}

        for key, spec in self.specs.items():
            for action in ("idle", "attack", "strong", "guard"):
                filename = getattr(spec, action)
                if not filename:
                    continue

                path = self.assets_root / spec.folder / filename
                if path not in sources:
                    with PNGImage.open(path) as source:
                        sources[path] = source.convert("RGBA")

                rgba = sources[path]
                if rgba.height != spec.cell or rgba.width % spec.cell:
                    raise ValueError(f"Grade invalida ({spec.cell}x{spec.cell}): {path}")

                paths[key, action] = path

        colors = sorted(
            {
                pixel[:3]
                for image in sources.values()
                for pixel in _pixels(image)
                if pixel[3] >= 128
            }
        )

        # 16 cores da interface + 1 transparente + 239 dos sprites.
        if len(colors) > 239:
            raise ValueError(
                "Os PNGs excedem 239 cores opacas; reduza a paleta conjuntamente."
            )

        pyxel.colors[:] = list(pyxel.colors)[:16] + [0] + [
            (r << 16) | (g << 8) | b for r, g, b in colors
        ]

        indices = {rgb: index + 17 for index, rgb in enumerate(colors)}
        images = {}

        for path, rgba in sources.items():
            image = pyxel.Image(rgba.width, rgba.height)
            image.data_ptr()[:] = bytes(
                indices[pixel[:3]] if pixel[3] >= 128 else TRANSPARENT
                for pixel in _pixels(rgba)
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

    def sheet(self, key: str, action: str = "idle") -> SpriteSheet:
        alternatives = ("strong", "attack", "idle") if action == "strong" else (action, "idle")
        return next(
            self.sheets[key, candidate]
            for candidate in alternatives
            if (key, candidate) in self.sheets
        )

    def frame_count(self, key: str, action: str = "idle") -> int:
        return self.sheet(key, action).frames

    def draw(
        self,
        key: str,
        action: str,
        frame: int,
        x: int,
        foot_y: int,
        facing: int = 1,
        scale: float | None = None,
    ) -> None:
        spec = self.specs[key]
        sheet = self.sheet(key, action)

        if action == "idle":
            frame = int(frame) % sheet.frames
        else:
            frame = max(0, min(int(frame), sheet.frames - 1))

        scale = spec.scale if scale is None else float(scale)
        if scale <= 0:
            raise ValueError("Use escala positiva e facing=-1 para espelhar.")

        cell = sheet.cell
        anchor_x = cell - spec.anchor[0] if facing < 0 else spec.anchor[0]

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


def sprite_key_for_enemy(enemy) -> str:
    boss = BOSS_SPRITES.get(getattr(enemy, "wave", None))
    if boss:
        return boss
    return {
        "BASICO": "basico",
        "BRUTO": "bruto",
        "GUARDIAO": "guardiao",
        "DUELISTA": "duelista",
    }.get(getattr(enemy, "archetype", "BASICO"), "basico")


def carregar_fundos(assets_root: Path | None = None) -> None:
    """Chamar uma vez, depois de carregar os sprites."""
    pasta_assets = ASSETS_ROOT if assets_root is None else Path(assets_root)
    paleta_atual = list(pyxel.colors)
    cores_disponiveis = 256 - len(paleta_atual)

    if cores_disponiveis < 1:
        raise ValueError("A paleta nao possui espaco para os fundos.")

    atlas = PNGImage.new("RGB", (320, 240 * len(ARQUIVOS_FUNDO)))

    for index, arquivo in enumerate(ARQUIVOS_FUNDO.values()):
        caminho = pasta_assets / arquivo
        if not caminho.is_file():
            raise FileNotFoundError(f"Fundo nao encontrado: {caminho}")

        with PNGImage.open(caminho) as source:
            imagem = ImageOps.fit(
                source.convert("RGB"),
                (320, 240),
                method=PNGImage.Resampling.NEAREST,
            )
        atlas.paste(imagem, (0, index * 240))

    atlas = atlas.quantize(
        colors=cores_disponiveis,
        method=PNGImage.Quantize.MEDIANCUT,
        dither=PNGImage.Dither.NONE,
    )

    paleta_png = atlas.getpalette()
    usados = sorted(set(atlas.tobytes()))
    novas_cores = []
    traducao = bytearray(256)

    for offset, indice in enumerate(usados):
        r, g, b = paleta_png[indice * 3 : indice * 3 + 3]
        novas_cores.append((r << 16) | (g << 8) | b)
        traducao[indice] = len(paleta_atual) + offset

    pyxel.colors[:] = paleta_atual + novas_cores

    for index, nome in enumerate(ARQUIVOS_FUNDO):
        recorte = atlas.crop((0, index * 240, 320, (index + 1) * 240))
        for largura, altura in ((320, 240), (160, 120)):
            imagem = recorte.resize((largura, altura), PNGImage.Resampling.NEAREST)
            recurso = pyxel.Image(largura, altura)
            recurso.data_ptr()[:] = imagem.tobytes().translate(bytes(traducao))
            FUNDOS[nome, largura, altura] = recurso


def desenhar_fundo(nome: str, largura: int = 320, altura: int = 240) -> None:
    imagem = FUNDOS.get((nome, largura, altura))
    if imagem is None:
        pyxel.rect(0, 0, largura, altura, 0)
        return
    pyxel.blt(0, 0, imagem, 0, 0, largura, altura)
