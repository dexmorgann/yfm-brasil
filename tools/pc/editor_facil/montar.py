#!/usr/bin/env python3
"""Monta o FM Editor: uma página só, que abre no navegador do PC ou do celular.

    python3 tools/pc/editor_facil/montar.py             escreve tmp/pc/FM-Editor.html
    python3 tools/pc/editor_facil/montar.py --saida X   escreve em X

A página não depende de internet nem de programa instalado. Junta o que está em
pagina.html, estilo.css, icones.svg e js/ com as tabelas do projeto: o catálogo de cartas
(notes/card-catalog.csv), as fusões e os equipamentos do jogo
(notes/research/fusion-and-drop-tables), os textos em português
(languages/pt.txt) e as cartas novas, os personagens, os decks e os prêmios
desta edição (tools/pc/torneio e mods/).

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
from adversarios import HISTORIA, JOGO, RIVAIS, TORNEIO, VITRINE  # noqa: E402
import cartas_novas  # noqa: E402
import gerar  # noqa: E402

SAIDA = RAIZ / "tmp/pc/FM-Editor.html"
TABELAS = RAIZ / "notes/research/fusion-and-drop-tables"
# A ordem dos arquivos importa: cada um usa o que veio antes.
SCRIPTS = ("base", "dados", "contas", "projeto", "pacote", "revisao", "disco", "pecas", "tela_inicio", "tela_adversarios",
           "tela_cartas", "tela_fusoes", "tela_mais", "tela_levar", "partida")

# Como o jogo numera, e como a página mostra.
TIPOS = list(cartas_novas.TIPOS.items())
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

# Quem se enfrenta em cada parte da história, na ordem de quem aceita tudo. Os cinco santuários podem ser em outra; e os
# dezoito que têm lugar no torneio saem de TORNEIO, com as visitas da loja onde elas acontecem.
VISITAS = {"mokuba": "solomon", "mako": "joey-reino", "panik": "yugi"}
FASES = [("inicio", "Egito: o começo", ["Simon Muran", "isis-sacerdotisa", "mana", "Teana", "Villager 1", "Villager 2",
                                        "Villager 3", "mahad", "Jono", "Seto", "bakura-ladrao", "Heishin"]),
         ("torneio", "Torneio da KaibaCorp", [n for quem in gerar.ordem_do_torneio()
                                              for n in ([VISITAS[quem]] if quem in VISITAS else []) + [quem]]),
         ("volta", "Egito: a volta", ["Mage Soldier", "karim", "shada", "Jono 2nd", "Teana 2nd", "mana-maga",
                                      "mahad-mago", "dartz", "Ocean Mage", "High Mage Secmeton", "odion", "Forest Mage",
                                      "High Mage Anubisius", "Labyrinth Mage", "Seto 2nd", "kisara", "noah",
                                      "Mountain Mage", "High Mage Atenza", "rei-dos-ladroes", "marik", "Desert Mage",
                                      "High Mage Martis", "rafael", "Meadow Mage", "High Mage Kepura", "yami-yugi"]),
         ("final", "Batalha final", ["aknadin", "Guardian Sebek", "Guardian Neku", "Heishin 2nd", "Seto 3rd",
                                     "DarkNite", "Nitemare"]),
         ("livre", "Só no Duelo Livre", ["mai-batalha", "joey-batalha", "kaiba-batalha", VITRINE])]
# Sem senha não se compra: é o que o jogo cobra por uma carta de mod até alguém dizer outra coisa.
PRECO_DAS_NOVAS = 999999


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
    return [textos.get(i, "") for i in range(1, 723)] + [nova["pt"] for nova in cartas_novas.CARTAS]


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
    """As 722 do disco e, depois delas, as novas desta edição, com três coisas a mais: como um mod as chama, a carta
    base (as fusões, os equipamentos e as estrelas são os dela) e a figura, [carta, giro, saturação, luz]."""
    raridade = {ficha["id"]: ficha["raridade"] for ficha in gerar.com_novas(gerar.ler_cartas()).values()}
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
    numero = {carta[0]: i + 1 for i, carta in enumerate(cartas)}
    for nova in cartas_novas.CARTAS:
        base, figura = numero[nova["base"]], nova["figura"]
        cartas.append([nova["nome"], tipo[nova["tipo"]], atributo.get(nova.get("atributo"), -1), nova.get("nivel", 0),
                       *cartas[base - 1][4:6], nova["atk"] // 10, nova["defesa"] // 10, "", PRECO_DAS_NOVAS,
                       faixa[raridade[len(cartas) + 1]],
                       cartas_novas.referencia(nova["nome"]), base,
                       [numero[figura["card"]], figura["hue"], figura["saturation"], figura["light"]]])
    return cartas


def familias(cartas):
    """Cada carta do disco com as novas que a têm por base: {carta: [ela, nova, nova...]}."""
    juntas = {}
    for i, carta in enumerate(cartas):
        juntas.setdefault(carta[12] if len(carta) > 11 else i + 1, []).append(i + 1)
    return juntas


def numeros(cartas):
    return {carta[0]: i + 1 for i, carta in enumerate(cartas)}


def ler_fusoes(cartas):
    """[a, quantas, parceira, resultado, parceira, resultado...], em 16 bits. Uma carta nova funde como a base dela."""
    familia, numero, por_carta = familias(cartas), numeros(cartas), {}
    for linha in csv.DictReader(open(TABELAS / "fusions.csv", encoding="utf-8")):
        a, b, r = (int(linha[k]) for k in ("material_a_id", "material_b_id", "result_id"))
        for x in familia[a]:
            for y in familia[b]:
                por_carta.setdefault(min(x, y), {})[max(x, y)] = r
    for nomes in cartas_novas.FUSOES:
        a, b, r = (numero[nome] for nome in nomes)
        por_carta.setdefault(min(a, b), {})[max(a, b)] = r
    lista = []
    for a in sorted(por_carta):
        lista += [a, len(por_carta[a])]
        for b, r in sorted(por_carta[a].items()):
            lista += [b, r]
    return base64.b64encode(struct.pack(f"<{len(lista)}H", *lista)).decode("ascii")


def ler_equipamentos(cartas):
    """{equipamento: [os monstros em que ele serve]}. Um monstro novo aceita os da base dele; um equipamento novo tem a
    sua própria lista."""
    familia, numero, equipamentos = familias(cartas), numeros(cartas), {}
    for linha in csv.DictReader(open(TABELAS / "equips.csv", encoding="utf-8")):
        equipamentos.setdefault(int(linha["equip_id"]), []).extend(familia[int(linha["monster_id"])])
    do_disco = gerar.ler_cartas()
    for nova in cartas_novas.CARTAS:
        if nova.get("equipa"):
            servem = cartas_novas.equipados(do_disco, nova["equipa"][0])
            equipamentos[numero[nova["nome"]]] = sorted(numero[nome] for nome in servem)
    return equipamentos


def ler_bonus(cartas):
    """{equipamento: [ATK, DEF]} dos que não dão os 500 (ou 1000) do disco."""
    numero = numeros(cartas)
    return {numero[nova["nome"]]: nova["equipa"][1:] for nova in cartas_novas.CARTAS if nova.get("equipa")}


def ler_rituais(cartas):
    """{ritual: {tributos, resultado, de}}, os do disco e os novos. Um tributo é o número de uma carta ou {"tipo": n},
    qualquer monstro daquele tipo."""
    numero, tipo = numeros(cartas), [ingles for ingles, _ in TIPOS]
    receitas = {**cartas_novas.RITUAIS,
                **{nova["nome"]: nova["ritual"] for nova in cartas_novas.CARTAS if nova.get("ritual")}}
    return {numero[nome]: {"tributos": [numero[um] if isinstance(um, str) else {"tipo": tipo.index(um["type"])}
                                        for um in oferta], "resultado": numero[feito], "de": "both"}
            for nome, (oferta, feito) in receitas.items()}


def ler_originais():
    """Os decks e prêmios do disco, para quem quiser voltar a eles."""
    nome_do_conjunto = {"deck": "deck", "S/A POW": "pow", "B/C/D": "bcd", "S/A TEC": "tec"}
    originais = {}
    for linha in csv.DictReader(open(TABELAS / "drops.csv", encoding="utf-8")):
        conjunto = originais.setdefault(int(linha["duelist_id"]), {}).setdefault(nome_do_conjunto[linha["pool"]], [])
        conjunto += [int(linha["card_id"]), int(linha["weight"])]
    return originais


def rosto(ficha, numero):
    """O "face" de um personagem (src/pc/cards/disc_picture.h) com os números da página."""
    pronto = {"cores": [ficha.get("hue", 0), ficha.get("saturation", 100), ficha.get("light", 100)]}
    if "dialog" in ficha:
        return {"fala": int(ficha["dialog"], 16), **pronto}
    if "duelist" in ficha:
        return {"duelista": DUELISTAS.index(ficha["duelist"]), **pronto}
    return {"carta": numero[ficha["card"]], "corte": ficha.get("crop", [11, 0, 80]), **pronto}


def ler_adversarios(cartas):
    numero = numeros(cartas)
    numero.update({carta[11]: i + 1 for i, carta in enumerate(cartas) if len(carta) > 11})
    originais, nomes, nossos = ler_originais(), ler_nomes(), {**RIVAIS, **HISTORIA}

    def ler(mod, qual, nome):
        caminho = RAIZ / "mods" / mod / qual / f"{nome}.json"
        return json.loads(caminho.read_text(encoding="utf-8")) if caminho.is_file() else {}

    def conjunto(pesos, novas=None):
        """Os números das cartas e os pesos, com as cartas novas que outro mod põe por cima."""
        pesos = {nome: peso for nome, peso in pesos.items() if nome != "replace"}
        return [x for nome, peso in gerar.acrescentar(pesos, novas or {}).items() for x in (numero[nome], peso)]

    adversarios = []
    for fase, _, quem in FASES:
        for nome in quem:
            nosso = nossos.get(nome)
            mod = "grande-torneio" if nosso else "equilibrio"
            ficha = {"chave": f"grande-torneio:{nome}" if nosso else nome, "fase": fase, "nome": nomes.get(nome),
                     "forca": (nosso or JOGO.get(nome, {})).get("forca", 0)}
            if nosso:
                ficha["nome"] = nosso["nome"] if isinstance(nosso["nome"], str) else nosso["nome"]["pt"]
                ficha["copia"] = DUELISTAS.index(nosso["copia"])
                ficha["rosto"] = rosto(nosso["rosto"], numero)
            else:
                ficha["id"] = DUELISTAS.index(nome)
                ficha["original"] = originais[ficha["id"]]
            deck, premios = ler(mod, "decks", nome), ler(mod, "drops", nome)
            das_novas = {} if nosso else ler("cartas-novas", "drops", nome)
            if deck:
                ficha["deck"] = conjunto(deck, None if nosso else ler("cartas-novas", "decks", nome))
            for qual in ("pow", "bcd", "tec"):
                ficha[qual] = conjunto(premios[qual], das_novas.get(qual))
            adversarios.append(ficha)
    esperados, vieram = {*JOGO, *RIVAIS, *HISTORIA, VITRINE}, [nome for _, _, quem in FASES for nome in quem]
    if sorted(vieram) != sorted(esperados):
        sys.exit(f"FASES: falta ou sobra {sorted(esperados.symmetric_difference(vieram)) or 'alguém repetido'}")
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
        "cartas": cartas, "textos": ler_textos(), "fusoes": ler_fusoes(cartas),
        "equipamentos": ler_equipamentos(cartas), "bonusDosEquips": ler_bonus(cartas), "rituais": ler_rituais(cartas),
        "adversarios": ler_adversarios(cartas),
        # A regra dos prêmios, que a página segue ao refazê-los (js/contas.js).
        "premios": {"ate": gerar.ATE, "fimDoTorneio": gerar.ETAPAS.index("fim do torneio"),
                    "boas": [gerar.PESO.get(nome) for nome, _ in RARIDADES], "suprema": gerar.SUPREMA,
                    "simples": [gerar.SIMPLES.get(nome) for nome, _ in RARIDADES], "listas": gerar.LISTAS,
                    "soComSouA": [nome in gerar.SO_COM_S_OU_A for nome, _ in RARIDADES]}}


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
