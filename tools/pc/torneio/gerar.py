#!/usr/bin/env python3
"""Gera os mods desta edição (adversários, história, prêmios, cartas novas e
decks iniciais) e confere tudo.

    python3 tools/pc/torneio/gerar.py              refaz os quatro mods
    python3 tools/pc/torneio/gerar.py --conferir   só confere (o ctest usa)
    python3 tools/pc/torneio/gerar.py --relatorio  mostra as tabelas

Lê o que está em adversarios.py, falas.py, cenas.py (com roteiro.txt),
cartas_novas.py e iniciais.py e as tabelas públicas do projeto
(notes/card-catalog.csv, notes/research/fusion-and-drop-tables), e escreve:

    mods/equilibrio/       decks e prêmios dos 39 adversários do jogo
    mods/grande-torneio/   os personagens novos, com decks, prêmios, falas e cenas
    mods/cartas-novas/     as cartas novas, e quem do disco as tem
    mods/decks-iniciais/   os temas dos decks de quem começa
    notes/                 as tabelas dos guias (guia.py)

As regras conferidas estão em `conferir`; notes/torneio.md explica os números.
"""
import argparse
import bisect
import csv
import json
import math
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from adversarios import (EXODIA, FAIXAS, HISTORIA, JOGO, NOVAS_NO_JOGO, RARIDADE_FIXA, RARIDADE_MAGIA,  # noqa: E402
                         RIVAIS, TORNEIO, VITRINE)
import cartas_novas  # noqa: E402
import cenas  # noqa: E402
import falas  # noqa: E402
import guia  # noqa: E402
import iniciais  # noqa: E402

FICHAS = {**JOGO, **RIVAIS, **HISTORIA}

TOTAL = 2048
MAGIAS = cartas_novas.MAGIAS
FAIXA = [nome for nome, _ in FAIXAS]
ORDEM = {nome: i for i, nome in enumerate(FAIXA)}
MONSTROS_POR_DECK = 46
# Um deck de chefe é quase todo de cartas raras. Para nenhuma cair quase
# sempre, ele leva ao menos estas tantas cartas mais simples, com peso mínimo.
SIMPLES_POR_DECK = 30
MAIOR_PESO = 100    # cerca de duas cópias; com 154 já seriam sempre três
INCLINACAO = 3.0
PESO_RITUAL = 3      # o de quem não tem os tributos: o cartão está lá para ser prêmio ("faz" nas fichas, para quem tem)
# Em quantas mãos de cinco um adversário tem uma fusão que vale a pena, e com
# quantas cartas a mais (e quantas cópias de cada) se chega lá. Se ele a faz,
# quem decide é o nível de dificuldade (src/pc/ai/levels.c).
COM_FUSAO = .40
MAX_PARCEIRAS = 8
COPIAS_PARCEIRA = 1.7

# Quanto pesa (de 2048) uma carta boa numa vitória S/A POW. Depende da raridade
# dela e da etapa do jogo em que está o adversário: quanto mais fraco ele é,
# mais difícil é ganhar as melhores cartas dele. 1 é o menor peso que existe:
# uma vez em 2048 vitórias com uma carta por vitória, e em 410 com cinco.
ETAPAS = ("começo", "torneio", "fim do torneio", "magos", "grão-magos", "labirinto", "últimos")
ATE = (1000, 1530, 1760, 2100, 2300, 2600)      # a força em que cada etapa acaba
PESO = {
    "rara": (8, 10, 14, 26, 30, 32, 32),
    "super": (2, 3, 4, 10, 14, 20, 24),
    "ultra": (1, 1, 2, 5, 8, 13, 18),
    "lendaria": (1, 1, 1, 4, 6, 10, 14)}
SUPREMA = 3400      # dali para cima (Meteor B. Dragon, Gate Guardian...) uma lendária pesa a metade
# Quanto disso vale em cada lista de prêmios, para monstros, para magias (com
# armadilhas e rituais) e para equipamentos: magias e equipamentos também caem
# nas vitórias por força, com metade da chance que têm nas técnicas.
LISTAS = {"pow": (1, .6, .4), "tec": (.6, 1.2, .8), "bcd": (.35, .25, .2)}
SO_COM_S_OU_A = ("ultra", "lendaria")   # estas não caem com nota B, C ou D
SIMPLES = {"comum": (1, 170), "incomum": (.95, 130)}    # dividem o que sobra: a parte e o máximo de cada uma
NOVA_SIMPLES = 48   # uma carta nova comum ou incomum, nos prêmios de quem é do disco


def ler_cartas():
    cartas = {}
    for linha in csv.DictReader(open(RAIZ / "notes/card-catalog.csv", encoding="utf-8")):
        magia = linha["type"] in MAGIAS
        cartas[linha["name"]] = {
            "id": int(linha["id"]), "nome": linha["name"], "tipo": linha["type"], "magia": magia,
            "atributo": linha["attribute"], "nivel": int(linha["level"] or 0),
            "atk": 0 if magia else int(linha["attack"]), "def": 0 if magia else int(linha["defense"])}
    por_efeito = {carta: faixa for faixa, lista in RARIDADE_MAGIA.items() for carta in lista}
    for nome in list(por_efeito) + list(RARIDADE_FIXA):
        if nome not in cartas:
            sys.exit(f"adversarios.py: não existe a carta {nome!r}")
    for carta in cartas.values():
        if carta["nome"] in RARIDADE_FIXA:
            carta["raridade"] = RARIDADE_FIXA[carta["nome"]]
        elif carta["magia"]:
            carta["raridade"] = por_efeito.get(carta["nome"], "rara" if carta["tipo"] == "Equip" else "incomum")
        else:
            carta["raridade"] = raridade_pela_forca(carta)
    return cartas


