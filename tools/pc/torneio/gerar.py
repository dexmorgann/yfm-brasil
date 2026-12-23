#!/usr/bin/env python3
"""Gera os mods do torneio de 18 e dos prêmios equilibrados, e confere tudo.

    python3 tools/pc/torneio/gerar.py              refaz os dois mods
    python3 tools/pc/torneio/gerar.py --conferir   só confere (o ctest usa)
    python3 tools/pc/torneio/gerar.py --relatorio  mostra as tabelas

Lê o que está em adversarios.py e as tabelas públicas do projeto
(notes/card-catalog.csv, notes/research/fusion-and-drop-tables), e escreve:

    mods/equilibrio/       decks e prêmios dos 39 adversários do jogo
    mods/grande-torneio/   os 9 rivais novos, com decks, prêmios e falas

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

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from adversarios import FAIXAS, JOGO, RARIDADE_FIXA, RARIDADE_MAGIA, RIVAIS, TORNEIO, VITRINE  # noqa: E402
import falas  # noqa: E402

TOTAL = 2048
MAGIAS = ("Magic", "Trap", "Ritual", "Equip")
FAIXA = [nome for nome, _ in FAIXAS]
ORDEM = {nome: i for i, nome in enumerate(FAIXA)}
MONSTROS_POR_DECK = 46
# Um deck de chefe é quase todo de cartas raras. Para nenhuma cair quase
# sempre, ele leva ao menos estas tantas cartas mais simples, com peso mínimo.
SIMPLES_POR_DECK = 30
MAIOR_PESO = 100    # cerca de duas cópias; com 154 já seriam sempre três
INCLINACAO = 3.0
PESO_RITUAL = 3      # a IA não faz rituais: o cartão está lá para ser prêmio
# Em quantas mãos de cinco um adversário tem uma fusão que vale a pena, e com
# quantas cartas a mais (e quantas cópias de cada) se chega lá. Se ele a faz,
# quem decide é o nível de dificuldade (src/pc/ai/levels.c).
COM_FUSAO = .40
MAX_PARCEIRAS = 8
COPIAS_PARCEIRA = 1.7

# Quanto pesa um prêmio (de 2048) antes de o conjunto ser acertado para a
# fração de raras do adversário, e o máximo que uma carta pode chegar a pesar.
PESO = {"super": 34, "ultra": 22, "lendaria": 14}
MAXIMO = {"comum": 170, "incomum": 130, "rara": 85, "super": 50, "ultra": 32, "lendaria": 21}
MINIMO = {"super": 12, "ultra": 9, "lendaria": 7}
# Quem é mais difícil dá as cartas boas com mais frequência: até tal força, a
# chance máxima de uma super rara ou melhor é multiplicada por isto.
GENEROSIDADE = [(1500, .6), (1950, .75), (2300, .88), (9999, 1.0)]
ASSINATURA = 1.4     # uma carta de assinatura cai mais no dono dela


def ler_cartas():
    cartas = {}
    for linha in csv.DictReader(open(RAIZ / "notes/card-catalog.csv", encoding="utf-8")):
        magia = linha["type"] in MAGIAS
        cartas[linha["name"]] = {
            "id": int(linha["id"]), "nome": linha["name"], "tipo": linha["type"], "magia": magia,
            "atk": 0 if magia else int(linha["attack"]), "def": 0 if magia else int(linha["defense"])}
    por_efeito = {carta: faixa for faixa, lista in RARIDADE_MAGIA.items() for carta in lista}
    for nome in list(por_efeito) + list(RARIDADE_FIXA):
        if nome not in cartas:
            sys.exit(f"adversarios.py: não existe a carta {nome!r}")
    for carta in cartas.values():
        if carta["nome"] in RARIDADE_FIXA:
            carta["raridade"] = RARIDADE_FIXA[carta["nome"]]
        elif carta["magia"]:
            carta["raridade"] = por_efeito.get(carta["nome"], "incomum")
        else:
            poder = max(carta["atk"], int(carta["def"] * .62))
            carta["raridade"] = [nome for nome, piso in FAIXAS if poder >= piso][-1]
    return cartas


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
    if carta["raridade"] == "lendaria":
        return 0
    tema = ficha["tipos"].get(carta["tipo"], 0)
    antes = original.get(carta["nome"], 0)
    if not tema and antes < 8:
        return 0
    perto = math.exp(-((carta["atk"] - centro(ficha)) / 700) ** 2)
    return tema * (.5 + perto) + (.45 if antes >= 8 else .2 if antes else 0)


def escolher_monstros(cartas, ficha, original, quantos):
    notas = {nome: afinidade(carta, ficha, original) for nome, carta in cartas.items() if nome not in ficha["ases"]}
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
        poder = max(carta["atk"], int(carta["def"] * .62))
        return ficha["tipos"].get(carta["tipo"], 0) * 400 + poder
    ordem = sorted((c for c in cartas.values() if not c["magia"] and not rara(c) and c["nome"] not in tem),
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
        for nome in fusoes:
            carta = cartas[nome]
            if nome in escolhidas or nome in ficha["ases"] or rara(carta) or carta["atk"] > ficha["teto"]:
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


def pesar_deck(cartas, ficha, monstros, parceiras=()):
    """Os pesos do deck: as magias levam a sua fração, os ases o peso deles, e
    os outros monstros o que falta, inclinados para os mais fortes ou os mais
    fracos até a melhor carta da mão ser a força da ficha. Se só o tema não
    chega lá, os ases aparecem mais, ou menos."""
    de_magia = round(TOTAL * ficha["fracao"])
    rituais = [n for n in ficha["magias"] if cartas[n]["tipo"] == "Ritual"]
    outras = {n: p for n, p in ficha["magias"].items() if n not in rituais}
    soma = sum(outras.values())
    magias = {n: PESO_RITUAL for n in rituais}
    magias.update({n: max(1, p * (de_magia - PESO_RITUAL * len(rituais)) / soma) for n, p in outras.items()})
    base = {n: ficha["tipos"].get(cartas[n]["tipo"], .4) for n in monstros if n not in parceiras}

    def com(inclinacao, vezes):
        ases = {n: max(1, min(max(p, MAIOR_PESO), p * vezes)) for n, p in ficha["ases"].items()}
        ases.update(parceiras)
        resto = TOTAL - sum(magias.values()) - sum(ases.values())
        pesos = {n: b * math.exp(inclinacao * (cartas[n]["atk"] - centro(ficha)) / 1000) for n, b in base.items()}
        soma = sum(pesos.values())
        # Ninguém some do deck por causa da inclinação, nem o toma.
        pesos = {n: max(2.0, w * resto / soma) for n, w in pesos.items()}
        return {**encher(pesos, resto, lambda n: MAIOR_PESO), **ases, **magias}

    def buscar(baixo, alto, deck):
        for _ in range(40):
            meio = (baixo + alto) / 2
            if melhor_da_mao(cartas, deck(meio)) < ficha["forca"]:
                baixo = meio
            else:
                alto = meio
        return deck((baixo + alto) / 2)
    if melhor_da_mao(cartas, com(INCLINACAO, 1)) < ficha["forca"]:
        return arredondar(buscar(1.0, 12.0, lambda x: com(INCLINACAO, x)))
    if melhor_da_mao(cartas, com(-INCLINACAO, 1)) > ficha["forca"]:
        return arredondar(buscar(0.0, 1.0, lambda x: com(-INCLINACAO, x)))
    return arredondar(buscar(-INCLINACAO, INCLINACAO, lambda x: com(x, 1)))


def montar_decks(cartas, fusoes, originais, fichas, completar):
    """Os decks de `fichas`; com `completar`, toda carta do jogo entra em ao
    menos um (as sem dono vão para quem combina mais com elas)."""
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
    decks = {nome: pesar_deck(cartas, ficha, listas[nome]) for nome, ficha in fichas.items()}
    for nome, ficha in fichas.items():
        parceiras = escolher_parceiras(cartas, fusoes, ficha, listas[nome], decks[nome])
        if parceiras:
            decks[nome] = pesar_deck(cartas, ficha, listas[nome], parceiras)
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


def montar_premio(cartas, ficha, deck, fracao_raras, ajuste):
    """Um conjunto de prêmios a partir do deck. `ajuste(carta)` diz quanto a
    carta interessa a este conjunto (0 a deixa de fora)."""
    grupo = {n: ajuste(cartas[n]) for n in deck}
    grupo = {n: v for n, v in grupo.items() if v > 0}
    raras = {n: PESO[cartas[n]["raridade"]] * v * (ASSINATURA if n in ficha["ases"] else 1)
             for n, v in grupo.items() if rara(cartas[n])}
    comuns = {n: v * {"comum": 1.0, "incomum": .95, "rara": .8}[cartas[n]["raridade"]]
              for n, v in grupo.items() if n not in raras}
    alvo = fracao_raras * TOTAL
    generoso = next(vezes for ate, vezes in GENEROSIDADE if ficha["forca"] < ate)
    for _ in range(40 if raras else 0):
        escala = alvo / sum(raras.values())
        raras = {n: min(MAXIMO[cartas[n]["raridade"]] * generoso, max(MINIMO[cartas[n]["raridade"]], w * escala))
                 for n, w in raras.items()}
    fixo = round(sum(raras.values()))
    comuns = encher(comuns, TOTAL - fixo, lambda n: MAXIMO[cartas[n]["raridade"]])
    return {**(arredondar(raras, fixo) if raras else {}), **arredondar(comuns, TOTAL - fixo)}


def montar_premios(cartas, ficha, deck, escala=1.0):
    fracao = ficha["raras"] * escala

    def pow_(carta):          # vitórias por força: monstros
        if carta["magia"]:
            return .12 if carta["tipo"] == "Equip" else 0
        return 1

    def bcd(carta):           # vitórias comuns: nada de ultra rara nem lendária
        if ORDEM[carta["raridade"]] >= ORDEM["ultra"]:
            return 0
        if carta["magia"]:
            return .5 if carta["raridade"] in ("comum", "incomum") else .3
        return 1

    def tec(carta):           # vitórias técnicas: magias, e um pouco dos monstros
        return 2.2 if carta["magia"] else .45
    return {"pow": montar_premio(cartas, ficha, deck, fracao, pow_),
            "bcd": montar_premio(cartas, ficha, deck, fracao * .35, bcd),
            "tec": montar_premio(cartas, ficha, deck, fracao * .9, tec)}


def igualar(cartas, fichas, decks, premios):
    """Os adversários de um mesmo degrau passam a valer o mesmo: o conjunto
    S/A POW de cada um desce até o valor do mais modesto."""
    for grupo in IGUAIS:
        alvo = min(valor(cartas, premios[n]["pow"]) for n in grupo)
        for nome in grupo:
            baixo, alto = .3, 1.0
            for _ in range(24):
                meio = (baixo + alto) / 2
                if valor(cartas, montar_premios(cartas, fichas[nome], decks[nome], meio)["pow"]) > alvo:
                    alto = meio
                else:
                    baixo = meio
            premios[nome] = montar_premios(cartas, fichas[nome], decks[nome], alto)


def vitrine(cartas, premios):
    """Os prêmios do Duel Master K: de tudo que é super rara para cima, com o
    mesmo peso para cada faixa, e um punhado de cartas úteis."""
    escolhidas = {n: PESO[c["raridade"]] for n, c in cartas.items() if rara(c)}
    uteis = {n: 1.0 for n, c in cartas.items() if c["raridade"] == "rara" and not c["magia"] and c["atk"] >= 1800}
    metade = TOTAL * .55
    soma = sum(escolhidas.values())
    raras = {n: max(5, w * metade / soma) for n, w in escolhidas.items()}
    sobra = TOTAL - sum(raras.values())
    uteis = {n: sobra / len(uteis) for n in uteis}
    tudo = arredondar({**raras, **uteis})
    comum = {n: 1.0 for n, c in cartas.items() if c["raridade"] in ("rara", "incomum") and c["atk"] >= 1400}
    return {"pow": tudo, "tec": dict(tudo), "bcd": arredondar(comum)}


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


def conferir(cartas, decks, premios):
    """Cada regra que o equilíbrio promete; devolve as que não valem."""
    erros = []
    for nome, deck in decks.items():
        if sum(deck.values()) != TOTAL or min(deck.values()) < 1:
            erros.append(f"{nome}: o deck soma {sum(deck.values())}")
        if len(deck) < 14:
            erros.append(f"{nome}: só {len(deck)} cartas no deck")
        caem = set().union(*(set(p) for p in premios[nome].values()))
        faltam = [c for c in deck if c not in caem]
        if faltam:
            erros.append(f"{nome}: joga com cartas que não dá: {', '.join(faltam[:5])}")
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
    faltam = [n for n in cartas if n not in do_jogo]
    if len(cartas) != 722 or faltam:
        erros.append(f"{len(faltam)} cartas não caem de ninguém do jogo: {', '.join(faltam[:8])}")
    # Nada de grind sem fim nem de carta boa em excesso.
    for nome, (chance, quem) in melhores_chances(premios).items():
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
    fichas = {**JOGO, **RIVAIS}
    for nome, deck in decks.items():
        real = melhor_da_mao(cartas, deck)
        if abs(real - fichas[nome]["forca"]) > 25:
            erros.append(f"{nome}: a melhor da mão é {real:.0f}, e a força pedida, {fichas[nome]['forca']}")
    # Adversários do mesmo degrau valem o mesmo: nenhum é o "melhor farm".
    for grupo in IGUAIS:
        valores = [valor(cartas, premios[n]["pow"]) for n in grupo]
        if max(valores) > min(valores) * 1.1:
            erros.append("prêmios desiguais: " + ", ".join(f"{n} {v:.1f}" for n, v in zip(grupo, valores)))
    return erros


# De quantas em quantas vitórias (S/A, um prêmio) uma carta cai no melhor lugar.
LIMITE_BATALHAS = {"comum": (10, 75), "incomum": (14, 80), "rara": (20, 90), "super": (38, 100), "ultra": (60, 130),
                   "lendaria": (90, 180)}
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
    return {n: pesos[n] for n in sorted(pesos, key=lambda n: cartas[n]["id"])}


def gravar(caminho, dado):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def arquivos(cartas, decks, premios):
    """O que os dois mods têm: {caminho: conteúdo}."""
    saida = {}
    for nome in list(JOGO) + [VITRINE]:
        tres = {p: {"replace": True, **por_id(cartas, w)} for p, w in premios[nome].items()}
        saida[f"mods/equilibrio/drops/{nome}.json"] = tres
        if nome in decks:
            saida[f"mods/equilibrio/decks/{nome}.json"] = {"replace": True, **por_id(cartas, decks[nome])}
    saida["mods/equilibrio/mod.json"] = {
        "id": "equilibrio", "name": "Prêmios equilibrados", "version": "1.0", "author": "recomp-br",
        "description": "As 722 cartas caem de algum adversário, cada um dá o que tem no deck, e a chance segue a "
                       "raridade (notes/torneio.md).",
        "enabled": True}
    saida["mods/grande-torneio/mod.json"] = {
        "id": "grande-torneio", "name": "Grande Torneio KaibaCorp", "version": "1.0", "author": "recomp-br",
        "description": "O torneio da KaibaCorp com 18 adversários em vez de 9; os novos também entram no Duelo Livre "
                       "(notes/torneio.md).",
        "enabled": True}
    for i, chave in enumerate(ordem_do_torneio()):
        if chave not in RIVAIS:
            continue
        ficha = RIVAIS[chave]
        saida[f"mods/grande-torneio/duelists/{chave}.json"] = {
            "copy": ficha["copia"], "name": ficha["nome"], "slot": 40 + i // 2,
            "campaign": {"before": ficha["antes"], **falas.FALAS[chave]}}
        saida[f"mods/grande-torneio/decks/{chave}.json"] = {"replace": True, **por_id(cartas, decks[chave])}
        saida[f"mods/grande-torneio/drops/{chave}.json"] = {
            p: {"replace": True, **por_id(cartas, w)} for p, w in premios[chave].items()}
    return saida


def relatorio(cartas, fusoes, decks, premios):
    fichas = {**JOGO, **RIVAIS}
    print("adversário            cartas  ATK médio  melhor da mão  raras S/A  valor POW/BCD/TEC  mãos com fusão")
    for nome in [n for n in JOGO if n not in TORNEIO][:8] + ordem_do_torneio() + \
            [n for n in JOGO if n not in TORNEIO][8:]:
        deck = decks[nome]
        tres = premios[nome]
        frac = sum(w for n, w in tres["pow"].items() if rara(cartas[n])) / TOTAL
        titulo = ("+ " + RIVAIS[nome]["nome"]) if nome in RIVAIS else nome
        print(f"{titulo:22}{len(deck):5}{forca_do_deck(cartas, deck):10.0f}{melhor_da_mao(cartas, deck):13.0f}"
              f"{frac:12.0%}   " + " ".join(f"{valor(cartas, tres[p]):5.1f}" for p in ("pow", "bcd", "tec")) +
              f"{maos_com_fusao(cartas, fusoes, deck, fichas[nome]):11.0%}  " + maiores_fusoes(
                  cartas, fusoes, deck, fichas[nome]))
    print("\nem quantas vitórias (S/A, 1 prêmio) cada carta sai no melhor lugar:")
    grupos = {}
    for nome, (chance, quem) in melhores_chances({n: p for n, p in premios.items() if n != VITRINE}).items():
        grupos.setdefault(cartas[nome]["raridade"], []).append((1 / chance, nome, quem))
    for faixa in FAIXA:
        lista = sorted(grupos[faixa])
        meio = lista[len(lista) // 2][0]
        print(f"  {faixa:9}{len(lista):4} cartas: de {lista[0][0]:.0f} a {lista[-1][0]:.0f}, mediana {meio:.0f}")
        if faixa == "lendaria":
            for vezes, nome, quem in lista:
                print(f"      1 em {vezes:3.0f}  {nome} ({quem})")
    fontes = {}
    for nome, tres in premios.items():
        if nome != VITRINE:
            for carta in set().union(*tres.values()):
                fontes[carta] = fontes.get(carta, 0) + 1
    contagem = sorted(fontes.values())
    print(f"\nadversários por carta: mínimo {contagem[0]}, mediana {contagem[len(contagem) // 2]}, "
          f"máximo {contagem[-1]}; cartas com um só: {sum(v == 1 for v in contagem)}")


def main():
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--conferir", action="store_true")
    opcoes.add_argument("--relatorio", action="store_true")
    opcoes = opcoes.parse_args()
    cartas = ler_cartas()
    for nome, ficha in {**JOGO, **RIVAIS}.items():
        for carta in list(ficha["ases"]) + list(ficha["magias"]):
            if carta not in cartas:
                sys.exit(f"adversarios.py: {nome} tem uma carta que não existe: {carta!r}")
            if cartas[carta]["magia"] != (carta in ficha["magias"]):
                sys.exit(f"adversarios.py: {nome}: {carta!r} está na lista errada")
    originais = ler_decks_originais()
    fusoes = ler_fusoes(cartas)
    decks = montar_decks(cartas, fusoes, originais, JOGO, completar=True)
    decks.update(montar_decks(cartas, fusoes, originais, RIVAIS, completar=False))
    fichas = {**JOGO, **RIVAIS}
    premios = {nome: montar_premios(cartas, fichas[nome], deck) for nome, deck in decks.items()}
    igualar(cartas, fichas, decks, premios)
    premios[VITRINE] = vitrine(cartas, premios)
    erros = conferir(cartas, decks, premios) + falas.conferir()
    if opcoes.relatorio:
        relatorio(cartas, fusoes, decks, premios)
    saida = {caminho: json.dumps(dado, ensure_ascii=False, indent=1) + "\n"
             for caminho, dado in arquivos(cartas, decks, premios).items()}
    if opcoes.conferir:
        for caminho, texto in saida.items():
            arquivo = RAIZ / caminho
            if not arquivo.is_file() or arquivo.read_text(encoding="utf-8") != texto:
                erros.append(f"{caminho} não é o que gerar.py escreve; rode-o de novo")
    for erro in erros:
        print("erro:", erro, file=sys.stderr)
    if not opcoes.conferir and not opcoes.relatorio and not erros:
        for pasta in ("mods/equilibrio/decks", "mods/equilibrio/drops", "mods/grande-torneio/decks",
                      "mods/grande-torneio/drops", "mods/grande-torneio/duelists"):
            shutil.rmtree(RAIZ / pasta, ignore_errors=True)
        for caminho, texto in saida.items():
            (RAIZ / caminho).parent.mkdir(parents=True, exist_ok=True)
            (RAIZ / caminho).write_text(texto, encoding="utf-8")
        print(f"{len(saida)} arquivos escritos; {len(cartas)} cartas, todas com quem as dê")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
