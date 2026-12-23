#!/usr/bin/env python3
"""Monta o FM Editor: uma página só, que abre no navegador do PC ou do celular.

    python3 tools/pc/editor_facil/montar.py             escreve tmp/pc/FM-Editor.html
    python3 tools/pc/editor_facil/montar.py --saida X   escreve em X

A página não depende de internet nem de programa instalado. Junta o que está em
pagina.html, estilo.css, icones.svg e js/ com as tabelas do projeto: o catálogo de cartas
(notes/card-catalog.csv), as fusões e os equipamentos do jogo
(notes/research/fusion-and-drop-tables), os textos em português
(languages/pt.txt) e os decks e prêmios desta edição (tools/pc/torneio).

Só usa o Python: quem compila o jogo já tem tudo o que ela precisa.
"""
import argparse
import base64
import csv
import json
import re
import struct
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "tools/pc/torneio"))
from adversarios import JOGO, RIVAIS, TORNEIO, VITRINE  # noqa: E402
import gerar  # noqa: E402

SAIDA = RAIZ / "tmp/pc/FM-Editor.html"
TABELAS = RAIZ / "notes/research/fusion-and-drop-tables"
# A ordem dos arquivos importa: cada um usa o que veio antes.
SCRIPTS = ("base", "dados", "contas", "projeto", "pacote", "revisao", "disco", "pecas", "tela_inicio", "tela_adversarios",
           "tela_cartas", "tela_fusoes", "tela_mais", "tela_levar", "partida")

# Como o jogo numera, e como a página mostra.
TIPOS = [("Dragon", "Dragão"), ("Spellcaster", "Mago"), ("Zombie", "Zumbi"), ("Warrior", "Guerreiro"),
         ("Beast-Warrior", "Besta-Guerreira"), ("Beast", "Besta"), ("Winged Beast", "Besta Alada"),
         ("Fiend", "Demônio"), ("Fairy", "Fada"), ("Insect", "Inseto"), ("Dinosaur", "Dinossauro"),
         ("Reptile", "Réptil"), ("Fish", "Peixe"), ("Sea Serpent", "Serpente Marinha"), ("Machine", "Máquina"),
         ("Thunder", "Trovão"), ("Aqua", "Aqua"), ("Pyro", "Piro"), ("Rock", "Rocha"), ("Plant", "Planta"),
         ("Magic", "Magia"), ("Trap", "Armadilha"), ("Ritual", "Ritual"), ("Equip", "Equipamento")]
ATRIBUTOS = [("Light", "Luz"), ("Dark", "Trevas"), ("Earth", "Terra"), ("Water", "Água"), ("Fire", "Fogo"),
             ("Wind", "Vento")]
ESTRELAS = [("", ""), ("Mars", "Marte"), ("Jupiter", "Júpiter"), ("Saturn", "Saturno"), ("Uranus", "Urano"),
            ("Pluto", "Plutão"), ("Neptune", "Netuno"), ("Mercury", "Mercúrio"), ("Sun", "Sol"), ("Moon", "Lua"),
            ("Venus", "Vênus")]
RARIDADES = [("comum", "Comum"), ("incomum", "Incomum"), ("rara", "Rara"), ("super", "Super rara"),
             ("ultra", "Ultra rara"), ("lendaria", "Lendária")]
CAMPOS = [("Forest", "Floresta"), ("Wasteland", "Deserto"), ("Mountain", "Montanha"), ("Sogen", "Campina"),
          ("Umi", "Mar"), ("Yami", "Trevas")]
# notes/research/the-game.md, 5.6: o que cada campo dá a cada tipo, de 500 em 500.
BONUS_DE_CAMPO = {"Dragon": {"Mountain": 1}, "Spellcaster": {"Yami": 1}, "Zombie": {"Wasteland": 1},
                  "Warrior": {"Sogen": 1}, "Beast-Warrior": {"Forest": 1, "Sogen": 1}, "Beast": {"Forest": 1},
                  "Winged Beast": {"Mountain": 1}, "Fiend": {"Yami": 1}, "Fairy": {"Yami": -1},
                  "Insect": {"Forest": 1}, "Dinosaur": {"Wasteland": 1}, "Fish": {"Umi": 1}, "Sea Serpent": {"Umi": 1},
                  "Machine": {"Umi": -1}, "Thunder": {"Mountain": 1, "Umi": 1}, "Aqua": {"Umi": 1},
                  "Pyro": {"Umi": -1}, "Rock": {"Wasteland": 1}, "Plant": {"Forest": 1}}

