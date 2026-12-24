"""As cartas novas que fazem alguma coisa (cartas_novas.py), jogadas no duelo de verdade.

Cada prova de jogar.py daqui começa duelos contra o Simon Muran com os dois decks escritos carta a carta, joga pelos botões
como uma pessoa e confere o que o programa guarda do campo, da mão e dos pontos de vida:

- rituais: os três novos e um do disco nascem com os monstros da mão, do campo ou dos dois, gastam só o que a carta pede, e
  sem o que ela pede não acontece nada além de gastar a carta; quem nasce já ataca no mesmo turno;
- equipamentos: cada um soma o que diz em quem ele serve, e não entra em quem não serve;
- magias: o Hammer Shot destrói só o monstro mais forte do adversário, e o Enemy Controller vira esse monstro para a defesa;
- armadilhas: o Magic Cylinder tira de quem ataca o ATK do próprio monstro, e o Draining Shield o dá a quem se defende; nos
  dois o atacante continua em campo;
- cacador: o Buster Blader e o Dark Paladin ganham 500 por Dragão à mostra do adversário, e por mais nenhum; o Dark
  Paladin, ao chegar, destrói só o mais forte dos Dragões dele;
- dele: o Nitemare com estas cartas na mão, no nível padrão e na Minha Dificuldade: faz o ritual com os tributos da mão e
  ataca no mesmo turno, destrói o monstro que não vence mesmo sem nenhum em campo, vira para a defesa o que assim consegue
  derrubar, deixa a armadilha esperando, e põe na defesa o monstro de 3000 que não tem como vencer;
- efeitos: um duelo só contra o Nitemare em que o ritual, as duas magias, o Dark Paladin e um equipamento novos acontecem
  uma vez cada. É o que cabe num celular virtual, onde as outras provas daqui levariam horas."""
import csv
import struct
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(RAIZ / "tools/pc/torneio")]

import cartas_novas                          # noqa: E402
import gerar                                 # noqa: E402
import yfm_control                           # noqa: E402

SIMON, NITEMARE = 1, 38
MINHA_DIFICULDADE = 13                       # src/pc/cards/ai_levels.h
CARTAS = gerar.com_novas(gerar.ler_cartas())
NOMES = {carta["id"]: nome for nome, carta in CARTAS.items()}
with open(RAIZ / "notes/card-catalog.csv", encoding="utf-8") as catalogo:
    ESTRELAS = {linha["name"]: (linha["guardian_star_1"], linha["guardian_star_2"]) for linha in csv.DictReader(catalogo)}
ESTRELAS |= {nova["nome"]: ESTRELAS[nova["base"]] for nova in cartas_novas.CARTAS}
VIRADA, DEFESA, SEGUNDA_ESTRELA = 0x1000, 0x0800, 0x0200     # as marcas da carta em campo (src/game/duel_card_layout.h)
FRACA = "Mystical Elf"                       # 800/2000: para completar os decks
PARADO = ["Forest"] * 40                     # um adversário que não ataca ninguém
# Cada estrela vence a seguinte, em duas rodas; quem vence soma 500 (notes/gameplay-tables.md).
RODAS = (("Sun", "Moon", "Venus", "Mercury"), ("Mars", "Jupiter", "Saturn", "Uranus", "Pluto", "Neptune"))


