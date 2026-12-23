"""Um "disco" de mentira para conferir mods sem o jogo: os nomes, os números e
as tabelas que o projeto publica em notes/, nos lugares em que o disco os tem.
Nada aqui vem do jogo: não há figura, música nem código dele."""
import csv
import struct
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(RAIZ / "tools/pc"), str(RAIZ / "tools/pc/fm_editor/tests"), str(RAIZ / "tools/pc/editor_facil"),
                str(RAIZ / "tools/pc/torneio")]

import cartas_novas                          # noqa: E402
import fixtures                              # noqa: E402
import montar                                # noqa: E402
from fm_editor import gamedata as g          # noqa: E402

TABELAS = RAIZ / "notes/research/fusion-and-drop-tables"
SINAIS = {"'": 0x8166, "#": 0x8194, "&": 0x8195, ",": 0x8143, "α": 0x83BF, "!": 0x8149, "?": 0x8148}
NOMES_DOS_DUELISTAS = 0x328
FALAS, PRIMEIRA_FALA = 0xF35000, 0x41       # os retratos dos diálogos (notes/dialog-portrait-bank.md)
INICIO = 0x80010000


def linhas(caminho):
    return csv.DictReader(open(caminho, encoding="utf-8"))


def escrever(pasta):
    fixtures.CHARACTERS += "".join(s for s in SINAIS if s not in fixtures.CHARACTERS)
    normal = fixtures._sjis
    fixtures._sjis = lambda letra: SINAIS.get(letra) or normal(letra)
    tipos, atributos, estrelas = ([par[0] for par in lista] for lista in (montar.TIPOS, montar.ATRIBUTOS, montar.ESTRELAS))
    cartas = {}
    for l in linhas(RAIZ / "notes/card-catalog.csv"):
        numero, tipo = int(l["id"]), tipos.index(l["type"])
        cartas[numero] = g.Card(id=numero, name=l["name"], description=f"Card {numero}.", attack=int(l["attack"] or 0),
                                defense=int(l["defense"] or 0), type=tipo,
                                attribute=atributos.index(l["attribute"]) if l["attribute"] in atributos else 6,
                                level=int(l["level"] or 0), star1=estrelas.index(l["guardian_star_1"]) if l["guardian_star_1"] in estrelas else 0,
                                star2=estrelas.index(l["guardian_star_2"]) if l["guardian_star_2"] in estrelas else 0)
    fusoes = {}
    for l in linhas(TABELAS / "fusions.csv"):
        a, b = int(l["material_a_id"]), int(l["material_b_id"])
        fusoes[min(a, b), max(a, b)] = int(l["result_id"])
    equipamentos = {}
    for l in linhas(TABELAS / "equips.csv"):
        equipamentos.setdefault(int(l["equip_id"]), []).append(int(l["monster_id"]))
    conjuntos, nomes = [{pool: {} for pool in g.POOLS} for _ in range(g.DUELIST_COUNT)], {"deck": "deck", "S/A POW": "pow", "B/C/D": "bcd", "S/A TEC": "tec"}
    for l in linhas(TABELAS / "drops.csv"):
        if int(l["duelist_id"]) < g.DUELIST_COUNT:
            conjuntos[int(l["duelist_id"])][nomes[l["pool"]]][int(l["card_id"])] = int(l["weight"])
    numeros = {carta.name: numero for numero, carta in cartas.items()}
    rituais = {numeros[ritual]: tuple(numeros[nome] for nome in (*tributos, resultado))
               for ritual, (tributos, resultado) in cartas_novas.RITUAIS.items()}
    quem = {NOMES_DOS_DUELISTAS + i: nome for i, nome in enumerate(montar.DUELISTAS) if nome}
    pasta = Path(pasta)
    (pasta / "DATA").mkdir(parents=True, exist_ok=True)
    executavel = bytearray(fixtures.make_slus(cartas, quem))
    # O cabeçalho de um PS-X EXE: onde começa, onde fica na memória e o tamanho. Não há código dentro.
    executavel[:0x34] = struct.pack("<8s8xIIII16xI", b"PS-X EXE", INICIO, 0, INICIO, len(executavel) - 0x800, 0x801FFFF0)
    (pasta / "SLUS_014.11").write_bytes(executavel)
    (pasta / "DATA/WA_MRG.MRG").write_bytes(fixtures.make_wa(fusoes, equipamentos, rituais, conjuntos))
    return pasta


def recolorir(cor, giro=0, saturacao=100, luz=100):
    """Uma cor de 15 bits como o jogo a mostra numa figura emprestada: a conta de src/pc/cards/disc_picture.c."""
    if not cor & 0x7FFF or (giro, saturacao, luz) == (0, 100, 100):
        return cor
    r, g, b = ((cor >> bits & 31) / 31 for bits in (0, 5, 10))
    alto, baixo, entre = max(r, g, b), min(r, g, b), lambda v: min(1.0, max(0.0, v))
    vao, matiz, claro, viva = alto - baixo, 0.0, (alto + baixo) / 2, 0.0
    if vao > 0:
        viva = vao / (2 - alto - baixo if claro > .5 else alto + baixo)
        matiz = (g - b) / vao if alto == r else 2 + (b - r) / vao if alto == g else 4 + (r - g) / vao
    matiz, viva, claro = matiz + giro / 60, entre(viva * saturacao / 100), entre(claro * luz / 100)
    maior = claro * (1 + viva) if claro < .5 else claro + viva - claro * viva
    menor = 2 * claro - maior

    def canal(vez):
        while vez < 0:
            vez += 6
        while vez >= 6:
            vez -= 6
        return menor + (maior - menor) * vez if vez < 1 else maior if vez < 3 else menor + (maior - menor) * (4 - vez) if vez < 4 else menor
    nova = cor & 0x8000
    for bits, volta in ((0, 2), (5, 0), (10, -2)):
        nova |= int(entre(canal(matiz + volta)) * 31 + .5) << bits
    return nova or 0x0421


