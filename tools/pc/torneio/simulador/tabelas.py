"""As tabelas que duelo.c lê: cartas, fusões, equipamentos, efeitos, rituais e os decks de todos, como gerar.py os monta.

O formato está no alto de duelo.c; quem chama este módulo é simular.py."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cartas_novas  # noqa: E402
import gerar  # noqa: E402

FONTES = gerar.RAIZ / "notes/research/fusion-and-drop-tables"
# Na ordem dos números que o jogo lhes dá (notes/card-catalog.csv só tem os nomes).
TIPOS = ["Dragon", "Spellcaster", "Zombie", "Warrior", "Beast-Warrior", "Beast", "Winged Beast", "Fiend", "Fairy", "Insect",
         "Dinosaur", "Reptile", "Fish", "Sea Serpent", "Machine", "Thunder", "Aqua", "Pyro", "Rock", "Plant", "Magic", "Trap",
         "Ritual", "Equip"]
ESTRELAS = ["", "Mars", "Jupiter", "Saturn", "Uranus", "Pluto", "Neptune", "Mercury", "Sun", "Moon", "Venus"]
ACOES = {"destroy": 4, "defense": 11}                   # MONSTER_DO_* (monster_effects.h)
QUAIS = {None: 0, "strongest": 1, "weakest": 2}         # MONSTER_WHICH_*
MEGAMORPH = "Megamorph"


def _linhas(arquivo):
    with open(arquivo, encoding="utf-8") as fonte:
        yield from csv.DictReader(fonte)


def chave(nome):
    """Um nome como vai para as tabelas: numa palavra só."""
    return nome.replace(" ", "_")


def _efeitos(numero, nova):
    """As linhas do que uma carta nova faz."""
    for x in nova["efeitos"] or ():
        if nova["tipo"] == "Trap":
            yield "T", numero, 1 if x["do"] == "damage" else 2
        elif not cartas_novas.monstro(nova):
            yield "P", numero, ACOES[x["do"]], QUAIS[x.get("which")], int(nova["no_lugar"])
        elif x["do"] == "destroy_both":
            yield "X", numero
        elif x["when"] == "face_up" and x["do"] == "boost":
            yield "M", numero, TIPOS.index(x["for_each"]["type"]), x["attack"]
        elif x["when"] == "summon" and x["do"] == "destroy":
            yield "S", numero, 1, TIPOS.index(x["type"]) if "type" in x else -1, int("which" not in x), 0
        elif x["when"] == "summon" and x["do"] == "boost":
            yield "S", numero, 2, -1, 0, -x["attack"]
        else:
            sys.exit(f"tabelas.py: duelo.c ainda não sabe o que {nova['nome']} faz: {x}")


def _equipamentos(jogo, numero):
    """(equipamento, monstro, ATK, DEF): os do disco valem para uma carta nova como para a sua base."""
    dele = {}
    for linha in _linhas(FONTES / "equips.csv"):
        dele.setdefault(int(linha["monster_id"]), []).append(int(linha["equip_id"]))
    for nome, carta in jogo.cartas.items():
        base = cartas_novas.POR_NOME[nome]["base"] if carta.get("nova") else nome
        for equipamento in dele.get(numero[base], ()):
            bonus = 1000 if equipamento == numero[MEGAMORPH] else 500
            yield equipamento, carta["id"], bonus, bonus
    for nova in cartas_novas.CARTAS:
        if nova["tipo"] == "Equip":
            serve, ataque, defesa = nova["equipa"]
            for monstro in cartas_novas.equipados(jogo.do_disco, serve):
                yield numero[nova["nome"]], numero[monstro], ataque, defesa


def _decks(jogo, numero):
    duelistas = {linha["duelist"]: int(linha["duelist_id"]) for linha in _linhas(FONTES / "drops_summary.csv")}
    for de, decks in (("nosso", jogo.finais), ("disco", jogo.originais)):
        for nome, deck in decks.items():
            if nome.startswith("("):                    # o disco tem um deck que ninguém usa
                continue
            ficha = gerar.FICHAS.get(nome, {})
            if nome in gerar.RIVAIS:
                quem = -duelistas[ficha["antes"]]
            else:
                quem = duelistas.get(nome) or duelistas[ficha["copia"]]
            pesos = [f"{numero[carta]}:{peso}" for carta, peso in sorted(deck.items(), key=lambda x: numero[x[0]])]
            yield "D", de, quem, len(pesos), chave(nome), *pesos


def linhas(jogo):
    """Tudo o que duelo.c lê, de um gerar.montar()."""
    numero = {nome: carta["id"] for nome, carta in jogo.cartas.items()}
    estrelas = {linha["name"]: (linha["guardian_star_1"], linha["guardian_star_2"])
                for linha in _linhas(gerar.RAIZ / "notes/card-catalog.csv")}
    for nome, carta in jogo.cartas.items():
        nova = cartas_novas.POR_NOME.get(nome)
        imita = (nova.get("ia") or nova["base"]) if nova else nome
        dela = estrelas[nova["base"] if nova else nome]
        yield ("C", carta["id"], TIPOS.index(carta["tipo"]), carta["atk"], carta["def"],
               *(ESTRELAS.index(e) if e in ESTRELAS else 0 for e in dela), numero[imita])
        yield "N", carta["id"], chave(nome)[:39]
        if nova:
            yield from _efeitos(carta["id"], nova)
    for a, com in jogo.fusoes.items():
        for b, resultado in com.items():
            yield "F", numero[a], numero[b], numero[resultado]
    for serve in _equipamentos(jogo, numero):
        yield "E", *serve
    novos = {nova["nome"]: nova["ritual"] for nova in cartas_novas.CARTAS if nova.get("ritual")}
    for carta, (oferta, feito) in {**cartas_novas.RITUAIS, **novos}.items():
        yield ("R", numero[carta], numero[feito],
               *(f"c{numero[x]}" if isinstance(x, str) else f"t{TIPOS.index(x['type'])}" for x in oferta))
    yield from _decks(jogo, numero)


def escrever(jogo, caminho):
    with open(caminho, "w", encoding="utf-8") as saida:
        for linha in linhas(jogo):
            print(*linha, file=saida)
