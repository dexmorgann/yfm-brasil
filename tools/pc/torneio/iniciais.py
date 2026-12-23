"""Os decks iniciais: um tema é sorteado a cada novo jogo, e as 40 cartas saem
dos conjuntos dele (notes/decks-iniciais.md).

`gerar.py` escreve daqui `mods/decks-iniciais/mod.json`. O jogo original tira
quase metade do deck de só 42 cartas, por isso ele começa sempre com cara de
repetido; aqui são doze temas, cada um com as suas cartas e umas convidadas de
fora, e a força do conjunto é conferida contra a dos decks do disco.

Campos de um tema:
  nome          o nome dele nos relatórios
  marca         a marca da história com que o jogo novo começa: a cena do
                palácio fala do deck que saiu (cenas.py)
  tipos         os tipos do tema, com peso
  fora          os que nem como convidados entram (as fusões seriam demais)
  menos         cartas do tema que aparecem menos, pela mesma razão
  terreno       as cartas de terreno possíveis, com peso
  equipamentos  os que servem nos monstros do tema
  novas         as cartas novas (cartas_novas.py) do tema: todo deck tem uma
  tiragem       quantas cartas saem de cada faixa de FAIXAS
"""
import random
import re

import cartas_novas

# As faixas do jogo, pela soma de ATK e DEF, e o maior ATK de cada uma (há
# zumbis de 1500 de ATK e nada de DEF). A última é a da carta mais forte.
FAIXAS = [(450, 1050, 650), (1060, 1550, 1000), (1560, 2050, 1200), (2060, 2450, 1500)]
CONVIDADAS = .10        # o peso de uma carta de fora do tema, contra 1 de uma dele
TAMANHO = 40
LIMITE = 3              # cópias da mesma carta que o jogo aceita

TEMAS = [
    dict(nome="Dragões", marca=0x100, tipos={"Dragon": 5, "Reptile": 2, "Dinosaur": 1.4, "Pyro": 1.2},
         fora=["Thunder"], terreno={"Mountain": 1}, equipamentos=["Dragon Treasure", "Raise Body Heat"],
         novas=["Masked Dragon"], tiragem=(13, 18, 4, 1)),
    dict(nome="Floresta", marca=0x101, tipos={"Plant": 1.6, "Insect": 1, "Beast": .8, "Fairy": .5},
         terreno={"Forest": 1}, equipamentos=["Vile Germs", "Insect Armor with Laser Cannon", "Beast Fangs"],
         novas=["Mystic Tomato"], tiragem=(15, 17, 3, 1)),
    dict(nome="Anjos", marca=0x102, tipos={"Fairy": 2.4, "Spellcaster": .3, "Warrior": .4},
         fora=["Beast"], menos={"Key Mace": .2, "Muse-A": .2, "Goddess of Whim": .2, "Lunar Queen Elzaim": .3},
         terreno={"Sogen": 1, "Mountain": 1}, equipamentos=["Elf's Light", "Horn of Light", "Silver Bow and Arrow",
                                                            "Winged Trumpeter"],
         novas=["Shining Angel"], tiragem=(16, 17, 2, 1)),
    dict(nome="Guerreiros", marca=0x103, tipos={"Warrior": 2, "Beast-Warrior": 1},
         terreno={"Sogen": 1}, equipamentos=["Legendary Sword", "Horn of the Unicorn", "Axe of Despair"],
         novas=["Marauding Captain"], tiragem=(12, 18, 5, 1)),
    dict(nome="Magos", marca=0x104, tipos={"Spellcaster": 2, "Thunder": .7, "Fairy": .5, "Fiend": .3},
         terreno={"Yami": 1}, equipamentos=["Book of Secret Arts", "Violet Crystal", "Malevolent Nuzzler"],
         novas=["Apprentice Magician"], tiragem=(14, 17, 4, 1)),
    dict(nome="Mar", marca=0x105, tipos={"Aqua": 1.4, "Fish": 1.8, "Fairy": .7, "Thunder": .6, "Reptile": .4},
         terreno={"Umi": 1}, equipamentos=["Power of Kaishin", "Steel Shell", "Mystical Moon"],
         novas=["Cure Mermaid"], tiragem=(14, 16, 5, 1)),
    dict(nome="Máquinas", marca=0x106, tipos={"Machine": 3, "Rock": .8, "Dragon": .8, "Warrior": .3},
         terreno={"Wasteland": 1}, equipamentos=["Laser Cannon Armor", "Cyber Shield", "Black Pendant"],
         novas=["UFO Turtle"], tiragem=(16, 14, 5, 1)),
    dict(nome="Mortos-vivos", marca=0x107, tipos={"Zombie": 2, "Fiend": .4, "Warrior": .2},
         terreno={"Wasteland": 1, "Yami": 1}, equipamentos=["Violet Crystal", "Dark Energy", "Black Pendant"],
         novas=["Pyramid Turtle"], tiragem=(13, 17, 5, 1)),
    dict(nome="Feras", marca=0x108, tipos={"Beast": 3, "Beast-Warrior": 2, "Winged Beast": 1.4},
         terreno={"Forest": 1, "Sogen": 1}, equipamentos=["Beast Fangs", "Mystical Moon", "Horn of the Unicorn"],
         novas=["Giant Rat"], tiragem=(14, 16, 5, 1)),
    dict(nome="Trevas", marca=0x109, tipos={"Fiend": 2, "Dragon": 1.6, "Beast": .5, "Zombie": .4},
         terreno={"Yami": 1}, equipamentos=["Dark Energy", "Sword of Dark Destruction", "Malevolent Nuzzler"],
         novas=["Giant Germ"], tiragem=(13, 17, 5, 1)),
    dict(nome="Tempestade", marca=0x10A, tipos={"Thunder": 3, "Winged Beast": 3, "Machine": .4, "Aqua": .3},
         fora=["Dragon"], terreno={"Mountain": 1}, equipamentos=["Electro-whip", "Follow Wind",
                                                                 "Silver Bow and Arrow"],
         novas=["Sonic Bird"], tiragem=(13, 17, 5, 1)),
    dict(nome="Deserto", marca=0x10B, tipos={"Dinosaur": 4.5, "Rock": 3, "Zombie": .4},
         terreno={"Wasteland": 1}, equipamentos=["Raise Body Heat", "Invigoration", "Steel Shell"],
         novas=["Gilasaurus"], tiragem=(15, 15, 5, 1)),
]