class Mesa:
    """Um duelo com os dois decks escolhidos, e o que há nele pelo nome."""

    def __init__(self, g, minhas, dele, completar=FRACA, contra=SIMON):
        """`minhas` e `dele` vêm nesta ordem; o resto dos dois decks é a carta de `completar`."""
        self.g, meu = g, [CARTAS[nome]["id"] for nome in minhas]
        completa = CARTAS[completar]["id"]
        do_outro = [CARTAS[nome]["id"] for nome in dele] + [completa] * (40 - len(dele))

        def distribuir(g):
            g.arrange_deck(0, meu)
            onde = g.address("gDuel_aDeckCardRecords") + 6 * 40
            registros = [g.peek(onde + 6 * i, 6) for i in range(40)]
            g.poke(onde, b"".join(struct.pack("<h", carta) + r[2:] for carta, r in zip(do_outro, registros)))
        g.goto("duel", opponent=contra, deck=(meu + [completa] * 40)[:40])
        g.duel_ready(before_deal=distribuir)

    def lado(self, quem, onde):
        return [carta and NOMES[carta["id"]] for carta in self.g.duel()[quem][onde]]

    def mao(self):
        return self.lado(0, "hand")

    def campo(self, quem=0):
        return self.lado(quem, "monsters")

    def vida(self, quem):
        return self.g.duel()[quem]["lp"]

    def jogar(self, nome, mostrar=False):
        """Um monstro vai para o primeiro lugar livre; uma mágica ou um ritual com `mostrar` falso já faz o que faz."""
        self.g.play_card(self.mao().index(nome), face_up=mostrar)
        self.g.step(60)

    def passar(self):
        self.g.end_turn()
        self.g.step(60)                      # o cursor da mão volta ao começo quando ela sobe

    def viver(self, quanto):
        """Os pontos de vida dos dois."""
        for quem in range(2):
            self.g.poke(self.g.address("gDuel_aSideStates") + yfm_control.SIDE_SIZE * quem + 0x12, struct.pack("<HH", quanto, quanto))

    def registro(self, quem, lugar):
        """O endereço do registro de um monstro em campo."""
        return self.g.address("gDuel_aCardRecords") + (15 * quem + yfm_control.MONSTER_RECORDS[lugar]) * yfm_control.RECORD_SIZE

    def soma(self, quem, lugar):
        """O que os equipamentos somam ao ATK e à DEF (stat_modifier e defense_modifier, src/game/duel_card.h)."""
        dos_dois, da_def = struct.unpack("<h6xh", self.g.peek(self.registro(quem, lugar) + 0x12, 10))
        return dos_dois, dos_dois + da_def

    def estrela(self, quem, lugar):
        carta = self.g.duel()[quem]["monsters"][lugar]
        return ESTRELAS[NOMES[carta["id"]]][bool(carta["flags"] & SEGUNDA_ESTRELA)]

    def marcas(self, quem, lugar, tirar=0, por=0):
        """Mostra ou vira uma carta em campo, como se um ataque a tivesse mostrado."""
        onde = self.registro(quem, lugar) + 0x16
        antes = struct.unpack("<H", self.g.peek(onde, 2))[0]
        self.g.poke(onde, struct.pack("<H", antes & ~tirar | por))


def confere(erros, o_que, veio, esperado):
    if veio != esperado:
        erros.append(f"{o_que}: veio {veio}, e não {esperado}")


def so(*nomes):
    """Um campo com estes monstros, na ordem, e mais nada."""
    return [*nomes, *[None] * (5 - len(nomes))]


def ritual(erros, g, carta, tributos, resultado, no_campo=()):
    """O ritual com os tributos na mão, ou os de `no_campo` em campo."""
    mesa = Mesa(g, [*no_campo, carta, *[t for t in tributos if t not in no_campo]], PARADO)
    for nome in no_campo:
        mesa.jogar(nome)
        mesa.passar()
    mesa.jogar(carta)
    confere(erros, f"{carta} com {', '.join(no_campo) or 'nada'} em campo", [m for m in mesa.campo() if m], [resultado])
    sobraram = [nome for nome in mesa.mao() if nome in (carta, *tributos)]
    confere(erros, f"o que ficou na mão depois de {carta}", sobraram, [])