def poder(carta):
    return max(carta["atk"], int(carta["def"] * .62))


def raridade_pela_forca(carta):
    return [nome for nome, piso in FAIXAS if poder(carta) >= piso][-1]


def com_novas(cartas):
    """As 722 do disco e, com os números seguintes, as de cartas_novas.py."""
    todas = dict(cartas)
    for i, nova in enumerate(cartas_novas.CARTAS):
        carta = {"id": 723 + i, "nome": nova["nome"], "tipo": nova["tipo"], "magia": not cartas_novas.monstro(nova),
                 "nova": True, "atk": nova["atk"], "def": nova["defesa"]}
        todas[nova["nome"]] = {**carta, "raridade": nova.get("raridade") or raridade_pela_forca(carta)}
    return todas


def herdar_fusoes(fusoes):
    """Uma carta nova funde como a sua carta base, e mais as de
    cartas_novas.FUSOES."""
    todas = {carta: dict(com) for carta, com in fusoes.items()}
    familias = {}
    for nova in filter(cartas_novas.monstro, cartas_novas.CARTAS):
        familias.setdefault(nova["base"], []).append(nova["nome"])
    for a, com in fusoes.items():
        for b, resultado in com.items():
            for x in [a] + familias.get(a, []):
                for y in [b] + familias.get(b, []):
                    todas.setdefault(x, {})[y] = resultado
    for a, b, resultado in cartas_novas.FUSOES:
        todas.setdefault(a, {})[b] = resultado
        todas.setdefault(b, {})[a] = resultado
    return todas


def ler_decks_originais():
    decks = {}
    caminho = RAIZ / "notes/research/fusion-and-drop-tables/drops.csv"
    for linha in csv.DictReader(open(caminho, encoding="utf-8")):
        if linha["pool"] == "deck":
            decks.setdefault(linha["duelist"], {})[linha["card"]] = int(linha["weight"])
    return decks


def ler_fusoes(cartas):
    """{carta: {parceira: resultado}}, pelos nomes, nas duas ordens."""
    nomes = {carta["id"]: nome for nome, carta in cartas.items()}
    fusoes = {}
    caminho = RAIZ / "notes/research/fusion-and-drop-tables/fusions.csv"
    for linha in csv.DictReader(open(caminho, encoding="utf-8")):
        a, b, r = (nomes[int(linha[k])] for k in ("material_a_id", "material_b_id", "result_id"))
        if not cartas[a]["magia"] and not cartas[b]["magia"]:
            fusoes.setdefault(a, {})[b] = r
            fusoes.setdefault(b, {})[a] = r
    return fusoes


def rara(carta):
    return ORDEM[carta["raridade"]] >= ORDEM["super"]


def arredondar(pesos, total=TOTAL, minimo=1):
    """Pesos inteiros, na mesma proporção, que somam `total`."""
    assert total >= minimo * len(pesos) > 0, (total, len(pesos))
    soma = sum(pesos.values())
    exatos = {k: max(minimo, v * total / soma) for k, v in pesos.items()}
    soma = sum(exatos.values())
    exatos = {k: v * total / soma for k, v in exatos.items()}
    inteiros = {k: max(minimo, int(v)) for k, v in exatos.items()}
    resto = total - sum(inteiros.values())
    ordem = sorted(exatos, key=lambda k: (-(exatos[k] - int(exatos[k])), k))
    i = 0
    while resto:
        k = ordem[i % len(ordem)]
        if resto > 0:
            inteiros[k] += 1
            resto -= 1
        elif inteiros[k] > minimo:
            inteiros[k] -= 1
            resto += 1
        i += 1
    return inteiros


# --- decks -------------------------------------------------------------------

def centro(ficha):
    """Perto de que ATK ficam os monstros comuns de um deck com essa força."""
    return max(250, ficha["forca"] * .96 - 240)


def janela(ficha):
    """O menor e o maior ATK dos monstros comuns do deck."""
    meio = centro(ficha)
    piso = 0 if meio < 700 else meio * (.42 if meio < 1500 else .58 if meio < 2000 else .66)
    return piso, ficha["teto"]


def afinidade(carta, ficha, original):
    piso, teto = janela(ficha)
    if carta["magia"] or carta["atk"] > teto or max(carta["atk"], carta["def"] * .5) < piso:
        return 0
    if carta["raridade"] == "lendaria" or carta["nome"] in EXODIA:
        return 0
    tema = ficha["tipos"].get(carta["tipo"], 0)
    antes = original.get(carta["nome"], 0)
    if not tema and antes < 8:
        return 0
    perto = math.exp(-((carta["atk"] - centro(ficha)) / 700) ** 2)
    return tema * (.5 + perto) + (.45 if antes >= 8 else .2 if antes else 0)


def escolher_monstros(cartas, ficha, original, quantos):
    notas = {nome: afinidade(carta, ficha, original) for nome, carta in cartas.items()
             if nome not in ficha["ases"] and not carta.get("nova")}
    ordem = sorted((n for n in notas if notas[n] > 0), key=lambda n: (-notas[n], cartas[n]["id"]))
    return ordem[:max(0, quantos - len(ficha["ases"]))]


def completar_simples(cartas, ficha, monstros):
    """Cartas mais fracas que combinam com o adversário, até haver
    SIMPLES_POR_DECK no deck (contando as magias simples dele)."""
    tem = set(monstros) | set(ficha["ases"]) | set(ficha["magias"])
    falta = SIMPLES_POR_DECK - sum(not rara(cartas[n]) for n in tem)
    if falta <= 0:
        return []

    def nota(carta):
        return ficha["tipos"].get(carta["tipo"], 0) * 400 + poder(carta)
    ordem = sorted((c for c in cartas.values()
                    if not c["magia"] and not rara(c) and c["nome"] not in tem and not c.get("nova")),
                   key=lambda c: (-nota(c), c["id"]))
    return [c["nome"] for c in ordem[:falta]]