def faixa(carta):
    soma = carta["atk"] + carta["def"]
    return next((i for i, (de, ate, atk) in enumerate(FAIXAS) if de <= soma <= ate and carta["atk"] <= atk), None)


def pesos(valores, total=2048):
    """Pesos inteiros, na proporção de `valores`: nenhum some."""
    soma = sum(valores.values())
    return {nome: max(1, round(v * total / soma)) for nome, v in valores.items()}


def conjuntos(cartas, tema):
    """Os conjuntos de um tema, [(nome, tiragem, {carta: peso})]."""
    saida = []
    for i, quantas in enumerate(tema["tiragem"]):
        valores = {}
        for nome, carta in cartas.items():
            if carta["magia"] or carta["id"] > 722 or faixa(carta) != i or carta["tipo"] in tema.get("fora", ()):
                continue
            valores[nome] = tema["tipos"].get(carta["tipo"], CONVIDADAS) * tema.get("menos", {}).get(nome, 1)
        saida.append((("fracos", "comuns", "bons", "o melhor")[i], quantas, pesos(valores)))
    # A base da carta nova entra com peso 1 de 65535: só sai mesmo com o mod das
    # cartas novas desligado, sozinha no conjunto, e o tema continua com 40.
    bases = {nova["nome"]: nova["base"] for nova in cartas_novas.CARTAS}
    saida.append(("a novidade", 1, {**{bases[nova]: 1 for nova in tema["novas"]},
                                    **{nova: 65534 // len(tema["novas"]) for nova in tema["novas"]}}))
    saida.append(("a salvadora", 1, {"Dark Hole": 1024, "Raigeki": 1024}))
    saida.append(("terreno", 1, pesos(tema["terreno"])))
    saida.append(("equipamento", 1, pesos({e: 1 for e in tema["equipamentos"]})))
    return saida


# --- a força, contra a dos decks do disco --------------------------------------

def do_disco(raiz, cartas):
    """Os conjuntos com que o jogo original tira o deck inicial."""
    nomes = {carta["id"]: nome for nome, carta in cartas.items()}
    fonte = (raiz / "src/overlays/password/name_entry_main.c").read_text(encoding="utf-8")
    fonte = fonte[fonte.index("gNameEntry_aStarterDeckPools["):fonte.index("gNameEntry_apStarterDeckPools[")]
    saida = []
    for bloco in re.split(r"\{\s*(?=\d+\s*,\s*\{)", fonte)[1:]:
        saida.append(("", int(re.match(r"\d+", bloco).group()),
                      {nomes[int(i)]: int(p) for i, p in re.findall(r"STARTER_DECK_WEIGHT\((\d+),\s*(\d+)\)", bloco)}))
    return saida


def tirar(lista, sorteio):
    """Um deck tirado dos conjuntos, como o jogo o tira."""
    deck = []
    for _, quantas, conjunto in lista:
        nomes, peso = list(conjunto), list(conjunto.values())
        for _ in range(quantas):
            for _ in range(65):
                carta = sorteio.choices(nomes, peso)[0]
                if deck.count(carta) < LIMITE:
                    break
            deck.append(carta)
    return deck


def melhor_da_mao(cartas, fusoes, mao):
    """O maior ATK numa mão, e o maior a que se chega fundindo em cadeia."""
    monstros = [nome for nome in mao if not cartas[nome]["magia"]]
    sozinho = melhor = max((cartas[nome]["atk"] for nome in monstros), default=0)

    def fundir(atual, resto):
        nonlocal melhor
        for i, outra in enumerate(resto):
            nova = fusoes.get(atual, {}).get(outra)
            if nova:
                melhor = max(melhor, cartas[nova]["atk"])
                fundir(nova, resto[:i] + resto[i + 1:])
    for i, nome in enumerate(monstros):
        fundir(nome, monstros[:i] + monstros[i + 1:])
    return sozinho, melhor


def medir(cartas, fusoes, lista, tipos=(), decks=70, maos=50):
    """Médias de muitas mãos de cinco: a carta mais forte, a melhor fusão, e
    em quantas delas há 2000 e 2500 de ATK; e quanto do deck é do tema."""
    sorteio = random.Random(20261223)
    total = decks * maos
    sozinha = fundida = dois_mil = dois_e_meio = do_tema = 0
    for _ in range(decks):
        deck = tirar(lista, sorteio)
        do_tema += sum(cartas[nome]["tipo"] in tipos for nome in deck) / len(deck)
        for _ in range(maos):
            uma, com = melhor_da_mao(cartas, fusoes, sorteio.sample(deck, 5))
            sozinha += uma
            fundida += com
            dois_mil += com >= 2000
            dois_e_meio += com >= 2500
    return dict(sozinha=sozinha / total, fundida=fundida / total, dois_mil=dois_mil / total,
                dois_e_meio=dois_e_meio / total, do_tema=do_tema / decks)


def conferir(raiz, cartas, fusoes):
    """O que não vale: um deck inicial não pode tornar o começo mais fácil."""
    erros, medidas = [], {}
    base = medir(cartas, fusoes, do_disco(raiz, cartas))
    marcas = [tema["marca"] for tema in TEMAS]
    if len(set(marcas)) != len(marcas):
        erros.append("decks iniciais: dois temas com a mesma marca")
    for tema in TEMAS:
        lista = conjuntos(cartas, tema)
        nome = f"deck inicial {tema['nome']}"
        if sum(quantas for _, quantas, _ in lista) != TAMANHO:
            erros.append(f"{nome}: tira {sum(q for _, q, _ in lista)} cartas")
        for qual, quantas, conjunto in lista:
            if len(conjunto) * LIMITE < quantas:
                erros.append(f"{nome}: {len(conjunto)} cartas para tirar {quantas} ({qual})")
        m = medidas[tema["nome"]] = medir(cartas, fusoes, lista, tema["tipos"])
        if m["sozinha"] > base["sozinha"] * 1.12 or m["fundida"] > base["fundida"] * 1.06:
            erros.append(f"{nome}: forte demais ({m['sozinha']:.0f}/{m['fundida']:.0f}; no disco, "
                         f"{base['sozinha']:.0f}/{base['fundida']:.0f})")
        if m["fundida"] < base["fundida"] * .88:
            erros.append(f"{nome}: fraco demais ({m['fundida']:.0f}; no disco, {base['fundida']:.0f})")
        if m["dois_e_meio"] > .02 or m["dois_mil"] > base["dois_mil"] + .08:
            erros.append(f"{nome}: fusões fortes demais ({m['dois_mil']:.0%} de 2000, {m['dois_e_meio']:.1%} de 2500)")
        if m["do_tema"] < .5:
            erros.append(f"{nome}: só {m['do_tema']:.0%} das cartas são do tema")
    return erros, base, medidas


def relatorio(base, medidas):
    print("\ndecks iniciais        melhor carta  com fusões  2000+  2500+  do tema")
    for nome, m in [("(os do disco)", base)] + list(medidas.items()):
        print(f"{nome:22}{m['sozinha']:12.0f}{m['fundida']:12.0f}{m['dois_mil']:7.0%}{m['dois_e_meio']:7.1%}"
              f"{m['do_tema']:9.0%}")


def mod(cartas, em_ordem):
    """O mod.json de mods/decks-iniciais; `em_ordem` põe um conjunto na ordem
    dos números das cartas."""
    return {
        "id": "decks-iniciais", "name": "Decks iniciais variados", "version": "1.0", "author": "recomp-br",
        "description": f"{len(TEMAS)} temas de deck inicial, um sorteado a cada novo jogo: dragões, floresta, anjos e "
                       "outros (notes/decks-iniciais.md).",
        "enabled": True, "after": ["cartas-novas"],
        "starter_themes": [{
            "name": tema["nome"], "flag": f"0x{tema['marca']:X}",
            "pools": [{"name": nome, "draws": quantas, "cards": em_ordem(conjunto)}
                      for nome, quantas, conjunto in conjuntos(cartas, tema)]} for tema in TEMAS],
    }
