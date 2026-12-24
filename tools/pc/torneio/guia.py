"""As tabelas dos guias de notes/, feitas com os números que vão para os mods.

Num guia, o que está entre `<!-- tabela: nome -->` e `<!-- fim da tabela -->` é
escrito daqui; o resto é de quem escreve o guia. `gerar.py` refaz as tabelas
junto com os mods, e `gerar.py --conferir` diz quando alguma ficou velha.
"""
import re

from adversarios import FAIXAS, HISTORIA, JOGO, RIVAIS, VITRINE
import cartas_novas
import iniciais

GUIAS = ("notes/mais-cartas.md", "notes/rituais.md", "notes/decks-iniciais.md", "notes/torneio.md")
MARCA = re.compile(r"(<!-- tabela: ([a-z-]+) -->\n).*?(<!-- fim da tabela -->)", re.S)
RARIDADES = {**{nome: nome for nome, _ in FAIXAS}, "lendaria": "lendária"}
BOAS = ("rara", "super", "ultra", "lendaria")
DONOS = 4               # quantos adversários uma linha diz, dos que mais dão a carta
CINCO = 5               # o máximo de cartas por vitória
FUSAO_A_BATER = 2800    # o Twin-headed Thunder Dragon: dois monstros comuns e um dragão qualquer
# Quem está em cada etapa dos prêmios (gerar.py, ETAPAS), como se diz a quem joga.
QUEM_NA_ETAPA = ("até Rex Raptor", "de Téa a Espa Roba", "de Shadi a Kaiba",
                 "da volta ao Egito aos cinco magos, Odion, Noah e Mai (Batalha)",
                 "os cinco Sumos Magos, Rafael, Marik, Dartz, Kisara, Rei dos Ladrões, Mahad e Joey (Batalha)",
                 "do Labyrinth Mage aos Guardiões, Yami Yugi, Aknadin e Kaiba (Batalha)",
                 "de Heishin 2nd a Nitemare, e o primeiro Heishin")


def tabela(titulos, linhas):
    """Uma tabela em Markdown; um título com ">" na frente alinha a coluna à direita."""
    return "\n".join("| " + " | ".join(linha) + " |" for linha in (
        [titulo.lstrip(">") for titulo in titulos], ["--:" if titulo.startswith(">") else "---" for titulo in titulos],
        *linhas)) + "\n"


def nome_de(quem):
    if quem in JOGO:
        return quem
    nome = {**RIVAIS, **HISTORIA}[quem]["nome"]
    return nome if isinstance(nome, str) else nome["pt"]


def um_em(premio, carta):
    return sum(premio.values()) / premio[carta]


def quem_da(premios, carta, lista="pow", quantos=DONOS):
    """Quem mais dá uma carta, e de quantas em quantas vitórias."""
    donos = sorted((um_em(tres[lista], carta), nome_de(quem)) for quem, tres in premios.items()
                   if quem != VITRINE and carta in tres[lista])
    texto = " · ".join(f"{quem} {vezes:.0f}" for vezes, quem in donos[:quantos])
    return texto + (f" · e mais {len(donos) - quantos}" if len(donos) > quantos else "")


def forca(carta):
    return f"{carta['atk']}/{carta['def']}"


def do_que_pede(oferta):
    """Os monstros de um ritual: "Mask of Darkness + 2 Demônios"."""
    vezes = {}
    for um in oferta:
        chave = um if isinstance(um, str) else cartas_novas.TIPOS[um["type"]]
        vezes[chave] = vezes.get(chave, 0) + 1
    nomes = [um for um in oferta if isinstance(um, str)]
    return " + ".join((f"{n}x " if n > 1 else "") + chave if chave in nomes else f"{n} {chave}{'s' if n > 1 else ''}"
                      for chave, n in vezes.items())