def maos_com_fusao(cartas, fusoes, deck, ficha):
    """Em que fração das mãos de cinco há duas cartas que fundem num monstro
    mais forte do que qualquer outro da mão (e que a força do adversário
    permite: `maior_fusao`)."""
    pares = pares_de_fusao(cartas, fusoes, copias(deck), ficha)
    return 1 - math.exp(-sum(pares.values()))


def maior_fusao(ficha):
    return ficha["forca"] + 1000


def pares_de_fusao(cartas, fusoes, numero, ficha, so=None):
    """Quanto cada par contribui: a chance de as duas virem na mesma mão e de
    nenhuma das outras três ser melhor que o resultado. `so` limita a conta
    aos pares de uma carta."""
    degraus = {}
    for nome, n in numero.items():
        degraus[cartas[nome]["atk"]] = degraus.get(cartas[nome]["atk"], 0) + n / 40
    ordem, soma, abaixo = sorted(degraus), 0, []
    for atk in ordem:
        abaixo.append(soma)
        soma += degraus[atk]

    def nenhuma_melhor(atk):
        i = bisect.bisect_left(ordem, atk)
        return (abaixo[i] if i < len(ordem) else 1) ** 3
    pares = {}
    for a in ([so] if so else numero):
        for b, r in fusoes.get(a, {}).items():
            if b not in numero or (not so and a >= b):
                continue
            atk = cartas[r]["atk"]
            if atk <= max(cartas[a]["atk"], cartas[b]["atk"]) or atk > maior_fusao(ficha):
                continue
            pares[a, b] = numero[a] * numero[b] * (5 * 4) / (40 * 39) * nenhuma_melhor(atk)
    return pares


def escolher_parceiras(cartas, fusoes, ficha, monstros, deck):
    """Cartas simples que fundem bem com o que o adversário já tem, até que
    COM_FUSAO das mãos dele tenham uma fusão que valha a pena. São elas que
    dão ao deck a sua fusão de assinatura."""
    numero, escolhidas = copias(deck), {}
    while len(escolhidas) < MAX_PARCEIRAS:
        if 1 - math.exp(-sum(pares_de_fusao(cartas, fusoes, numero, ficha).values())) >= COM_FUSAO:
            break
        melhor, quanto = None, .004
        for nome in ficha.get("parceiras", fusoes):
            carta = cartas[nome]
            if nome in escolhidas or nome in ficha["ases"] or rara(carta) or carta["atk"] > ficha["teto"] or \
                    carta.get("nova"):
                continue
            com = {**numero, nome: COPIAS_PARCEIRA}
            ganho = sum(pares_de_fusao(cartas, fusoes, com, ficha, nome).values())
            ganho *= 1 + .4 * min(1, ficha["tipos"].get(carta["tipo"], 0))
            if ganho > quanto or (ganho == quanto and melhor and nome < melhor):
                melhor, quanto = nome, ganho
        if not melhor:
            break
        escolhidas[melhor] = COPIAS_PARCEIRA * TOTAL / 40
        numero[melhor] = COPIAS_PARCEIRA
    return escolhidas


def pesar_deck(cartas, ficha, monstros, parceiras=(), novas=None):
    """Os pesos do deck: as magias levam a sua fração, os ases o peso deles, e
    os outros monstros o que falta, inclinados para os mais fortes ou os mais
    fracos até a melhor carta da mão ser a força da ficha. Se só o tema não
    chega lá, os ases aparecem mais, ou menos. `novas` são as cartas novas que
    entram por cima deste deck (NOVAS_NO_JOGO): contam na força, e não saem
    daqui, que são de outro mod."""
    de_magia = round(TOTAL * ficha["fracao"])
    rituais = [n for n in ficha["magias"] if cartas[n]["tipo"] == "Ritual"]
    outras = {n: p for n, p in ficha["magias"].items() if n not in rituais}
    soma = sum(outras.values())
    magias = {n: PESO_RITUAL for n in rituais}
    magias.update({n: max(1, p * (de_magia - PESO_RITUAL * len(rituais)) / soma) for n, p in outras.items()})
    # Os rituais que ele faz de verdade: entram no lugar de monstros, e não
    # das outras magias dele.
    magias.update(ficha.get("faz", {}))
    base = {n: ficha["tipos"].get(cartas[n]["tipo"], .4) for n in monstros if n not in parceiras}

    fixas = ficha.get("fixas", ())

    def com(inclinacao, vezes):
        ases = {n: p if n in fixas else max(1, min(max(p, MAIOR_PESO), p * vezes)) for n, p in ficha["ases"].items()}
        ases.update(parceiras)
        resto = TOTAL - sum(magias.values()) - sum(ases.values())
        pesos = {n: b * math.exp(inclinacao * (cartas[n]["atk"] - centro(ficha)) / 1000) for n, b in base.items()}
        soma = sum(pesos.values())
        # Ninguém some do deck por causa da inclinação, nem o toma.
        pesos = {n: max(2.0, w * resto / soma) for n, w in pesos.items()}
        return {**encher(pesos, resto, lambda n: MAIOR_PESO), **ases, **magias}

    novas = novas or {}

    def forca(deck):
        sobra = (TOTAL - sum(novas.values())) / TOTAL
        return melhor_da_mao(cartas, {**{n: w * sobra for n, w in deck.items()}, **novas})

    def buscar(baixo, alto, deck):
        for _ in range(40):
            meio = (baixo + alto) / 2
            if forca(deck(meio)) < ficha["forca"]:
                baixo = meio
            else:
                alto = meio
        return deck((baixo + alto) / 2)
    if forca(com(INCLINACAO, 1)) < ficha["forca"]:
        return arredondar(buscar(1.0, 12.0, lambda x: com(INCLINACAO, x)))
    if forca(com(-INCLINACAO, 1)) > ficha["forca"]:
        return arredondar(buscar(0.0, 1.0, lambda x: com(-INCLINACAO, x)))
    return arredondar(buscar(-INCLINACAO, INCLINACAO, lambda x: com(x, 1)))