def rituais(abrir, pasta):
    """Os rituais: com os monstros da mão, do campo e dos dois; e sem eles."""
    erros, do_soldado = [], ["Beaver Warrior", "Gaia the Fierce Knight", "Kuriboh"]
    with abrir(pasta) as g:
        g.menu()
        for carta, tributos, resultado in (
                ("Curse of the Masked Beast", ["Mask of Darkness", "Feral Imp", "Newdoria"], "The Masked Beast"),
                ("Shinato's Ark", ["Shining Angel", "Winged Kuriboh", "Hoshiningen"], "Shinato, King of a Higher Plane"),
                ("Contract with the Dark Master", ["Spirit Reaper", "Feral Imp"], "Dark Master - Zorc"),
                ("Black Luster Ritual", do_soldado, "Black Luster Soldier")):
            ritual(erros, g, carta, tributos, resultado)
            ritual(erros, g, carta, tributos, resultado, no_campo=tributos[:1])
        ritual(erros, g, "Black Luster Ritual", do_soldado, "Black Luster Soldier", no_campo=do_soldado)
        mesa = Mesa(g, [FRACA, "Black Luster Ritual", *do_soldado], PARADO)
        mesa.jogar(FRACA)
        mesa.passar()                                        # no primeiro turno ninguém ataca
        mesa.jogar("Black Luster Ritual")
        g.attack(g.field()[2].index(CARTAS["Black Luster Soldier"]["id"]))
        g.step(60)
        confere(erros, "o que nasce de um ritual ataca no mesmo turno", mesa.vida(1), 8000 - 3000)
        mesa = Mesa(g, ["Shinato's Ark", "Shining Angel", "Winged Kuriboh", "Feral Imp"], PARADO)
        mesa.jogar("Shinato's Ark")
        confere(erros, "sem a segunda Fada", (mesa.campo(), mesa.mao()),
                (so(), [None, "Shining Angel", "Winged Kuriboh", "Feral Imp", FRACA]))
    with abrir(pasta / "desligado", opcoes={"cartas-novas": {"rituais_da_mao": 0}}) as g:
        g.menu()
        mesa = Mesa(g, ["Black Luster Ritual", *do_soldado], PARADO)
        mesa.jogar("Black Luster Ritual")
        confere(erros, "com os rituais do disco como no original, a mão não serve", (mesa.campo(), mesa.mao()[1:4]), (so(), do_soldado))
        ritual(erros, g, "Black Luster Ritual", do_soldado, "Black Luster Soldier", no_campo=do_soldado)
        ritual(erros, g, "Contract with the Dark Master", ["Spirit Reaper", "Feral Imp"], "Dark Master - Zorc")
    return erros, "os três novos e um do disco, da mão, do campo e dos dois"


def equipar(g, monstro, carta):
    """O monstro e o equipamento juntos na mão, um sobre o outro, como o jogo faz; o que somou, ou None se não serviu."""
    mesa = Mesa(g, [monstro, carta], PARADO)
    g.fuse([mesa.mao().index(monstro), mesa.mao().index(carta)])
    g.step(60)
    return mesa.soma(0, 0) if mesa.campo() == so(monstro) else None


def equipamentos(abrir, pasta):
    """O que cada equipamento novo soma, em quem serve e em quem não serve."""
    erros = []
    with abrir(pasta) as g:
        g.menu()
        for carta, serve, soma, nao in (
                ("Fusion Sword Murasame Blade", ("Kaibaman", "Celtic Guardian"), (800, 0), "Beaver Warrior"),
                ("7 Completed", ("Ancient Gear", "Steel Scorpion"), (700, 0), "Beaver Warrior"),
                ("Shine Palace", ("Winged Kuriboh", "Hoshiningen"), (700, 0), "Feral Imp"),
                ("Ritual Weapon", ("Hungry Burger", "Millennium Shield"), (1500, 1500), "Black Luster Soldier")):
            for monstro in serve:
                confere(erros, f"{carta} em {monstro}", equipar(g, monstro, carta), soma)
            veio = equipar(g, nao, carta)
            if veio == soma:
                erros.append(f"{carta} serviu em {nao}")
    return erros, "quatro equipamentos em oito monstros, e quatro em que não servem"