def rituais_do_disco(cartas, premios):
    """Os 24, do mais forte para o mais fraco, separados pelo que o guia diz deles: os que rendem mais do que uma fusão, os
    pequenos que o Ritual Weapon faz crescer, os que pedem três monstros raros e os que perdem para a fusão."""
    arma = next(nova for nova in cartas_novas.CARTAS if nova["nome"] == "Ritual Weapon")
    servem = cartas_novas.equipados({nome: uma for nome, uma in cartas.items() if not uma.get("nova")}, arma["equipa"][0])
    grupos = {"fortes": [], "pequenos": [], "raros": [], "fracos": []}
    for nome, (oferta, feito) in sorted(cartas_novas.RITUAIS.items(), key=lambda um: -cartas[um[1][1]]["atk"]):
        inicio = [nome, do_que_pede(oferta), f"{feito} {forca(cartas[feito])}"]
        if feito in servem:
            com = {"atk": cartas[feito]["atk"] + arma["equipa"][1], "def": cartas[feito]["def"] + arma["equipa"][2]}
            grupos["pequenos"].append([*inicio, f"**{forca(com)}**", quem_da(premios, nome, quantos=2)])
        elif all(cartas[um]["raridade"] in ("ultra", "lendaria") for um in oferta):
            grupos["raros"].append(inicio)
        elif cartas[feito]["atk"] >= FUSAO_A_BATER:
            dificil = max(oferta, key=lambda um: min(um_em(tres["pow"], um) for quem, tres in premios.items()
                                                     if quem != VITRINE and um in tres["pow"]))
            grupos["fortes"].append([*inicio, quem_da(premios, nome, quantos=2),
                                     f"{dificil}: {quem_da(premios, dificil, quantos=2)}"])
        else:
            grupos["fracos"].append(inicio)
    return grupos