def montar_decks(cartas, fusoes, originais, fichas, completar, novas=None):
    """Os decks de `fichas`; com `completar`, toda carta do jogo entra em ao
    menos um (as sem dono vão para quem combina mais com elas). `novas` são as
    que cada um recebe por cima (pesar_deck)."""
    novas = novas or {}
    todas = com_novas(cartas) if novas else cartas
    listas = {nome: escolher_monstros(cartas, ficha, originais.get(nome, {}), MONSTROS_POR_DECK)
              for nome, ficha in fichas.items()}
    if completar:
        donos = {}
        for nome, ficha in fichas.items():
            for carta in list(ficha["ases"]) + listas[nome] + list(ficha["magias"]):
                donos.setdefault(carta, []).append(nome)
        soltas = [c for c in cartas.values() if c["nome"] not in donos]
        for carta in sorted(soltas, key=lambda c: (-c["atk"], c["id"])):
            if carta["magia"]:
                sys.exit(f"adversarios.py: a magia {carta['nome']!r} não está no deck de ninguém")

            def combina(nome):
                ficha = fichas[nome]
                piso, teto = janela(ficha)
                fora = max(0, carta["atk"] - teto, piso - carta["atk"]) / 100
                tema = ficha["tipos"].get(carta["tipo"], 0)
                antes = originais.get(nome, {}).get(carta["nome"], 0)
                cheio = max(0, len(listas[nome]) + len(ficha["ases"]) - MONSTROS_POR_DECK) * .16
                return tema * 2 + (.6 if antes else 0) - fora - cheio - abs(carta["atk"] - centro(ficha)) / 1500
            melhor = max((n for n in fichas if n != "Heishin"), key=lambda n: (combina(n), n))
            listas[melhor].append(carta["nome"])
    for nome, ficha in fichas.items():
        listas[nome] += completar_simples(cartas, ficha, listas[nome])
    decks = {nome: pesar_deck(todas, ficha, listas[nome], novas=novas.get(nome)) for nome, ficha in fichas.items()}
    for nome, ficha in fichas.items():
        parceiras = escolher_parceiras(cartas, fusoes, ficha, listas[nome], decks[nome])
        if parceiras:
            decks[nome] = pesar_deck(todas, ficha, listas[nome], parceiras, novas.get(nome))
    return decks


def maiores_fusoes(cartas, fusoes, deck, ficha):
    """As fusões que mais aparecem na mão, para o relatório."""
    soma = {}
    for (a, b), quanto in pares_de_fusao(cartas, fusoes, copias(deck), ficha).items():
        soma[fusoes[a][b]] = soma.get(fusoes[a][b], 0) + quanto
    melhores = sorted(soma, key=lambda n: -soma[n])[:2]
    return ", ".join(f"{n} ({cartas[n]['atk']})" for n in melhores)


# --- prêmios -----------------------------------------------------------------

def encher(pesos, total, maximo):
    """Os pesos levados a somar `total`, na proporção em que estão, sem que
    nenhum passe do seu máximo: o que sobra de um vai para os outros."""
    preso = {}
    while True:
        livre = {n: w for n, w in pesos.items() if n not in preso}
        resta = total - sum(preso.values())
        if not livre:
            # Todos no máximo e ainda sobra: divide por igual.
            return {n: w * total / sum(preso.values()) for n, w in preso.items()}
        soma = sum(livre.values())
        novos = {n: maximo(n) for n, w in livre.items() if w * resta / soma > maximo(n)}
        if not novos:
            return {**preso, **{n: w * resta / soma for n, w in livre.items()}}
        preso.update(novos)


def etapa(nome):
    """A etapa do jogo em que está um adversário, 0 a 6. Do torneio ninguém
    passa da terceira, por mais forte que seja: o Kaiba dali tem o Dragão
    Branco muito antes da hora de o jogador ter o dele."""
    pela_forca = bisect.bisect_right(ATE, FICHAS[nome]["forca"])
    return min(pela_forca, ETAPAS.index("fim do torneio")) if nome in TORNEIO or nome in RIVAIS else pela_forca


def parte(carta, lista):
    return LISTAS[lista][2 if carta["tipo"] == "Equip" else 1 if carta["magia"] else 0]


def peso_da_boa(carta, onde, lista):
    """O peso de uma carta de rara para cima numa das três listas de quem
    está na etapa `onde`; 0 a deixa de fora."""
    if lista == "bcd" and carta["raridade"] in SO_COM_S_OU_A:
        return 0
    peso = PESO[carta["raridade"]][onde] * parte(carta, lista)
    return max(1, int((peso / 2 if poder(carta) >= SUPREMA else peso) + .5))