def magias(abrir, pasta):
    """Hammer Shot e Enemy Controller: só o monstro mais forte do adversário."""
    erros = []
    with abrir(pasta) as g:
        g.menu()
        for carta in ("Hammer Shot", "Enemy Controller"):
            mesa = Mesa(g, ["Mystical Elf", "Mystical Elf", carta], ["Blue-eyes White Dragon", "Summoned Skull"],
                        completar="Mystical Elf")
            for _ in range(2):
                mesa.jogar("Mystical Elf")
                mesa.passar()
            dele = mesa.campo(1)
            if {"Blue-eyes White Dragon", "Summoned Skull"} - set(dele):
                erros.append(f"o adversário não desceu os dois monstros: {dele}")
                continue
            maior, menor = dele.index("Blue-eyes White Dragon"), dele.index("Summoned Skull")
            for lugar in (maior, menor):
                mesa.marcas(1, lugar, tirar=DEFESA)          # os dois no ataque
            mesa.jogar(carta)
            depois = g.duel()[1]["monsters"]
            if carta == "Hammer Shot":
                confere(erros, carta, mesa.campo(1), [None if i == maior else nome for i, nome in enumerate(dele)])
            else:
                confere(erros, carta, mesa.campo(1), dele)
                confere(erros, f"{carta}: quem ficou na defesa", [depois[i]["defense_position"] for i in (maior, menor)], [True, False])
            confere(erros, f"{carta} saiu de campo", mesa.lado(0, "spells"), so())
    return erros, "o mais forte destruído, e o mais forte na defesa"


def armadilhas(abrir, pasta):
    """Magic Cylinder e Draining Shield: o ataque negado e o ATK dele em pontos de vida."""
    erros = []
    with abrir(pasta) as g:
        g.menu()
        for carta in ("Magic Cylinder", "Draining Shield"):
            mesa = Mesa(g, [carta, "Winged Kuriboh", "Winged Kuriboh"], ["Blue-eyes White Dragon"])
            mesa.jogar(carta)
            mesa.viver(4000)
            mesa.passar()                                    # sem monstro em campo, ele ataca direto
            confere(erros, f"{carta} saiu de campo", mesa.lado(0, "spells"), so())
            confere(erros, f"{carta}: o atacante continua em campo", "Blue-eyes White Dragon" in mesa.campo(1), True)
            confere(erros, f"{carta}: os pontos de vida", (mesa.vida(0), mesa.vida(1)),
                    (4000, 1000) if carta == "Magic Cylinder" else (7000, 4000))
    return erros, "o dano a quem atacou, e a vida a quem se defendeu"


def vence(uma, outra):
    """Se a estrela guardiã `uma` vence a `outra`."""
    return any(uma in roda and roda[(roda.index(uma) + 1) % len(roda)] == outra for roda in RODAS)