def tabelas(cartas, premios, temas, torneio, etapa, chances):
    """Todas, por nome. `cartas` e `premios` são os do jogo pronto; `temas`, (a medida do disco, a de cada tema);
    `torneio`, [(quem, força, chance de fusão)]; `etapa` diz a de um adversário; `chances`, de quantas em quantas vitórias
    cai uma carta de cada raridade em cada etapa."""
    novas = {nova["nome"]: nova for nova in cartas_novas.CARTAS}
    monstros = [nome for nome, nova in novas.items() if cartas_novas.monstro(nova)]
    dos_temas = {nome: [tema["nome"] for tema in iniciais.TEMAS if nome == tema["nova"] or nome in tema["mais_novas"]]
                 for nome in monstros}
    de_ritual = {nova["ritual"][1] for nova in novas.values() if nova.get("ritual")}
    do_disco = rituais_do_disco(cartas, premios)
    base, medidas = temas

    def linha(nome, *meio):
        return [nome, *meio, RARIDADES[cartas[nome]["raridade"]], quem_da(premios, nome)]

    saida = {
        "novas-dos-decks": tabela(
            ("Carta", "Tipo", ">ATK/DEF", "Decks iniciais", "Raridade", "Quem dá"),
            [linha(nome, cartas_novas.TIPOS[cartas[nome]["tipo"]], forca(cartas[nome]), ", ".join(dos_temas[nome]))
             for nome in monstros if dos_temas[nome]]),
        "novas-de-assinatura": tabela(
            ("Carta", "Tipo", ">ATK/DEF", "Raridade", "Quem dá"),
            [linha(nome, cartas_novas.TIPOS[cartas[nome]["tipo"]], forca(cartas[nome]))
             for nome in monstros if not dos_temas[nome] and nome not in de_ritual]),
        "equipamentos-novos": tabela(
            ("Carta", "O que faz", "Raridade", "Quem dá"),
            [linha(nome, nova["pt"]) for nome, nova in novas.items() if nova["tipo"] == "Equip"]),
        "magias-novas": tabela(
            ("Carta", "Tipo", "O que faz", "Raridade", "Quem dá"),
            [linha(nome, cartas_novas.TIPOS[nova["tipo"]], nova["pt"]) for nome, nova in novas.items()
             if nova["tipo"] in ("Magic", "Trap")]),
        "rituais-novos": tabela(
            ("Carta ritual", "O que oferecer", "Quem vem", "Quem dá a carta ritual"),
            [[nome, do_que_pede(nova["ritual"][0]), f"{nova['ritual'][1]} {forca(cartas[nova['ritual'][1]])}",
              quem_da(premios, nome)] for nome, nova in novas.items() if nova.get("ritual")]),
        "rituais-fortes": tabela(
            ("Carta ritual", "O que oferecer", "Quem vem", "Quem dá a carta ritual", "A peça mais difícil"),
            do_disco["fortes"]),
        "rituais-pequenos": tabela(
            ("Carta ritual", "O que oferecer", "Quem vem", "Com o Ritual Weapon", "Quem dá a carta ritual"),
            do_disco["pequenos"]),
        "rituais-raros": tabela(("Carta ritual", "O que oferecer", "Quem vem"), do_disco["raros"]),
        "rituais-fracos": tabela(("Carta ritual", "O que oferecer", "Quem vem"), do_disco["fracos"]),
        "figuras": tabela(
            ("Carta", "Figura e modelo 3D de", "Funde como"),
            [[nome, nova["figura"]["card"], nova["base"]] for nome, nova in novas.items() if cartas_novas.monstro(nova)]),
        "temas": tabela(
            ("Tema", "De que é feito", "A carta dele", "As mais fracas", ">Melhor carta da mão", ">Com fusões"),
            [[f"**{tema['nome']}**", tema["resumo"], tema["nova"], ", ".join(tema["mais_novas"]),
              f"{medidas[tema['nome']]['sozinha']:.0f}", f"{medidas[tema['nome']]['fundida']:.0f}"]
             for tema in iniciais.TEMAS] +
            [["*no disco*", "*um só conjunto*", "", "", f"*{base['sozinha']:.0f}*", f"*{base['fundida']:.0f}*"]]),
        "torneio": tabela(
            (">#", "Adversário", ">Força", ">Mão com fusão") * 2,
            [[celula for n in (i, i + len(torneio) // 2) for celula in (
                str(n + 1), f"**{nome_de(torneio[n][0])}**" if torneio[n][0] in RIVAIS else nome_de(torneio[n][0]),
                f"{torneio[n][1]:.0f}", f"{torneio[n][2]:.0%}")] for i in range(len(torneio) // 2)]),
        "chances": tabela(
            ("Etapa", "Quem", *(">" + RARIDADES[qual] for qual in BOAS)),
            [[qual, quem, *(f"{vezes[qual]:.0f} ({1 / (1 - (1 - 1 / vezes[qual]) ** CINCO):.0f})"
                            for vezes in (chances[raridade] for raridade in BOAS))]
             for qual, quem in zip(chances["rara"], QUEM_NA_ETAPA)]),
        "lendarias": tabela(
            ("Carta", "Nos últimos", "Antes deles", "No torneio"), lendarias(cartas, premios, etapa)),
    }
    return saida


def lendarias(cartas, premios, etapa):
    """Onde está cada carta lendária, por parte do jogo: "146: Seto 3rd, Nitemare"."""
    ultimos = [quem for quem in premios if quem != VITRINE and etapa(quem) == len(QUEM_NA_ETAPA) - 1]
    linhas = []
    for nome in sorted((n for n, uma in cartas.items() if uma["raridade"] == "lendaria"),
                       key=lambda n: (cartas[n]["magia"], cartas[n]["atk"], n)):
        partes = ({}, {}, {})
        for quem, tres in premios.items():
            if quem != VITRINE and nome in tres["pow"]:
                parte = 0 if quem in ultimos else 1 if etapa(quem) > 2 else 2
                partes[parte].setdefault(round(um_em(tres["pow"], nome)), []).append(quem)
        linhas.append([nome] + [" · ".join(
            f"{vezes}: " + ("todos" if sorted(donos) == sorted(ultimos) else ", ".join(map(nome_de, donos)))
            for vezes, donos in sorted(parte.items())) for parte in partes])
    return linhas


def escrever(raiz, prontas):
    """Os guias com as tabelas de agora: {caminho: texto}."""
    saida, usadas = {}, set()
    for caminho in GUIAS:
        texto = (raiz / caminho).read_text(encoding="utf-8")
        usadas |= {nome for _, nome, _ in MARCA.findall(texto)}
        saida[caminho] = MARCA.sub(lambda m: m[1] + prontas[m[2]] + m[3], texto)
    assert usadas == set(prontas), f"tabelas sem guia, ou o contrário: {usadas ^ set(prontas)}"
    return saida