def montar_premio(cartas, onde, deck, lista):
    """Uma das três listas de prêmios de quem joga com `deck`: as boas com o
    peso da etapa, e as simples com o que sobra. Os últimos adversários quase
    não têm simples: ali são as raras que completam a lista."""
    boas = {n: peso_da_boa(cartas[n], onde, lista) for n in deck if cartas[n]["raridade"] in PESO}
    boas = {n: w for n, w in boas.items() if w}
    simples = {n: SIMPLES[cartas[n]["raridade"]][0] * parte(cartas[n], lista) for n in deck
               if cartas[n]["raridade"] in SIMPLES}
    maximo = lambda n: SIMPLES[cartas[n]["raridade"]][1]
    resto = TOTAL - sum(boas.values())
    if resto < len(simples):
        sys.exit(f"gerar.py: as cartas boas de um deck da etapa {ETAPAS[onde]!r} somam {TOTAL - resto} na lista "
                 f"{lista}: baixe PESO ou tire cartas do deck")
    cabe = sum(maximo(n) for n in simples)
    if resto > cabe:
        raras = {n: w for n, w in boas.items() if cartas[n]["raridade"] == "rara"}
        return {**boas, **arredondar(raras, sum(raras.values()) + resto - cabe), **{n: maximo(n) for n in simples}}
    return {**boas, **arredondar(encher(simples, resto, maximo), resto)}


def montar_premios(cartas, onde, deck):
    return {lista: montar_premio(cartas, onde, deck, lista) for lista in LISTAS}


def na_vitrine(carta):
    return max(1, int(peso_da_boa(carta, -1, "pow") * .4 + .5))


def vitrine(cartas):
    """Os prêmios do Duel Master K, que só aparece com o jogo zerado: tudo que
    é super raro para cima, cada carta mais difícil do que nos últimos
    adversários, e um punhado de cartas úteis."""
    raras = {n: na_vitrine(c) for n, c in cartas.items() if rara(c)}
    uteis = {n: 1.0 for n, c in cartas.items() if c["raridade"] == "rara" and not c["magia"] and c["atk"] >= 1800}
    tudo = {**raras, **arredondar(uteis, TOTAL - sum(raras.values()))}
    comum = {n: 1.0 for n, c in cartas.items() if c["raridade"] in ("rara", "incomum") and c["atk"] >= 1400}
    return {"pow": tudo, "tec": dict(tudo), "bcd": arredondar(comum)}


def montar():
    """Tudo o que sai das fichas: as cartas, as fusões e, de cada adversário, o
    deck e os prêmios, só com as cartas do disco (`decks`, `premios`) e como
    ficam no jogo, com as novas (`finais`, `premios_finais`)."""
    j = SimpleNamespace(do_disco=ler_cartas(), originais=ler_decks_originais())
    j.cartas = com_novas(j.do_disco)
    for nome, ficha in FICHAS.items():
        for carta in list(ficha["ases"]) + list(ficha["magias"]):
            if carta not in (j.do_disco if nome in JOGO else j.cartas):
                sys.exit(f"adversarios.py: {nome} tem uma carta que não existe: {carta!r}")
            if j.cartas[carta]["magia"] != (carta in ficha["magias"]):
                sys.exit(f"adversarios.py: {nome}: {carta!r} está na lista errada")
    fusoes_do_disco = ler_fusoes(j.do_disco)
    j.fusoes = herdar_fusoes(fusoes_do_disco)
    j.decks = montar_decks(j.do_disco, fusoes_do_disco, j.originais, JOGO, completar=True, novas=NOVAS_NO_JOGO)
    for fichas in (RIVAIS, HISTORIA):
        j.decks.update(montar_decks(j.cartas, j.fusoes, j.originais, fichas, completar=False))
    j.premios = {nome: montar_premios(j.cartas, etapa(nome), deck) for nome, deck in j.decks.items()}
    j.premios[VITRINE] = vitrine(j.do_disco)
    j.das_novas = premios_das_novas(j.cartas)
    j.finais = {nome: acrescentar(deck, NOVAS_NO_JOGO.get(nome, {})) for nome, deck in j.decks.items()}
    j.premios_finais = {nome: {qual: acrescentar(premio, j.das_novas.get(nome, {}).get(qual, {}))
                               for qual, premio in tres.items()} for nome, tres in j.premios.items()}
    return j


# --- conferência -------------------------------------------------------------

def forca_do_deck(cartas, deck):
    peso = sum(w for n, w in deck.items() if not cartas[n]["magia"])
    return sum(w * cartas[n]["atk"] for n, w in deck.items() if not cartas[n]["magia"]) / peso


def copias(deck):
    """Quantas cópias de cada carta há, em média, num deck de 40 tirado desses
    pesos: o jogo não dá mais de três da mesma."""
    soma = sum(deck.values())
    return encher({n: w * 40 / soma for n, w in deck.items()}, 40, lambda n: 3)


def melhor_da_mao(cartas, deck, quantas=5):
    """O ATK esperado do monstro mais forte de uma mão de `quantas`: é o que a
    IA põe em campo, e a medida de dificuldade que o jogador sente."""
    degraus = {}
    for nome, numero in copias(deck).items():
        degraus[cartas[nome]["atk"]] = degraus.get(cartas[nome]["atk"], 0) + numero / 40
    soma = antes = acumulado = 0
    for atk in sorted(degraus):
        acumulado += degraus[atk]
        soma += atk * (acumulado ** quantas - antes ** quantas)
        antes = acumulado
    return soma


IGUAIS = (["Ocean Mage", "Forest Mage", "Mountain Mage", "Desert Mage", "Meadow Mage"],
          ["High Mage Secmeton", "High Mage Anubisius", "High Mage Atenza", "High Mage Martis", "High Mage Kepura"])