def cacador(abrir, pasta, carta):
    """Buster Blader ou Dark Paladin: 500 de ATK por Dragão à mostra do adversário, vistos no resultado de um ataque.
    O Dark Paladin destrói antes o mais forte deles, e nenhum outro monstro, por forte que seja."""
    erros = []
    derruba = carta == "Dark Paladin"
    with abrir(pasta) as g:
        g.menu()
        for alvo, outros in (("Summoned Skull", []), ("Summoned Skull", ["Blue-eyes White Dragon"]),
                             ("Summoned Skull", ["Blue-eyes White Dragon"] * 2),
                             ("Blue-eyes White Dragon", ["Blue-eyes White Dragon"] * derruba),
                             ("Curse of Dragon", ["Gate Guardian", "Blue-eyes White Dragon"])):
            deles = [alvo, *outros]
            mesa = Mesa(g, [carta, *["Winged Kuriboh"] * 2], deles)
            mesa.viver(30000)
            for _ in deles:
                mesa.jogar("Mystical Elf")
                mesa.passar()
                mesa.viver(30000)
            dele = mesa.campo(1)
            if sorted(filter(None, dele)) != sorted(deles):
                erros.append(f"o adversário desceu {dele}, e não {deles}")
                continue
            for lugar, nome in enumerate(dele):
                if nome:
                    mesa.marcas(1, lugar, tirar=VIRADA | DEFESA)
            mesa.jogar(carta, mostrar=True)
            if derruba and "Blue-eyes White Dragon" in dele:
                deles.remove("Blue-eyes White Dragon")
            dele = mesa.campo(1)
            if sorted(filter(None, dele)) != sorted(deles):
                erros.append(f"{carta} chegou, e o adversário ficou com {dele}, e não {deles}")
                continue
            dragoes = sum(CARTAS[nome]["tipo"] == "Dragon" for nome in deles)
            eu, ele = mesa.campo().index(carta), dele.index(alvo)
            forca = [CARTAS[carta]["atk"] + 500 * dragoes, CARTAS[alvo]["atk"]]
            minha, a_dele = mesa.estrela(0, eu), mesa.estrela(1, ele)
            forca = [forca[0] + 500 * vence(minha, a_dele), forca[1] + 500 * vence(a_dele, minha)]
            g.attack(*(g.field()[fila].index(CARTAS[nome]["id"]) for fila, nome in ((2, carta), (1, alvo))))
            g.step(60)
            minha_perda, perda_dele = max(0, forca[1] - forca[0]), max(0, forca[0] - forca[1])
            confere(erros, f"{carta} contra {alvo}, com {dragoes} Dragões à mostra", (mesa.vida(0), mesa.vida(1)),
                    (30000 - minha_perda, 30000 - perda_dele))
    return erros, "500 por Dragão à mostra, e só por ele" + "; ao chegar, destrói o mais forte deles" * derruba


def dele(abrir, pasta, nivel):
    """O que o adversário faz com as cartas novas, e com as do disco que destroem. Na Minha Dificuldade ele às vezes
    prefere um truque: cada cena tem então quatro chances."""
    erros = []

    def cena(o_que, minhas, cartas, esperado, veio):
        """Eu jogo `minhas`, uma por turno e à mostra, e ele responde com `cartas`; `veio` lê o que ficou."""
        for _ in range(4 if nivel == MINHA_DIFICULDADE else 1):
            mesa = Mesa(g, minhas, cartas, contra=NITEMARE)
            for carta in minhas:
                mesa.jogar(carta, mostrar=True)
                mesa.passar()
            ficou = veio(mesa)
            if ficou == esperado:
                return mesa
        erros.append(f"{o_que}: veio {ficou}, e não {esperado}")
        return None

    def sobrou(mesa):
        """Os monstros dos dois, e o que ele ainda tem na mão além de completar o deck."""
        return ([m for m in mesa.campo() if m], [m for m in mesa.campo(1) if m],
                [m for m in mesa.lado(1, "hand") if m and m != FRACA])
    with abrir(pasta, dificuldade=nivel) as g:
        g.menu()
        cena("o ritual dele", ["Summoned Skull"], ["Contract with the Dark Master", "Spirit Reaper", "Feral Imp"],
             ([], ["Dark Master - Zorc"], []), sobrou)
        for carta in ("Raigeki", "Dark Hole", "Dragon Capture Jar", "Hammer Shot"):
            cena(f"{carta} sem nenhum monstro em campo", ["Blue-eyes White Dragon"], [carta], ([], [], []), sobrou)
        mesa = cena("Dark Paladin diante de um Dragão de 4500", ["Blue-eyes Ultimate Dragon"], ["Dark Paladin"],
                    ([], ["Dark Paladin"], []), sobrou)
        if mesa:
            confere(erros, "o ataque direto dele em seguida", mesa.vida(0), 8000 - CARTAS["Dark Paladin"]["atk"])
        if nivel != MINHA_DIFICULDADE:       # nela ele não desce logo o Dark Elf contra um monstro fraco
            cena("Enemy Controller", ["Winged Kuriboh", "Summoned Skull"], ["Dark Elf", "Enemy Controller"],
                 ([], ["Dark Elf"], []), sobrou)
        mesa = cena("Magic Cylinder à espera", ["Blue-eyes White Dragon"], ["Magic Cylinder"], ["Magic Cylinder"],
                    lambda mesa: [c for c in mesa.lado(1, "spells") if c])
        if mesa and mesa.campo(1) == so():
            mesa.jogar(FRACA)
            g.attack(g.field()[2].index(CARTAS["Blue-eyes White Dragon"]["id"]))
            g.step(60)
            confere(erros, "o meu ataque devolvido", (mesa.vida(0), mesa.vida(1), mesa.campo()),
                    (8000 - 3000, 8000, so("Blue-eyes White Dragon", FRACA)))
        cena("o de 3000 diante do de 4500", ["Winged Kuriboh", "Blue-eyes Ultimate Dragon"], ["Blue-eyes White Dragon"], [True],
             lambda mesa: [m["defense_position"] for m in g.duel()[1]["monsters"] if m and NOMES[m["id"]] == "Blue-eyes White Dragon"])
    return erros, "ritual, remoção sem monstro em campo, caça ao Dragão, armadilha e defesa"