def pintar_falas(wa):
    """Os 25 retratos dos diálogos, cada um com listras e cores só dele."""
    for i in range(25):
        em = FALAS + i * 0x980
        wa[em:em + 48 * 48] = bytes((x + 2 * y + i) % 64 for y in range(48) for x in range(48))
        for cor in range(64):
            struct.pack_into("<H", wa, em + 48 * 48 + 2 * cor, fixtures.art_color(80 + i, cor))


def rostos(wa):
    """Os retratos que as falas mostram, ponto a ponto, em cores de 15 bits, como o jogo os mostra: pelo código de cada um dos 25
    do disco ("41" a "59") e pelo nome da ficha de cada personagem desta edição que usa o de alguém do disco."""
    quais = {f"{PRIMEIRA_FALA + i:02X}": (FALAS + i * 0x980, ()) for i in range(25)}
    for quem, rosto in ((a["chave"].split(":")[-1], a["rosto"]) for a in montar.dados()["adversarios"] if "rosto" in a):
        if "fala" in rosto:
            quais[quem] = FALAS + (rosto["fala"] - PRIMEIRA_FALA) * 0x980, rosto["cores"]
        elif "duelista" in rosto:
            quais[quem] = fixtures.PORTRAITS + rosto["duelista"] * 0x980, rosto["cores"]
    figuras = {}
    for quem, (em, outras) in quais.items():
        cores = [recolorir(cor, *outras) & 0x7FFF for cor in struct.unpack_from("<64H", wa, em + 48 * 48)]
        figuras[quem] = tuple(cores[ponto] for ponto in wa[em:em + 48 * 48])
    return figuras


def disco(pasta, caminho):
    """O .bin com esse jogo e figuras de mentira, listras nas cores de cada carta. Devolve pontos para conferir:
    [o que é, número, x, y, cor], com as cores que o jogo mostra; também os das cartas novas e dos personagens desta
    edição, que usam as figuras dele em outras cores."""
    wa = bytearray((pasta / "DATA/WA_MRG.MRG").read_bytes())
    wa.extend(bytes(max(0, fixtures.PORTRAITS + 41 * 0x980 - len(wa))))
    dados, pontos = montar.dados(), []
    novas = {i + 1: carta[13] for i, carta in enumerate(dados["cartas"]) if len(carta) > 13}
    nossos = [a["rosto"] for a in dados["adversarios"] if "rosto" in a]

    def ponto(que, numero, x, y, em, largura, cores, outras=()):
        (cor,) = struct.unpack_from("<H", wa, cores + wa[em + y * largura + x] * 2)
        cor = recolorir(cor, *outras)
        pontos.append([que, numero, x, y, [(c << 3 | c >> 2) for c in (cor & 31, cor >> 5 & 31, cor >> 10 & 31)]])

    de_uma_carta = {rosto["carta"]: rosto["corte"] for rosto in nossos if "carta" in rosto}
    for numero in sorted({*fixtures.ART_CARDS, *(figura[0] for figura in novas.values()), *de_uma_carta}):
        fixtures.paint_art(wa, numero)
        grande = ((numero - 1) * 7 + 722) * 2048
        if numero in de_uma_carta:       # o pedaço que vira rosto é de uma cor só: ela não muda quando a figura encolhe
            x, y, lado = de_uma_carta[numero]
            for linha in range(y, y + lado):
                wa[grande + linha * 102 + x:grande + linha * 102 + x + lado] = bytes([40 + numero % 200]) * lado
    for quem in range(40):
        fixtures.paint_portrait(wa, quem)
    pintar_falas(wa)

    for numero, (de, *outras) in [*((n, (n,)) for n in fixtures.ART_CARDS), *novas.items()]:
        mini, grande = (de - 1) * 2048, ((de - 1) * 7 + 722) * 2048
        for x, y in ((0, 0), (39, 31), (7, 20)):
            ponto("mini", numero, x, y, mini, 40, mini + 0x500, outras)
        for x, y in ((0, 0), (101, 95), (50, 11)):
            ponto("grande", numero, x, y, grande, 102, grande + 0x2640, outras)
    for quem in range(40):
        em = fixtures.PORTRAITS + quem * 0x980
        ponto("retrato", quem, 5, 47, em, 48, em + 48 * 48)
    for quem, rosto in enumerate(nossos, 40):
        if "carta" in rosto:
            em, (x, y, lado) = ((rosto["carta"] - 1) * 7 + 722) * 2048, rosto["corte"]
            ponto("retrato", quem, 24, 24, em + (y + lado // 2) * 102 + x + lado // 2 - 24 * 103, 102, em + 0x2640, rosto["cores"])
            for canto in ((0, 0), (47, 47)):
                pontos.append(["retrato", quem, *canto, pontos[-1][4]])
        else:
            em = FALAS + (rosto["fala"] - PRIMEIRA_FALA) * 0x980 if "fala" in rosto else fixtures.PORTRAITS + rosto["duelista"] * 0x980
            for x, y in ((5, 47), (31, 9)):
                ponto("retrato", quem, x, y, em, 48, em + 48 * 48, rosto["cores"])
    caminho.write_bytes(fixtures.make_iso({"SLUS_014.11": (pasta / "SLUS_014.11").read_bytes(), "DATA/WA_MRG.MRG": bytes(wa)}))
    return pontos


if __name__ == "__main__":
    print(escrever(sys.argv[1]))