def acrescentar(pesos, novas):
    """`pesos` como o jogo o deixa quando um mod só acrescenta cartas: elas
    com o peso que têm, e as outras com o que sobra (tables.c, apply)."""
    resto = TOTAL - sum(novas.values())
    soma = sum(w for n, w in pesos.items() if n not in novas)
    partes = {n: w * resto for n, w in pesos.items() if n not in novas}
    saida = {n: parte // soma for n, parte in partes.items()}
    for n in sorted(partes, key=lambda n: -(partes[n] % soma))[:resto - sum(saida.values())]:
        saida[n] += 1
    return {**{n: w for n, w in saida.items() if w}, **novas}


def premios_das_novas(cartas):
    """O que cada adversário do disco passa a dar: as cartas novas do deck
    dele, pela mesma regra das outras."""
    saida = {}
    for nome, novas in NOVAS_NO_JOGO.items():
        pesos = {lista: {n: peso_da_boa(cartas[n], etapa(nome), lista) if cartas[n]["raridade"] in PESO else NOVA_SIMPLES
                         for n in novas} for lista in LISTAS}
        saida[nome] = {lista: {n: w for n, w in tem.items() if w} for lista, tem in pesos.items()}
    todas = {n: na_vitrine(carta) for n, carta in cartas.items() if carta.get("nova") and rara(carta)}
    saida[VITRINE] = {"pow": todas, "tec": dict(todas)}
    return saida


def conferir(cartas, decks, premios, com_as_novas):
    """Cada regra que o equilíbrio promete; devolve as que não valem."""
    erros = []
    for nome, deck in decks.items():
        if sum(deck.values()) != TOTAL or min(deck.values()) < 1:
            erros.append(f"{nome}: o deck soma {sum(deck.values())}")
        if len(deck) < 14:
            erros.append(f"{nome}: só {len(deck)} cartas no deck")
        # Por força e por técnica, com S ou A, cai tudo o que está no deck.
        for lista in ("pow", "tec"):
            faltam = [c for c in deck if c not in premios[nome][lista]]
            if faltam:
                erros.append(f"{nome} {lista}: joga com cartas que não dá: {', '.join(faltam[:5])}")
        caem = set().union(*(set(p) for p in premios[nome].values()))
        sobram = [c for c in caem if c not in deck]
        if sobram:
            erros.append(f"{nome}: dá cartas que não tem no deck: {', '.join(sobram[:5])}")
    for nome, tres in premios.items():
        for qual, premio in tres.items():
            if sum(premio.values()) != TOTAL or min(premio.values()) < 1:
                erros.append(f"{nome} {qual}: soma {sum(premio.values())}")
    # Todas as 722, mesmo com o mod dos rivais desligado e sem o Duel Master K.
    do_jogo = set()
    for nome in decks:
        if nome in JOGO:
            for premio in premios[nome].values():
                do_jogo |= set(premio)
    faltam = [n for n, carta in cartas.items() if n not in do_jogo and not carta.get("nova")]
    if sum(not carta.get("nova") for carta in cartas.values()) != 722 or faltam:
        erros.append(f"{len(faltam)} cartas não caem de ninguém do jogo: {', '.join(faltam[:8])}")
    # Uma carta de 2000 para cima nunca é mais fácil com alguém de uma etapa
    # anterior (um ponto de folga: as cartas novas tiram um pouco das outras).
    for lista in LISTAS:
        por_etapa = {}
        for nome in decks:
            for carta, peso in premios[nome][lista].items():
                if rara(cartas[carta]):
                    por_etapa.setdefault(carta, {}).setdefault(etapa(nome), []).append((peso, nome))
        for carta, etapas in por_etapa.items():
            ordem = sorted(etapas)
            for cedo, tarde in zip(ordem, ordem[1:]):
                facil, dificil = max(etapas[cedo]), min(etapas[tarde])
                if facil[0] > dificil[0] + 1:
                    erros.append(f"{carta} {lista}: {facil[1]} a dá mais ({facil[0]}) do que {dificil[1]} "
                                 f"({dificil[0]}), que vem depois")
    # Nada de grind sem fim nem de carta boa em excesso.
    for nome, (chance, quem) in melhores_chances(premios).items():
        if cartas[nome].get("nova") and not com_as_novas:
            continue
        faixa = cartas[nome]["raridade"]
        um_em = 1 / chance
        if um_em > LIMITE_BATALHAS[faixa][1]:
            erros.append(f"{nome} ({faixa}): 1 em {um_em:.0f} no melhor lugar ({quem})")
        if um_em < LIMITE_BATALHAS[faixa][0]:
            erros.append(f"{nome} ({faixa}): cai fácil demais, 1 em {um_em:.0f} ({quem})")
    # A dificuldade do torneio só sobe, e em degraus pequenos.
    ordem = ordem_do_torneio()
    forcas = [melhor_da_mao(cartas, decks[n]) for n in ordem]
    for antes, depois, a, b in zip(ordem, ordem[1:], forcas, forcas[1:]):
        if not 35 <= b - a <= 110:
            erros.append(f"torneio: de {antes} ({a:.0f}) para {depois} ({b:.0f})")
    for nome, deck in decks.items():
        # Os decks são acertados com as cartas novas; sem elas fica um pouco para lá ou para cá.
        real = melhor_da_mao(cartas, deck)
        if abs(real - FICHAS[nome]["forca"]) > (25 if com_as_novas else 50):
            erros.append(f"{nome}: a melhor da mão é {real:.0f}, e a força pedida, {FICHAS[nome]['forca']}")
    # Adversários do mesmo degrau valem o mesmo: nenhum é o "melhor farm".
    for grupo in IGUAIS:
        valores = [valor(cartas, premios[n]["pow"]) for n in grupo]
        if max(valores) > min(valores) * 1.3:
            erros.append("prêmios desiguais: " + ", ".join(f"{n} {v:.1f}" for n, v in zip(grupo, valores)))
    return erros


# De quantas em quantas vitórias (S/A, um prêmio) uma carta cai no melhor lugar.
LIMITE_BATALHAS = {"comum": (10, 75), "incomum": (14, 80), "rara": (25, 260), "super": (65, 230), "ultra": (90, 300),
                   "lendaria": (115, 300)}
VALOR = {"comum": 1, "incomum": 2, "rara": 5, "super": 14, "ultra": 32, "lendaria": 70}


def valor(cartas, premio):
    return sum(w * VALOR[cartas[n]["raridade"]] for n, w in premio.items()) / TOTAL


def melhores_chances(premios):
    melhores = {}
    for quem, tres in premios.items():
        for premio in tres.values():
            for carta, peso in premio.items():
                chance = peso / TOTAL
                if chance > melhores.get(carta, (0, ""))[0]:
                    melhores[carta] = (chance, quem)
    return melhores


def ordem_do_torneio():
    rival = {ficha["antes"]: chave for chave, ficha in RIVAIS.items()}
    return [n for dono in TORNEIO for n in (rival[dono], dono)]


# --- escrita -----------------------------------------------------------------

def por_id(cartas, pesos):
    """Um deck ou um prêmio como vai para o arquivo: na ordem dos números, cada carta como o jogo a acha."""
    return {cartas_novas.referencia(n): pesos[n] for n in sorted(pesos, key=lambda n: cartas[n]["id"])}


def gravar(caminho, dado):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def duelista(chave, ficha, slot):
    """O duelists/<chave>.json de quem não é do disco."""
    saida = {"copy": ficha["copia"], "name": ficha["nome"], "slot": slot, "face": ficha["rosto"]}
    if "libera" in ficha:
        quem = ficha["libera"]["beat"]          # os do disco têm nome; os nossos, só "mod:chave" o jogo acha
        saida["unlock"] = {**ficha["libera"], "beat": quem if quem in JOGO else f"grande-torneio:{quem}"}
    return saida


def arquivos(cartas, decks, premios, das_novas):
    """O que os mods têm: {caminho: conteúdo}."""
    saida = {}
    for nome in list(JOGO) + [VITRINE]:
        tres = {p: {"replace": True, **por_id(cartas, w)} for p, w in premios[nome].items()}
        saida[f"mods/equilibrio/drops/{nome}.json"] = tres
        if nome in decks:
            saida[f"mods/equilibrio/decks/{nome}.json"] = {"replace": True, **por_id(cartas, decks[nome])}
    saida["mods/equilibrio/mod.json"] = {
        "id": "equilibrio", "name": "Prêmios equilibrados", "version": cartas_novas.VERSAO, "author": "recomp-br",
        "description": "As 722 cartas caem de algum adversário, cada um dá o que tem no deck, e a chance segue a "
                       "raridade.",
        "enabled": True}
    saida["mods/grande-torneio/mod.json"] = {
        "id": "grande-torneio", "name": "Grande Torneio e História", "version": cartas_novas.VERSAO, "author": "recomp-br",
        "description": f"O torneio da KaibaCorp com 18 adversários em vez de 9, e cenas e personagens novos na "
                       f"história: ao todo, {len(RIVAIS) + len(HISTORIA)} duelistas a mais, que também entram no "
                       "Duelo Livre.",
        "enabled": True, "after": ["cartas-novas"], "settings": [cenas.OPCAO]}
    rivais = [chave for chave in ordem_do_torneio() if chave in RIVAIS]
    for i, chave in enumerate(rivais + list(HISTORIA)):
        ficha = FICHAS[chave]
        entrada = saida[f"mods/grande-torneio/duelists/{chave}.json"] = duelista(chave, ficha, 40 + i)
        if chave in RIVAIS:
            entrada["campaign"] = {"before": ficha["antes"], "flag": f"0x{cenas.RIVAL_VENCIDO + i:X}",
                                   **falas.FALAS[chave]}
        saida[f"mods/grande-torneio/decks/{chave}.json"] = {"replace": True, **por_id(cartas, decks[chave])}
        saida[f"mods/grande-torneio/drops/{chave}.json"] = {
            p: {"replace": True, **por_id(cartas, w)} for p, w in premios[chave].items()}
    saida["mods/cartas-novas/mod.json"] = cartas_novas.mod({n: c for n, c in cartas.items() if not c.get("nova")})
    for nome, novas in NOVAS_NO_JOGO.items():
        saida[f"mods/cartas-novas/decks/{nome}.json"] = por_id(cartas, novas)
    for nome, tres in das_novas.items():
        saida[f"mods/cartas-novas/drops/{nome}.json"] = {p: por_id(cartas, w) for p, w in tres.items() if w}
    saida["mods/decks-iniciais/mod.json"] = iniciais.mod(cartas, lambda pesos: por_id(cartas, pesos))
    saida["mods/grande-torneio/story/scenes.json"] = cenas.cenas_json()
    for idioma in ("pt", "en"):
        saida[f"mods/grande-torneio/story/text-{idioma}.txt"] = cenas.texto(idioma)
    return saida


def relatorio(cartas, fusoes, decks, premios):
    print("adversário            cartas  ATK médio  melhor da mão  raras S/A  valor POW/BCD/TEC  mãos com fusão")
    for nome in [n for n in JOGO if n not in TORNEIO][:8] + ordem_do_torneio() + \
            [n for n in JOGO if n not in TORNEIO][8:] + list(HISTORIA):
        deck = decks[nome]
        tres = premios[nome]
        frac = sum(w for n, w in tres["pow"].items() if rara(cartas[n])) / TOTAL
        titulo = nome if nome in JOGO else "+ " + (FICHAS[nome]["nome"] if isinstance(FICHAS[nome]["nome"], str) else
                                                   FICHAS[nome]["nome"]["pt"])
        print(f"{titulo:22}{len(deck):5}{forca_do_deck(cartas, deck):10.0f}{melhor_da_mao(cartas, deck):13.0f}"
              f"{frac:12.0%}   " + " ".join(f"{valor(cartas, tres[p]):5.1f}" for p in ("pow", "bcd", "tec")) +
              f"{maos_com_fusao(cartas, fusoes, deck, FICHAS[nome]):11.0%}  " + maiores_fusoes(
                  cartas, fusoes, deck, FICHAS[nome]))
    print("\nem quantas vitórias (S/A, 1 prêmio) cada carta sai no melhor lugar:")
    grupos = {}
    for nome, (chance, quem) in melhores_chances({n: p for n, p in premios.items() if n != VITRINE}).items():
        grupos.setdefault(cartas[nome]["raridade"], []).append((1 / chance, nome, quem))
    for faixa in FAIXA:
        lista = sorted(grupos[faixa])
        meio = lista[len(lista) // 2][0]
        print(f"  {faixa:9}{len(lista):4} cartas: de {lista[0][0]:.0f} a {lista[-1][0]:.0f}, mediana {meio:.0f}")
        if faixa == "lendaria":
            for vezes, nome, _ in lista:
                donos = sorted((-tres["pow"][nome], quem) for quem, tres in premios.items()
                               if quem != VITRINE and nome in tres["pow"])
                print(f"      {nome} (S/A POW): " + ", ".join(f"{quem} {TOTAL / -peso:.0f}" for peso, quem in donos))
    fontes = {}
    for nome, tres in premios.items():
        if nome != VITRINE:
            for carta in set().union(*tres.values()):
                fontes[carta] = fontes.get(carta, 0) + 1
    contagem = sorted(fontes.values())
    print("\ncartas novas (raridade, 1 em quantas vitórias no melhor lugar, com quem):")
    chances = melhores_chances({n: p for n, p in premios.items() if n != VITRINE})
    for nome in [n for n, carta in cartas.items() if carta.get("nova")]:
        donos = [n for n, tres in premios.items() if n != VITRINE and any(nome in premio for premio in tres.values())]
        print(f"  {nome:26}{cartas[nome]['raridade']:9}{1 / chances[nome][0]:4.0f}  {', '.join(donos)}")
    print(f"\nadversários por carta: mínimo {contagem[0]}, mediana {contagem[len(contagem) // 2]}, "
          f"máximo {contagem[-1]}; cartas com um só: {sum(v == 1 for v in contagem)}")


def main():
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--conferir", action="store_true")
    opcoes.add_argument("--relatorio", action="store_true")
    opcoes = opcoes.parse_args()
    j = montar()
    cartas, finais, premios_finais = j.cartas, j.finais, j.premios_finais
    erros = cartas_novas.conferir(j.do_disco) + falas.conferir() + cenas.conferir()
    # Só com as 722 (o mod das cartas novas desligado) as regras já valem, e
    # com elas também: é este o jogo que sai da caixa.
    do_jogo = {nome: deck for nome, deck in j.decks.items() if nome not in HISTORIA}
    erros += conferir(cartas, do_jogo, {nome: j.premios[nome] for nome in list(do_jogo) + [VITRINE]}, False)
    erros += [f"com as cartas novas: {erro}" for erro in conferir(cartas, finais, premios_finais, True)]
    ninguem = [n for n, carta in cartas.items() if carta.get("nova") and
               sum(any(n in premio for premio in tres.values()) for nome, tres in premios_finais.items()
                   if nome != VITRINE) < 2]
    if ninguem:
        erros.append(f"cartas novas com menos de dois donos: {', '.join(ninguem)}")
    dos_temas, base, medidas = iniciais.conferir(RAIZ, cartas, j.fusoes)
    erros += dos_temas
    if opcoes.relatorio:
        relatorio(cartas, j.fusoes, finais, premios_finais)
        iniciais.relatorio(base, medidas)
    saida = {caminho: dado if isinstance(dado, str) else json.dumps(dado, ensure_ascii=False, indent=1) + "\n"
             for caminho, dado in arquivos(cartas, j.decks, j.premios, j.das_novas).items()}
    saida.update(guia.escrever(RAIZ, guia.tabelas(
        cartas, premios_finais, (base, medidas),
        [(nome, melhor_da_mao(cartas, finais[nome]), maos_com_fusao(cartas, j.fusoes, finais[nome], FICHAS[nome]))
         for nome in ordem_do_torneio()], etapa,
        {qual: dict(zip(ETAPAS, (TOTAL / peso for peso in pesos))) for qual, pesos in PESO.items()})))
    if opcoes.conferir:
        for caminho, texto in saida.items():
            arquivo = RAIZ / caminho
            if not arquivo.is_file() or arquivo.read_text(encoding="utf-8") != texto:
                erros.append(f"{caminho} não é o que gerar.py escreve; rode-o de novo")
    for erro in erros:
        print("erro:", erro, file=sys.stderr)
    if not opcoes.conferir and not opcoes.relatorio and not erros:
        for pasta in ("mods/equilibrio/decks", "mods/equilibrio/drops", "mods/grande-torneio/decks",
                      "mods/grande-torneio/drops", "mods/grande-torneio/duelists", "mods/cartas-novas/decks",
                      "mods/cartas-novas/drops"):
            shutil.rmtree(RAIZ / pasta, ignore_errors=True)
        for caminho, texto in saida.items():
            (RAIZ / caminho).parent.mkdir(parents=True, exist_ok=True)
            (RAIZ / caminho).write_text(texto, encoding="utf-8")
        print(f"{len(saida)} arquivos escritos; {len(cartas)} cartas, todas com quem as dê; "
              f"{len(FICHAS)} adversários; {len(cenas.CENAS)} cenas")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