FASES = [("inicio", "Egito: o começo", ["Simon Muran", "Teana", "Jono", "Villager 1", "Villager 2", "Villager 3", "Seto",
                                        "Heishin"]),
         ("torneio", "Torneio da KaibaCorp", None),
         ("volta", "Egito: a volta", ["Mage Soldier", "Jono 2nd", "Teana 2nd", "Ocean Mage", "High Mage Secmeton",
                                      "Forest Mage", "High Mage Anubisius", "Mountain Mage", "High Mage Atenza",
                                      "Desert Mage", "High Mage Martis", "Meadow Mage", "High Mage Kepura",
                                      "Labyrinth Mage", "Seto 2nd"]),
         ("final", "Batalha final", ["Guardian Sebek", "Guardian Neku", "Heishin 2nd", "Seto 3rd", "DarkNite",
                                     "Nitemare"]),
         ("livre", "Só no Duelo Livre", [VITRINE])]


def ler_textos():
    """O texto de cada carta em português, de languages/pt.txt."""
    listagem = (RAIZ / "languages/pt.txt").read_text(encoding="utf-8")
    banco = re.split(r"^@bank ", listagem, flags=re.M)
    descricoes = next(b for b in banco if b.startswith("descriptions"))
    textos = {}
    for bloco in re.finditer(r"^\[([0-9A-F ]+)\][^\n]*\n(.*?)\{end\}", descricoes, flags=re.M | re.S):
        for codigo in bloco[1].split():
            carta = int(codigo, 16) - 0xD100
            if 1 <= carta <= 722:
                texto = re.sub(r"\{[^}]*\}", "", bloco[2])
                textos[carta] = " ".join(texto.split())
    return [textos.get(i, "") for i in range(1, 723)]


def ler_nomes():
    """O nome de cada adversário como o jogo o mostra em português."""
    listagem = (RAIZ / "languages/pt.txt").read_text(encoding="utf-8")
    nomes = {}
    for bloco in re.finditer(r"^\[(83[0-9A-F]{2})\]\n(.*?)\{end\}", listagem, flags=re.M | re.S):
        numero = int(bloco[1], 16) - 0x8328
        if 1 <= numero < len(DUELISTAS):
            nomes[DUELISTAS[numero]] = bloco[2].strip()
    if len(nomes) != len(DUELISTAS) - 1:
        sys.exit("languages/pt.txt: não achei os nomes dos adversários")
    return nomes


def ler_cartas():
    raridade = {ficha["id"]: ficha["raridade"] for ficha in gerar.ler_cartas().values()}
    tipo = {ingles: i for i, (ingles, _) in enumerate(TIPOS)}
    atributo = {ingles: i for i, (ingles, _) in enumerate(ATRIBUTOS)}
    estrela = {ingles: i for i, (ingles, _) in enumerate(ESTRELAS)}
    faixa = {nome: i for i, (nome, _) in enumerate(RARIDADES)}
    cartas = []
    for linha in csv.DictReader(open(RAIZ / "notes/card-catalog.csv", encoding="utf-8")):
        numero = int(linha["id"])
        if numero != len(cartas) + 1:
            sys.exit(f"card-catalog.csv: esperava a carta {len(cartas) + 1}, veio a {numero}")
        senha = linha["password"] if linha["password"] != "N/A" else ""
        preco = int(linha["starchip_cost"]) if linha["starchip_cost"] not in ("", "N/A") else -1
        cartas.append([linha["name"], tipo[linha["type"]], atributo.get(linha["attribute"], -1), int(linha["level"]),
                       estrela[linha["guardian_star_1"]], estrela[linha["guardian_star_2"]],
                       int(linha["attack"]) // 10, int(linha["defense"]) // 10, senha, preco,
                       faixa[raridade[numero]]])
    if len(cartas) != 722:
        sys.exit(f"card-catalog.csv: {len(cartas)} cartas")
    return cartas


def ler_fusoes():
    """[a, quantas, parceira, resultado, parceira, resultado...], em 16 bits."""
    por_carta = {}
    for linha in csv.DictReader(open(TABELAS / "fusions.csv", encoding="utf-8")):
        a, b, r = (int(linha[k]) for k in ("material_a_id", "material_b_id", "result_id"))
        por_carta.setdefault(min(a, b), []).append((max(a, b), r))
    numeros = []
    for a in sorted(por_carta):
        numeros += [a, len(por_carta[a])]
        for b, r in sorted(por_carta[a]):
            numeros += [b, r]
    return base64.b64encode(struct.pack(f"<{len(numeros)}H", *numeros)).decode("ascii")


def ler_equipamentos():
    equipamentos = {}
    for linha in csv.DictReader(open(TABELAS / "equips.csv", encoding="utf-8")):
        equipamentos.setdefault(int(linha["equip_id"]), []).append(int(linha["monster_id"]))
    return equipamentos


def ler_originais():
    """Os decks e prêmios do disco, para quem quiser voltar a eles."""
    nome_do_conjunto = {"deck": "deck", "S/A POW": "pow", "B/C/D": "bcd", "S/A TEC": "tec"}
    originais = {}
    for linha in csv.DictReader(open(TABELAS / "drops.csv", encoding="utf-8")):
        conjunto = originais.setdefault(int(linha["duelist_id"]), {}).setdefault(nome_do_conjunto[linha["pool"]], [])
        conjunto += [int(linha["card_id"]), int(linha["weight"])]
    return originais