def efeitos(abrir, pasta):
    """Num duelo só, cada efeito novo uma vez, e o ritual pelos dois lados."""
    erros, tributos = [], ["Spirit Reaper", "Feral Imp"]
    with abrir(pasta) as g:
        g.menu()
        mesa = Mesa(g, ["Summoned Skull", "Hammer Shot", "Enemy Controller", "Contract with the Dark Master", *tributos,
                        "Dark Paladin", "Celtic Guardian", "Fusion Sword Murasame Blade"],
                    ["Contract with the Dark Master", *tributos, FRACA, FRACA, "Blue-eyes White Dragon", FRACA, FRACA,
                     "Blue-eyes White Dragon", "Summoned Skull"], contra=NITEMARE)
        mesa.viver(30000)

        def em_campo(quem):
            return [m for m in mesa.campo(quem) if m]

        def tirar_dele(marcas):
            for lugar, nome in enumerate(mesa.campo(1)):
                if nome:
                    mesa.marcas(1, lugar, tirar=marcas)
        mesa.jogar("Summoned Skull", mostrar=True)
        mesa.passar()
        confere(erros, "o ritual dele, com os monstros da mão", (em_campo(0), em_campo(1)), ([], ["Dark Master - Zorc"]))
        mesa.jogar("Hammer Shot")
        confere(erros, "Hammer Shot", em_campo(1), [])
        mesa.passar()
        mesa.jogar("Contract with the Dark Master")
        confere(erros, "o meu ritual, com os monstros da mão", (em_campo(0), [m for m in mesa.mao() if m in tributos]),
                (["Dark Master - Zorc"], []))
        mesa.passar()
        tirar_dele(DEFESA)
        mesa.jogar("Enemy Controller")
        confere(erros, "Enemy Controller", sorted((NOMES[m["id"]], m["defense_position"]) for m in g.duel()[1]["monsters"] if m),
                [("Blue-eyes White Dragon", False), ("Blue-eyes White Dragon", True)])
        mesa.passar()
        tirar_dele(VIRADA | DEFESA)
        antes = em_campo(1)
        mesa.jogar("Dark Paladin", mostrar=True)
        antes.remove("Blue-eyes White Dragon")
        confere(erros, "Dark Paladin destrói um dos dois Dragões", em_campo(1), antes)
        mesa.passar()
        g.fuse([mesa.mao().index("Celtic Guardian"), mesa.mao().index("Fusion Sword Murasame Blade")])
        g.step(60)
        confere(erros, "a Murasame Blade no Celtic Guardian", mesa.soma(0, mesa.campo().index("Celtic Guardian")), (800, 0))
    return erros, "ritual dos dois lados, Hammer Shot, Enemy Controller, Dark Paladin e equipamento, num duelo só"


PROVAS = [(rituais,), (equipamentos,), (magias,), (armadilhas,), (cacador, "Buster Blader"), (cacador, "Dark Paladin"),
          (dele, 0), (dele, MINHA_DIFICULDADE)]
