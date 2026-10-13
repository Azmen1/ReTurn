from pathlib import Path

import pyxel
from PIL import Image as PNGImage, ImageOps


PASTA_ASSETS = Path(__file__).resolve().parents[1] / "assets"

ARQUIVOS_FUNDO = {
    "menu": "menu.png",
    "loja": "loja.png",
    "batalha": "batalha.png",
    "final": "final.png",
}

FUNDOS = {}


def carregar_fundos():
    """Chamar uma vez, depois de carregar os sprites."""
    paleta_atual = list(pyxel.colors)
    cores_disponiveis = 256 - len(paleta_atual)

    if cores_disponiveis < 1:
        raise ValueError(
            "A paleta nao possui espaco para os fundos."
        )

    # Reune as imagens para criar uma paleta comum.
    atlas = PNGImage.new(
        "RGB",
        (320, 240 * len(ARQUIVOS_FUNDO)),
    )

    for index, arquivo in enumerate(ARQUIVOS_FUNDO.values()):
        caminho = PASTA_ASSETS / arquivo

        if not caminho.is_file():
            raise FileNotFoundError(
                f"Fundo nao encontrado: {caminho}"
            )

        with PNGImage.open(caminho) as source:
            imagem = ImageOps.fit(
                source.convert("RGB"),
                (320, 240),
                method=PNGImage.Resampling.NEAREST,
            )

        atlas.paste(imagem, (0, index * 240))

    # Usa somente os indices de cores ainda disponiveis.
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
        r, g, b = paleta_png[indice * 3:indice * 3 + 3]
        novas_cores.append((r << 16) | (g << 8) | b)
        traducao[indice] = len(paleta_atual) + offset

    # Preserva as cores da interface e dos personagens.
    pyxel.colors[:] = paleta_atual + novas_cores

    for index, nome in enumerate(ARQUIVOS_FUNDO):
        recorte = atlas.crop((0, index * 240, 320, (index + 1) * 240,))

        # Algumas telas ainda sao desenhadas em 160x120.
        for largura, altura in ((320, 240), (160, 120)):
            imagem = recorte.resize((largura, altura), PNGImage.Resampling.NEAREST,)
            recurso = pyxel.Image(largura, altura)
            recurso.data_ptr()[:] = (imagem.tobytes().translate(bytes(traducao)))
            FUNDOS[nome, largura, altura] = recurso


def desenhar_fundo(nome, largura=320, altura=240):
    imagem = FUNDOS[nome, largura, altura]

    pyxel.blt(0, 0, imagem, 0, 0, largura, altura,)