def ler_adversarios(cartas):
    numero = {carta[0]: i + 1 for i, carta in enumerate(cartas)}
    originais, nomes = ler_originais(), ler_nomes()

    def conjunto(caminho, chave=None):
        dado = json.loads(caminho.read_text(encoding="utf-8"))
        dado = dado if chave is None else dado[chave]
        return [x for nome, peso in dado.items() if nome != "replace" for x in (numero[nome], peso)]

    rival = {ficha["antes"]: chave for chave, ficha in RIVAIS.items()}
    adversarios = []
    for fase, _, quem in FASES:
        for nome in quem or [n for dono in TORNEIO for n in (rival[dono], dono)]:
            novo = nome in RIVAIS
            pasta = RAIZ / "mods" / ("grande-torneio" if novo else "equilibrio")
            ficha = {
                "chave": f"grande-torneio:{nome}" if novo else nome, "fase": fase,
                "nome": RIVAIS[nome]["nome"] if novo else nomes[nome],
                "forca": (RIVAIS if novo else JOGO).get(nome, {}).get("forca", 0)}
            if novo:
                ficha["antes"] = RIVAIS[nome]["antes"]
                ficha["copia"] = DUELISTAS.index(RIVAIS[nome]["copia"])
                retrato = AQUI / "retratos" / f"{nome}.jpg"
                if retrato.is_file():
                    ficha["retrato"] = "data:image/jpeg;base64," + base64.b64encode(retrato.read_bytes()).decode("ascii")
            else:
                ficha["id"] = DUELISTAS.index(nome)
                ficha["original"] = originais[ficha["id"]]
            if (pasta / "decks" / f"{nome}.json").is_file():
                ficha["deck"] = conjunto(pasta / "decks" / f"{nome}.json")
            for qual in ("pow", "bcd", "tec"):
                ficha[qual] = conjunto(pasta / "drops" / f"{nome}.json", qual)
            adversarios.append(ficha)
    if len(adversarios) != 48:
        sys.exit(f"esperava 48 adversários, vieram {len(adversarios)}")
    return adversarios


DUELISTAS = ["", "Simon Muran", "Teana", "Jono", "Villager 1", "Villager 2", "Villager 3", "Seto", "Heishin",
             "Rex Raptor", "Weevil Underwood", "Mai Valentine", "Bandit Keith", "Shadi", "Yami Bakura", "Pegasus",
             "Isis", "Kaiba", "Mage Soldier", "Jono 2nd", "Teana 2nd", "Ocean Mage", "High Mage Secmeton",
             "Forest Mage", "High Mage Anubisius", "Mountain Mage", "High Mage Atenza", "Desert Mage",
             "High Mage Martis", "Meadow Mage", "High Mage Kepura", "Labyrinth Mage", "Seto 2nd", "Guardian Sebek",
             "Guardian Neku", "Heishin 2nd", "Seto 3rd", "DarkNite", "Nitemare", "Duel Master K"]


def dados():
    cartas = ler_cartas()
    return {
        "tipos": TIPOS, "atributos": ATRIBUTOS, "estrelas": ESTRELAS, "raridades": RARIDADES, "campos": CAMPOS,
        "bonusDeCampo": [[BONUS_DE_CAMPO.get(tipo, {}).get(campo, 0) * 500 for campo, _ in CAMPOS]
                         for tipo, _ in TIPOS[:20]],
        "fases": [[chave, titulo] for chave, titulo, _ in FASES], "torneio": TORNEIO,
        "cartas": cartas, "textos": ler_textos(), "fusoes": ler_fusoes(), "equipamentos": ler_equipamentos(),
        "adversarios": ler_adversarios(cartas)}


def montar():
    pagina = (AQUI / "pagina.html").read_text(encoding="utf-8")
    partes = {
        "/*ESTILO*/": (AQUI / "estilo.css").read_text(encoding="utf-8"),
        "<!--ICONES-->": (AQUI / "icones.svg").read_text(encoding="utf-8"),
        "/*DADOS*/": json.dumps(dados(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        "/*PROGRAMA*/": "\n".join((AQUI / "js" / f"{nome}.js").read_text(encoding="utf-8") for nome in SCRIPTS)}
    if "</script" in partes["/*PROGRAMA*/"].lower():
        sys.exit("um dos arquivos de js/ tem </script no meio do texto")
    for marca, texto in partes.items():
        if pagina.count(marca) != 1:
            sys.exit(f"pagina.html deve ter {marca} uma vez")
        pagina = pagina.replace(marca, texto)
    return pagina


def main():
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--saida", type=Path, default=SAIDA)
    opcoes = opcoes.parse_args()
    pagina = montar()
    opcoes.saida.parent.mkdir(parents=True, exist_ok=True)
    opcoes.saida.write_text(pagina, encoding="utf-8")
    print(f"{opcoes.saida}: {len(pagina.encode('utf-8')) // 1024} KB")


if __name__ == "__main__":
    main()
