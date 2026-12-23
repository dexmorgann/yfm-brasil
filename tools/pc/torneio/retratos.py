#!/usr/bin/env python3
"""Desenha os retratos dos rivais do torneio.

São emblemas originais, um por rival, feitos aqui com formas simples: nada é
copiado do anime, do mangá nem do disco. O jogo mostra o retrato em 48x48 e,
com a resolução interna em 2x ou mais, na resolução do arquivo
(notes/more-duelists.md, "The portraits/ folder"), então cada desenho tem de
ser entendido nos dois tamanhos.

Téa e Joey não têm retrato aqui: usam o rosto de Teana e de Jono, que o disco
já traz. Para trocar qualquer um, basta pôr outro PNG com o mesmo nome em
mods/grande-torneio/portraits/.

    python3 tools/pc/torneio/retratos.py            grava os PNGs
    python3 tools/pc/torneio/retratos.py --folha X  grava uma folha para olhar
"""
import argparse
import math
import pathlib

from PIL import Image, ImageChops, ImageDraw, ImageFilter

RAIZ = pathlib.Path(__file__).resolve().parents[3]
PASTA = RAIZ / "mods" / "grande-torneio" / "portraits"
TELA = 1024     # o desenho; o arquivo sai com 256, sem serrilhado
SAIDA = 256
TINTA = (24, 18, 36)


def cor(hexa):
    return tuple(int(hexa[i:i + 2], 16) for i in (0, 2, 4))


