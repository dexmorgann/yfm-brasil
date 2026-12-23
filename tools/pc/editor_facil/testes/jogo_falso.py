"""Um "disco" de mentira para conferir mods sem o jogo: os nomes, os números e
as tabelas que o projeto publica em notes/, nos lugares em que o disco os tem.
Nada aqui vem do jogo: não há figura, música nem código dele."""
import csv
import struct
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(RAIZ / "tools/pc"), str(RAIZ / "tools/pc/fm_editor/tests"), str(RAIZ / "tools/pc/editor_facil")]

import fixtures                              # noqa: E402
import montar                                # noqa: E402
from fm_editor import gamedata as g          # noqa: E402

TABELAS = RAIZ / "notes/research/fusion-and-drop-tables"
SINAIS = {"'": 0x8166, "#": 0x8194, "&": 0x8195, ",": 0x8143, "α": 0x83BF, "!": 0x8149, "?": 0x8148}
NOMES_DOS_DUELISTAS = 0x328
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
    # Só os rituais que o projeto descreve (notes/research/the-game.md); os outros ficam sem receita.
    rituais = {670: (35, 39, 58, 364)}
    quem = {NOMES_DOS_DUELISTAS + i: nome for i, nome in enumerate(montar.DUELISTAS) if nome}
    pasta = Path(pasta)
    (pasta / "DATA").mkdir(parents=True, exist_ok=True)
    executavel = bytearray(fixtures.make_slus(cartas, quem))
    # O cabeçalho de um PS-X EXE: onde começa, onde fica na memória e o tamanho. Não há código dentro.
    executavel[:0x34] = struct.pack("<8s8xIIII16xI", b"PS-X EXE", INICIO, 0, INICIO, len(executavel) - 0x800, 0x801FFFF0)
    (pasta / "SLUS_014.11").write_bytes(executavel)
    (pasta / "DATA/WA_MRG.MRG").write_bytes(fixtures.make_wa(fusoes, equipamentos, rituais, conjuntos))
    return pasta


def disco(pasta, caminho):
    """O .bin com esse jogo e figuras de mentira, listras nas cores de cada carta. Devolve pontos para conferir:
    [o que é, número, x, y, cor], com as cores que o jogo mostra."""
    wa = bytearray((pasta / "DATA/WA_MRG.MRG").read_bytes())
    wa.extend(bytes(max(0, fixtures.PORTRAITS + 41 * 0x980 - len(wa))))
    pontos = []

    def ponto(que, numero, x, y, em, largura, cores):
        (cor,) = struct.unpack_from("<H", wa, cores + wa[em + y * largura + x] * 2)
        pontos.append([que, numero, x, y, [(c << 3 | c >> 2) for c in (cor & 31, cor >> 5 & 31, cor >> 10 & 31)]])

    for numero in fixtures.ART_CARDS:
        fixtures.paint_art(wa, numero)
        mini, grande = (numero - 1) * 2048, ((numero - 1) * 7 + 722) * 2048
        for x, y in ((0, 0), (39, 31), (7, 20)):
            ponto("mini", numero, x, y, mini, 40, mini + 0x500)
        for x, y in ((0, 0), (101, 95), (50, 11)):
            ponto("grande", numero, x, y, grande, 102, grande + 0x2640)
    for quem in range(40):
        fixtures.paint_portrait(wa, quem)
        em = fixtures.PORTRAITS + quem * 0x980
        ponto("retrato", quem, 5, 47, em, 48, em + 48 * 48)
    caminho.write_bytes(fixtures.make_iso({"SLUS_014.11": (pasta / "SLUS_014.11").read_bytes(), "DATA/WA_MRG.MRG": bytes(wa)}))
    return pontos


if __name__ == "__main__":
    print(escrever(sys.argv[1]))