def mistura(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def degrade(cima, baixo):
    tela = Image.new("RGB", (1, TELA))
    for y in range(TELA):
        tela.putpixel((0, y), mistura(cima, baixo, y / (TELA - 1)))
    return tela.resize((TELA, TELA))


def raios(tela, centro, quantos, tom, forca):
    """Raios saindo de um ponto, por cima do fundo."""
    mascara = Image.new("L", (TELA, TELA), 0)
    lapis = ImageDraw.Draw(mascara)
    for i in range(quantos):
        a, b = (2 * math.pi * (i + d) / quantos for d in (0, 0.5))
        longe = TELA * 1.6
        lapis.polygon([centro, (centro[0] + longe * math.cos(a), centro[1] + longe * math.sin(a)),
                       (centro[0] + longe * math.cos(b), centro[1] + longe * math.sin(b))], fill=forca)
    tela.paste(Image.new("RGB", tela.size, tom), mask=mascara)


def brilho(tela, centro, raio, tom, forca):
    mascara = Image.new("L", (TELA, TELA), 0)
    ImageDraw.Draw(mascara).ellipse([centro[0] - raio, centro[1] - raio, centro[0] + raio, centro[1] + raio],
                                    fill=forca)
    tela.paste(Image.new("RGB", tela.size, tom), mask=mascara.filter(ImageFilter.GaussianBlur(raio * 0.35)))


def circulo(lapis, x, y, raio, dentro, traco=0):
    if traco:
        lapis.ellipse([x - raio - traco, y - raio - traco, x + raio + traco, y + raio + traco], fill=TINTA)
    lapis.ellipse([x - raio, y - raio, x + raio, y + raio], fill=dentro)


def poligono(lapis, pontos, dentro, traco=0):
    if traco:
        lapis.line(pontos + pontos[:2], fill=TINTA, width=traco * 2, joint="curve")
        for x, y in pontos:
            lapis.ellipse([x - traco, y - traco, x + traco, y + traco], fill=TINTA)
    lapis.polygon(pontos, fill=dentro)


def curva(*controles, passos=24):
    """Uma curva de Bézier por quatro pontos de cada vez, emendadas."""
    pontos = []
    for i in range(0, len(controles) - 1, 3):
        p0, p1, p2, p3 = controles[i:i + 4]
        for n in range(passos + (i + 4 >= len(controles))):
            t = n / passos
            u = 1 - t
            pontos.append(tuple(u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * d
                                for a, b, c, d in zip(p0, p1, p2, p3)))
    return pontos


def estrela(x, y, raio, pontas=5, dentro=0.45, giro=-math.pi / 2):
    return [(x + r * math.cos(giro + math.pi * i / pontas), y + r * math.sin(giro + math.pi * i / pontas))
            for i in range(pontas * 2) for r in (raio if i % 2 == 0 else raio * dentro,)]


def mokuba():
    """Um rei de xadrez dentro de uma cápsula de brinquedo."""
    tela = degrade(cor("3f7be0"), cor("142a6b"))
    raios(tela, (512, 512), 14, cor("8fc0ff"), 70)
    brilho(tela, (512, 500), 380, cor("bfe0ff"), 120)
    capsula = Image.new("RGBA", (TELA, TELA), (0, 0, 0, 0))
    lapis = ImageDraw.Draw(capsula)
    lapis.rounded_rectangle([236, 66, 788, 958], 276, fill=TINTA)
    lapis.rounded_rectangle([264, 94, 760, 930], 248, fill=cor("d9f1ff"))
    lapis.pieslice([264, 434, 760, 930], 0, 180, fill=cor("ff9a2e"))
    lapis.rectangle([264, 600, 760, 684], fill=cor("ff9a2e"))
    lapis.pieslice([264, 434, 760, 930], 0, 62, fill=cor("d9701a"))
    lapis.polygon([(760, 600), (760, 684), (512, 684), (690, 600)], fill=cor("d9701a"))
    rei = [(420, 600), (446, 470), (398, 340), (470, 384), (512, 300), (554, 384), (626, 340), (578, 470), (604, 600)]
    poligono(lapis, rei, cor("ffd23c"), 16)
    lapis.line([(512, 300), (512, 196)], fill=TINTA, width=56)
    lapis.line([(466, 240), (558, 240)], fill=TINTA, width=56)
    lapis.line([(512, 296), (512, 208)], fill=cor("ffd23c"), width=24)
    lapis.line([(478, 240), (546, 240)], fill=cor("ffd23c"), width=24)
    lapis.rounded_rectangle([222, 560, 802, 640], 34, fill=TINTA)
    lapis.rounded_rectangle([246, 582, 778, 618], 16, fill=cor("ffc27a"))
    lapis.arc([312, 142, 712, 542], 178, 226, fill=(255, 255, 255), width=34)
    capsula = capsula.rotate(-24, Image.BICUBIC)
    tela.paste(capsula, mask=capsula.getchannel("A"))
    return tela


def bonz():
    """Uma caveira de capuz diante da lua."""
    tela = degrade(cor("20383a"), cor("0c1218"))
    brilho(tela, (512, 380), 420, cor("8fd36a"), 150)
    lapis = ImageDraw.Draw(tela)
    circulo(lapis, 512, 400, 330, cor("cfe88a"))
    for x, y, r in ((330, 260, 46), (690, 300, 60), (640, 170, 30)):
        circulo(lapis, x, y, r, cor("b5d06f"))
    capuz = curva((512, 120), (300, 130), (190, 330), (200, 620), (200, 780), (110, 900), (40, 1040),
                  (300, 1060), (724, 1060), (984, 1040), (914, 900), (824, 780), (824, 620),
                  (834, 330), (724, 130), (512, 120))
    poligono(lapis, capuz, cor("5b3a86"), 24)
    poligono(lapis, curva((512, 250), (360, 250), (290, 400), (300, 620), (306, 790), (400, 900), (512, 910),
                          (624, 900), (718, 790), (724, 620), (734, 400), (664, 250), (512, 250)), cor("160e22"))
    cranio = curva((512, 300), (380, 300), (320, 400), (326, 520), (330, 620), (372, 650), (400, 672),
                   (404, 760), (420, 800), (512, 804), (604, 800), (620, 760), (624, 672),
                   (652, 650), (694, 620), (698, 520), (704, 400), (644, 300), (512, 300))
    poligono(lapis, cranio, cor("f1ecd8"), 18)
    for x in (428, 596):
        circulo(lapis, x, 530, 68, TINTA)
        circulo(lapis, x + 6, 536, 24, cor("a6ff4d"))
    poligono(lapis, [(512, 596), (480, 660), (544, 660)], TINTA)
    for x in (436, 474, 512, 550, 588):
        lapis.line([(x, 706), (x, 790)], fill=TINTA, width=14)
    lapis.line([(412, 706), (612, 706)], fill=TINTA, width=14)
    return tela


def mako():
    """Um arpão sobre a onda, ao nascer do sol."""
    tela = degrade(cor("ff9d3c"), cor("ffe08a"))
    raios(tela, (512, 470), 16, cor("fff2b8"), 80)
    lapis = ImageDraw.Draw(tela)
    circulo(lapis, 512, 470, 210, cor("fff3c4"))
    lapis.line([(236, 906), (742, 190)], fill=TINTA, width=74)
    lapis.line([(236, 906), (742, 190)], fill=cor("a8713a"), width=36)
    poligono(lapis, [(846, 42), (842, 274), (764, 216), (700, 250), (690, 136)], cor("e8eef4"), 20)
    lapis.line([(846, 42), (740, 192)], fill=cor("a9b8c8"), width=20)
    onda = curva((-40, 760), (120, 520), (330, 470), (470, 560), (560, 618), (560, 730), (470, 738),
                 (420, 742), (396, 700), (424, 668), (300, 640), (300, 850), (520, 850),
                 (720, 850), (800, 660), (1064, 640), (1064, 800), (1064, 900), (1064, 1064),
                 (700, 1064), (300, 1064), (-40, 1064), (-40, 960), (-40, 860), (-40, 760))
    poligono(lapis, onda, cor("1f8fc4"), 24)
    lapis.line(curva((-20, 800), (130, 590), (320, 520), (440, 596)), fill=cor("e9fbff"), width=40, joint="curve")
    lapis.line(curva((330, 860), (560, 960), (760, 740), (1040, 712)), fill=cor("8fdcf2"), width=30, joint="curve")
    lapis.line(curva((60, 960), (240, 900), (380, 960), (560, 990)), fill=cor("8fdcf2"), width=26, joint="curve")
    for x, y, r in ((560, 520, 26), (636, 566, 18), (520, 452, 16)):
        circulo(lapis, x, y, r, cor("e9fbff"), 10)
    return tela


def espa_roba():
    """O olho que diz ver as cartas."""
    tela = degrade(cor("5a1e8c"), cor("1c0a3a"))
    lapis = ImageDraw.Draw(tela)
    for raio, tom in ((560, "6c2aa6"), (450, "42147a"), (345, "7a35b8")):
        circulo(lapis, 512, 520, raio, cor(tom))
    for lado in (-1, 1):
        x = 512 + lado * 330
        poligono(lapis, [(x, 60), (x - lado * 120, 250), (x - lado * 40, 246), (x - lado * 96, 400),
                         (x + lado * 90, 196), (x + lado * 6, 204), (x + lado * 70, 60)], cor("ffe14d"), 18)
    olho = curva((70, 540), (230, 330), (380, 260), (512, 260), (644, 260), (794, 330), (954, 540),
                 (794, 750), (644, 820), (512, 820), (380, 820), (230, 750), (70, 540))
    poligono(lapis, olho, cor("f6f1ff"), 28)
    circulo(lapis, 512, 540, 224, cor("24c6c8"), 18)
    circulo(lapis, 512, 540, 160, cor("0e7f96"))
    espiral = [(512 + (24 + 11.5 * a) * math.cos(a), 540 + (24 + 11.5 * a) * math.sin(a))
               for a in (i * 0.12 for i in range(132))]
    lapis.line(espiral, fill=cor("d6fff8"), width=22, joint="curve")
    circulo(lapis, 512, 540, 58, TINTA)
    circulo(lapis, 590, 452, 44, (255, 255, 255))
    return tela


def panik():
    """O castelo das sombras, com as últimas janelas acesas."""
    tela = degrade(cor("2b1440"), cor("7a2350"))
    brilho(tela, (690, 300), 250, cor("ff9ad0"), 110)
    lapis = ImageDraw.Draw(tela)
    poligono(lapis, [(760, 20), (596, 330), (706, 322), (620, 600), (880, 236), (764, 246), (880, 20)],
             cor("fff07a"), 18)
    escuro = cor("171024")
    for x, y, largura in ((150, 430, 170), (704, 520, 170), (386, 250, 250)):
        lapis.rectangle([x, y, x + largura, 1024], fill=escuro)
        ameia = largura / 5
        for i in (0, 2, 4):
            lapis.rectangle([x + i * ameia, y - 56, x + (i + 1) * ameia, y + 2], fill=escuro)
    for x, y, largura, altura in ((386, 250, 250, 190),):
        poligono(lapis, [(x - 34, y - 40), (x + largura / 2, y - altura - 20), (x + largura + 34, y - 40)],
                 cor("3b1c56"), 16)
    lapis.rectangle([90, 700, 934, 1024], fill=escuro)
    for i in range(9):
        if i % 2 == 0:
            lapis.rectangle([90 + i * 93.8, 640, 90 + (i + 1) * 93.8, 704], fill=escuro)
    luz = cor("ff5a4d")
    for x, y in ((452, 380), (572, 380)):       # os olhos do castelo
        poligono(lapis, [(x - 40, y - 22), (x + 40, y - 22 + (24 if x < 512 else 0)), (x + 40, y + 34),
                         (x - 40, y + 34)] if x < 512 else
                 [(x - 40, y + 2), (x + 40, y - 22), (x + 40, y + 34), (x - 40, y + 34)], luz)
    for x, y in ((235, 540), (789, 610)):
        lapis.rounded_rectangle([x - 24, y - 40, x + 24, y + 40], 24, fill=cor("ffc65c"))
    lapis.pieslice([412, 760, 612, 960], 180, 360, fill=luz)
    lapis.rectangle([412, 858, 612, 1024], fill=luz)
    for x in (452, 492, 532, 572):
        lapis.line([(x, 760), (x, 1024)], fill=escuro, width=14)
    return tela


def para_e_dox():
    """As duas portas do labirinto."""
    tela = Image.new("RGB", (TELA, TELA), cor("e8842c"))
    lapis = ImageDraw.Draw(tela)
    lapis.rectangle([512, 0, 1024, 1024], fill=cor("2f9a63"))
    muro = [[(0, 60), (420, 60), (420, 160), (120, 160), (120, 0)],
            [(0, 260), (60, 260), (60, 1024)], [(512, 0), (512, 1024)],
            [(904, 0), (904, 160), (604, 160), (604, 60), (1024, 60)], [(1024, 260), (964, 260), (964, 1024)]]
    for linha in muro:
        lapis.line(linha, fill=cor("4a2412") if linha[0][0] < 512 else cor("0d3d2a"), width=34, joint="curve")
    lapis.line(muro[2], fill=TINTA, width=30)
    for x, claro, escuro in ((282, "ffd27a", "b4541a"), (742, "b9f0c4", "17643f")):
        lapis.pieslice([x - 190, 220, x + 190, 600], 180, 360, fill=TINTA)
        lapis.rectangle([x - 190, 408, x + 190, 1024], fill=TINTA)
        lapis.pieslice([x - 160, 250, x + 160, 570], 180, 360, fill=cor(escuro))
        lapis.rectangle([x - 160, 408, x + 160, 1024], fill=cor(escuro))
        for d in (-80, 0, 80):
            lapis.line([(x + d, 262), (x + d, 1024)], fill=mistura(cor(escuro), TINTA, 0.45), width=12)
        circulo(lapis, x, 530, 106, cor(claro), 18)
        circulo(lapis, x + 104, 790, 24, cor("ffe14d"), 14)
    for i in range(8):                                                     # o sol
        a = math.pi * i / 4
        lapis.line([(282 + 58 * math.cos(a), 530 + 58 * math.sin(a)), (282 + 88 * math.cos(a), 530 + 88 * math.sin(a))],
                   fill=cor("b4541a"), width=20)
    circulo(lapis, 282, 530, 44, cor("b4541a"))
    circulo(lapis, 742, 530, 74, cor("17643f"))                            # e a lua
    circulo(lapis, 776, 512, 62, cor("b9f0c4"))
    return tela


def arkana():
    """A cartola e a máscara do ilusionista."""
    tela = degrade(cor("a3122c"), cor("3a0512"))
    raios(tela, (512, 620), 16, cor("e8485a"), 90)
    lapis = ImageDraw.Draw(tela)
    copa = curva((262, 420), (300, 300), (250, 160), (240, 70), (400, 10), (624, 10), (784, 70),
                 (774, 160), (724, 300), (762, 420), (600, 470), (424, 470), (262, 420))
    poligono(lapis, copa, cor("2a2440"), 22)
    faixa = curva((272, 330), (420, 390), (604, 390), (752, 330), (758, 370), (760, 400), (762, 430),
                  (600, 480), (424, 480), (262, 430), (264, 400), (268, 370), (272, 330))
    poligono(lapis, faixa, cor("ffcf3f"))
    aba = curva((70, 400), (250, 520), (774, 520), (954, 400), (930, 500), (800, 580), (512, 580),
                (224, 580), (94, 500), (70, 400))
    poligono(lapis, aba, cor("2a2440"), 22)
    rosto = curva((236, 590), (400, 630), (624, 630), (788, 590), (800, 760), (690, 960), (512, 1000),
                  (334, 960), (224, 760), (236, 590))
    poligono(lapis, rosto, cor("f7f3ea"), 22)
    metade = Image.new("L", (TELA, TELA), 0)
    ImageDraw.Draw(metade).polygon(rosto, fill=255)
    corte = Image.new("L", (TELA, TELA), 0)
    ImageDraw.Draw(corte).rectangle([512, 0, 1024, 1024], fill=255)
    tela.paste(Image.new("RGB", tela.size, cor("4b2a78")), mask=ImageChops.multiply(metade, corte))
    for lado, tom in ((-1, TINTA), (1, cor("ffe14d"))):
        x = 512 + lado * 132
        poligono(lapis, curva((x - 88, 720 + lado * 0), (x - 40, 650), (x + 40, 650), (x + 88, 720),
                              (x + 40, 770), (x - 40, 770), (x - 88, 720)), tom)
    lapis.arc([376, 740, 648, 920], 25, 90, fill=cor("ffe14d"), width=24)
    lapis.arc([376, 740, 648, 920], 90, 155, fill=TINTA, width=24)
    return tela


DESENHOS = {"mokuba": mokuba, "bonz": bonz, "mako": mako, "espa-roba": espa_roba, "panik": panik,
            "para-e-dox": para_e_dox, "arkana": arkana}


def main():
    partes = argparse.ArgumentParser(description="Desenha os retratos dos rivais do torneio.")
    partes.add_argument("--folha", type=pathlib.Path, help="grava só uma folha com todos, grandes e em 48x48")
    opcoes = partes.parse_args()
    prontos = {nome: desenho().resize((SAIDA, SAIDA), Image.LANCZOS) for nome, desenho in DESENHOS.items()}
    if opcoes.folha:
        folha = Image.new("RGB", (len(prontos) * (SAIDA + 12) + 12, SAIDA + 48 * 3 + 36), (40, 40, 48))
        for i, imagem in enumerate(prontos.values()):
            x = 12 + i * (SAIDA + 12)
            folha.paste(imagem, (x, 12))
            pequeno = imagem.resize((48, 48), Image.BOX).quantize(64).convert("RGB")
            folha.paste(pequeno.resize((144, 144), Image.NEAREST), (x + 56, SAIDA + 24))
        folha.save(opcoes.folha)
        return
    PASTA.mkdir(parents=True, exist_ok=True)
    for nome, imagem in prontos.items():
        imagem.save(PASTA / f"{nome}.png", optimize=True)
    print(f"{len(prontos)} retratos em {PASTA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
