#!/usr/bin/env python3
"""Mede a dificuldade sem abrir o jogo: joga milhares de duelos inteiros, com a
IA do jogo dos dois lados (duelo.c), e diz em quantos quem joga vence.

    simular.py                                      os decks de exemplo contra os últimos adversários
    simular.py --nivel "Minha Dificuldade"          ... nesse nível (o número também serve)
    simular.py --contra magos,odion --detalhes      quem: uma etapa, um nome ou "todos"; e o que cada um fez
    simular.py --deck tres-meteoros --deck eu.txt   um deck de decks/, um arquivo seu, ou "inicial", os de quem começa
    simular.py --com funde=30,truques=0             com outros números no lugar dos do nível
    simular.py --narrar --contra Nitemare           um duelo contado turno a turno
    simular.py --custo                              quantas vitórias custa juntar cada deck
    simular.py --maos                               em quantas primeiras mãos há uma fusão
    simular.py --conferir                           só as regras de equilíbrio, no fim deste arquivo (o ctest usa)

Os decks saem das fichas (adversarios.py, cartas_novas.py) na hora, e a IA é a
que está em src/pc/cards: mudou alguma coisa, é só rodar de novo. Nada aqui
escreve nos mods. notes/dificuldade.md, "Medir", mostra o uso.
"""
import argparse
import collections
import difflib
import itertools
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent)]
import cenas  # noqa: E402
import gerar  # noqa: E402
import guia  # noqa: E402
import iniciais  # noqa: E402
import tabelas  # noqa: E402

RAIZ = gerar.RAIZ
PROGRAMA = RAIZ / "tmp/pc/simulador" / ("duelo.exe" if sys.platform == "win32" else "duelo")
FONTES = [AQUI / "duelo.c", *(RAIZ / "src/pc/cards" / nome for nome in ("ai_levels.c", "ai_levels.h", "ai_planner.c", "ai_planner.h")),
          *(RAIZ / "mods/ai-hard-mode" / nome for nome in ("planner.c", "planner.h"))]
SEM_COMPILADOR = 77             # como o ctest reconhece um teste que não tem como rodar

# Pelo número que têm em settings.txt (AI_LEVEL_*, ai_levels.h).
NIVEIS = ("Torneio KaibaCorp", "Passeio no Cairo", "Aprendiz de Mago", "Sacerdote do Faraó", "Reino das Sombras",
          "Pesadelo de Nitemare", "Duelo do Anime", "Fusão em Cadeia", "Olho do Milênio", "Coração das Cartas", "Escada do Faraó",
          "Roleta do Milênio", "Original (PS1)", "Minha Dificuldade")
PADRAO, PASSEIO, ORIGINAL, MINHA = 0, 1, 12, 13

# O campo dos duelos do disco na história; os outros são no campo comum. Os dos personagens novos estão no roteiro.
CAMPOS = {"Heishin": 6, "Ocean Mage": 5, "High Mage Secmeton": 5, "Forest Mage": 1, "High Mage Anubisius": 1, "Mountain Mage": 3,
          "High Mage Atenza": 3, "Desert Mage": 2, "High Mage Martis": 2, "Meadow Mage": 4, "High Mage Kepura": 4,
          "Guardian Sebek": 6, "Guardian Neku": 6, "Heishin 2nd": 6,
          **{quem: int(campo, 16) for quem, campo in
             re.findall(r"^!duelo (\S+) ([0-9A-F]{2})\b", cenas.ROTEIRO.read_text(encoding="utf-8"), re.M)}}

FEZ = ("fusoes", "no_primeiro", "rituais", "destruidos", "derrubados", "parados", "virados", "levados", "em_defesa", "com_3000",
       "turnos")                # o enum de contas de duelo.c
Lado = collections.namedtuple("Lado", FEZ)
Conta = collections.namedtuple("Conta", "duelos vitorias sem_fim turnos ele eu")


def por_cento(conta):
    return 100 * conta.vitorias / conta.duelos


# --- compilar e rodar -----------------------------------------------------------

def compilar():
    """O programa, refeito quando uma das fontes mudou."""
    if PROGRAMA.is_file() and PROGRAMA.stat().st_mtime > max(fonte.stat().st_mtime for fonte in FONTES):
        return
    compilador = shutil.which(os.environ.get("CC", "cc")) or shutil.which("gcc") or shutil.which("clang")
    if not compilador:
        print("sem um compilador de C (gcc ou clang) não há como simular", file=sys.stderr)
        sys.exit(SEM_COMPILADOR)
    PROGRAMA.parent.mkdir(parents=True, exist_ok=True)
    novo = PROGRAMA.with_name(f"duelo-{os.getpid()}{PROGRAMA.suffix}")
    # O clang não acha a pasta temporária do sistema quando há um "%" no nome dela: os arquivos dele ficam ao lado do programa.
    subprocess.run([compilador, "-std=gnu11", "-O2", "-w", f"-I{RAIZ / 'src'}", str(AQUI / "duelo.c"),
                    str(RAIZ / "src/pc/cards/ai_levels.c"), "-o", novo.name], check=True, cwd=novo.parent,
                   env={**os.environ, "TMPDIR": ".", "TEMP": ".", "TMP": "."})
    novo.replace(PROGRAMA)


class Simulador:
    """As tabelas de agora e os duelos feitos com elas."""

    def __init__(self):
        compilar()
        self.jogo = gerar.montar()
        self.numero = {nome: carta["id"] for nome, carta in self.jogo.cartas.items()}
        self.pasta = tempfile.TemporaryDirectory(prefix="simular-")
        tabelas.escrever(self.jogo, Path(self.pasta.name) / "tabelas.txt")

    def arquivo(self, decks):
        """O arquivo que duelo.c lê, de uma lista de decks de 40 nomes; o nome dele, na pasta."""
        com, nome = tempfile.mkstemp(dir=self.pasta.name)
        with open(com, "w", encoding="utf-8") as saida:
            for deck in decks:
                for carta, quantas in collections.Counter(deck).items():
                    print(self.numero[carta], quantas, file=saida)
        return os.path.basename(nome)

    def rodar(self, arquivo, quem, nivel, duelos, campo, com):
        """O que duelo.c diz. Roda dentro da pasta: um programa do Windows não lê qualquer nome de pasta."""
        return subprocess.run([str(PROGRAMA), "tabelas.txt", arquivo, str(nivel), str(duelos), *(f"{k}={v}" for k, v in com.items()),
                               *(f"{tabelas.chave(nome)}:{CAMPOS.get(nome, 0) if campo is None else campo}" for nome in quem)],
                              check=True, capture_output=True, encoding="utf-8", cwd=self.pasta.name).stdout.splitlines()

    def medir(self, decks, quem, nivel=PADRAO, duelos=2000, campo=None, com=()):
        """{título: {adversário: Conta}} para cada (título, lista de decks), todos ao mesmo tempo."""
        nucleos = os.cpu_count() or 1
        partes = [quem[i::nucleos] for i in range(min(nucleos, len(quem)))]
        de_volta = {tabelas.chave(nome): nome for nome in quem}

        def parte(tarefa):
            titulo, arquivo, alguns = tarefa
            contas = {}
            for linha in self.rodar(arquivo, alguns, nivel, duelos, campo, dict(com)):
                nome, _, *n = linha.split("\t")
                n = [int(x) for x in n]
                contas[de_volta[nome]] = Conta(*n[:4], Lado(*n[4:4 + len(FEZ)]), Lado(*n[4 + len(FEZ):]))
            return titulo, contas
        arquivos = [(titulo, self.arquivo(lista)) for titulo, lista in decks]
        tudo = {titulo: {} for titulo, _ in decks}
        with ThreadPoolExecutor(nucleos) as juntos:
            for titulo, contas in juntos.map(parte, [(*deck, alguns) for deck in arquivos for alguns in partes]):
                tudo[titulo].update(contas)
        return tudo


# --- os decks de quem joga e os adversários ---------------------------------------

def simples(texto):
    """Sem acentos, maiúsculas nem o que separa as palavras."""
    sem = unicodedata.normalize("NFD", texto.lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(letra for letra in sem if not unicodedata.combining(letra))).strip()


def achar(texto, nomes, o_que):
    """O que `texto` quer dizer em `nomes`, {nome: valor}: o nome inteiro ou, se só um valor o tem, uma parte dele."""
    partes = [nome for nome in nomes if simples(texto) in simples(nome)]
    for achados in ([nome for nome in partes if simples(nome) == simples(texto)], partes):
        if len({nomes[nome] for nome in achados}) == 1:
            return nomes[achados[0]]
    parecidos = partes or difflib.get_close_matches(texto, nomes, 4, .5)
    sys.exit(f"não sei {'qual' if partes else 'que'} {o_que} é {texto!r}" + (f": {', '.join(parecidos[:8])}?" if parecidos else ""))


def exemplos():
    return sorted((AQUI / "decks").glob("*.txt"))


def ler_deck(jogo, caminho):
    """Um deck escrito como "3 Meteor B. Dragon", uma carta por linha; # é comentário."""
    deck = []
    for linha in Path(caminho).read_text(encoding="utf-8").splitlines():
        linha = linha.split("#")[0].strip()
        if linha:
            quantas, _, nome = linha.partition(" ")
            deck += [achar(nome, {n: n for n in jogo.cartas}, "carta")] * int(quantas)
    demais = [nome for nome, n in collections.Counter(deck).items() if n > iniciais.LIMITE]
    if len(deck) != iniciais.TAMANHO or demais:
        sys.exit(f"{caminho}: tem {len(deck)} cartas, e o deck é de {iniciais.TAMANHO}" if not demais else
                 f"{caminho}: mais de {iniciais.LIMITE} cópias de {', '.join(demais)}")
    return deck


def dos_iniciais(jogo, temas=None, quantos=240):
    """Decks de quem começa, tirados como o jogo os tira."""
    sorteio = random.Random(20261224)
    temas = temas or iniciais.TEMAS
    conjuntos = [iniciais.conjuntos(jogo.cartas, tema) for tema in temas]
    return [iniciais.tirar(conjuntos[i % len(conjuntos)], sorteio) for i in range(quantos)]


def decks_pedidos(jogo, nomes):
    """[(título, lista de decks)] do que se pediu em --deck."""
    if not nomes:
        return [(caminho.stem, [ler_deck(jogo, caminho)]) for caminho in exemplos()]
    saida = []
    for nome in nomes:
        inicial, _, tema = nome.partition(":")
        if simples(inicial) == "inicial":
            qual = achar(tema, {t["nome"]: i for i, t in enumerate(iniciais.TEMAS)}, "tema") if tema else None
            saida.append((nome, dos_iniciais(jogo, [iniciais.TEMAS[qual]] if tema else None)))
        else:
            caminho = Path(nome) if Path(nome).is_file() else achar(nome, {c.stem: c for c in exemplos()}, "deck")
            saida.append((caminho.stem, [ler_deck(jogo, caminho)]))
    return saida


def adversarios(pedido):
    """Os adversários de uma lista de nomes e etapas, do mais fraco ao mais forte."""
    todos = sorted(gerar.FICHAS, key=lambda nome: gerar.FICHAS[nome]["forca"])
    por_nome = {**{guia.nome_de(n): n for n in todos}, **{n: n for n in todos}}
    quem = set()
    for parte in pedido.split(","):
        if simples(parte) == "todos":
            quem.update(todos)
        elif simples(parte) in [simples(e) for e in gerar.ETAPAS]:
            quem.update(n for n in todos if simples(gerar.ETAPAS[gerar.etapa(n)]) == simples(parte))
        else:
            quem.add(por_nome[achar(parte, por_nome, "adversário")])
    return [n for n in todos if n in quem]


def nivel_pedido(texto):
    nivel = int(texto) if texto.isdigit() else achar(texto, {nome: i for i, nome in enumerate(NIVEIS)}, "nível")
    if nivel >= len(NIVEIS):
        sys.exit(f"os níveis vão de 0 a {len(NIVEIS) - 1}")
    if nivel == ORIGINAL:
        sys.exit("o nível Original joga com os roteiros do disco, que não estão aqui: não há como simular")
    return nivel


# --- quanto custa um deck -----------------------------------------------------------

def custo(premios, deck, por_vitoria, vezes=300):
    """Quantas vitórias por força, com nota S ou A, custa juntar o deck, na média: a cada carta que chega, vai-se a quem mais
    adianta as que faltam. Conta todas as 40, sem nada do deck inicial nem trocas."""
    sorteio = random.Random(3)
    melhor = {}
    for premio in premios.values():
        for carta, peso in premio.items():
            melhor[carta] = max(melhor.get(carta, 0), peso)
    escolha, total = {}, 0
    for _ in range(vezes):
        falta = collections.Counter(deck)
        while falta:
            chave = frozenset(falta)
            if chave not in escolha:
                escolha[chave] = max(premios, key=lambda q: sum(premios[q].get(carta, 0) / melhor[carta] for carta in falta))
            premio = premios[escolha[chave]]
            servem = [carta for carta in falta if carta in premio]
            chance = sum(premio[carta] for carta in servem) / gerar.TOTAL
            em_vao = 0 if chance >= 1 else int(math.log(1 - sorteio.random()) / math.log(1 - chance))
            total += em_vao // por_vitoria + 1
            caem = sorteio.choices(servem, [premio[carta] for carta in servem])
            nomes, pesos = list(premio), list(premio.values())
            caem += sorteio.choices(nomes, pesos, k=por_vitoria - em_vao % por_vitoria - 1)     # o resto da mesma vitória
            for carta in caem:
                if falta[carta] > 0:
                    falta[carta] -= 1
                falta += collections.Counter()              # tira as que já não faltam
    return total / vezes


# --- a primeira mão -------------------------------------------------------------------

def mao_com_fusao(jogo, mao):
    """O ATK da melhor fusão de duas ou três cartas da mão que vale a pena, pela regra dos adversários (GAIN_PER_CARD): 100 de ATK
    a mais que o monstro mais forte dela, por carta gasta. 0 se não há."""
    monstros = [nome for nome in mao if not jogo.cartas[nome]["magia"]]
    sozinho = max((jogo.cartas[nome]["atk"] for nome in monstros), default=0)
    melhor = 0
    for quantas in (2, 3):
        for cartas in itertools.permutations(monstros, quantas):
            feito = cartas[0]
            for outra in cartas[1:]:
                feito = feito and jogo.fusoes.get(feito, {}).get(outra)
            if feito and jogo.cartas[feito]["atk"] >= sozinho + 100 * (quantas - 1):
                melhor = max(melhor, jogo.cartas[feito]["atk"])
    return melhor


def maos(jogo, decks, quantas=4000):
    """(em quantas de cada cem mãos de cinco há fusão que vale a pena, em quantas ela tem 2000 ou mais)."""
    sorteio = random.Random(5)
    feitas = [mao_com_fusao(jogo, sorteio.sample(decks[i % len(decks)], 5)) for i in range(quantas)]
    return 100 * sum(atk > 0 for atk in feitas) / quantas, 100 * sum(atk >= 2000 for atk in feitas) / quantas


def do_adversario(jogo, nome, quantos=40):
    """Decks de 40 cartas de um adversário, tirados dos pesos dele, no máximo três de cada."""
    sorteio, nomes, pesos = random.Random(nome), list(jogo.finais[nome]), list(jogo.finais[nome].values())
    saida = []
    for _ in range(quantos):
        deck = []
        while len(deck) < iniciais.TAMANHO:
            carta = sorteio.choices(nomes, pesos)[0]
            if deck.count(carta) < iniciais.LIMITE:
                deck.append(carta)
        saida.append(deck)
    return saida


# --- o que se mostra ----------------------------------------------------------------

def mostrar_vitorias(medidas, quem):
    titulos = list(medidas)
    largura = max(12, *(len(t) + 2 for t in titulos))
    print(f"{'':28}" + "".join(f"{titulo:>{largura}}" for titulo in titulos))
    for nome in quem:
        print(f"{guia.nome_de(nome):28}" + "".join(f"{por_cento(medidas[t][nome]):{largura - 1}.1f}%" for t in titulos))
    if len(quem) > 1:
        print(f"{'média':28}" + "".join(f"{media(medidas[t].values()):{largura - 1}.1f}%" for t in titulos))


def media(contas):
    contas = list(contas)
    return sum(map(por_cento, contas)) / len(contas)


def mostrar_detalhes(medidas, quem):
    colunas = (("turnos", lambda c: f"{c.turnos / c.duelos / 2:.1f}"),
               ("funde no 1º", lambda c: f"{100 * c.ele.no_primeiro / c.duelos:.0f}%"),
               ("fusões", lambda c: f"{c.ele.fusoes / c.duelos:.2f}"),
               ("rituais", lambda c: f"{c.ele.rituais / c.duelos:.2f}"),
               ("destrói", lambda c: f"{c.ele.destruidos / c.duelos:.2f}"),
               ("armadilhas", lambda c: f"{(c.ele.derrubados + c.ele.parados + c.ele.virados) / c.duelos:.2f}"),
               ("defesa", lambda c: f"{c.ele.em_defesa / c.duelos:.2f}"),
               ("3000+", lambda c: f"{100 * c.ele.com_3000 / max(1, c.ele.turnos):.0f}%"),
               ("seus rituais", lambda c: f"{c.eu.rituais / c.duelos:.2f}"),
               ("seus 3000+", lambda c: f"{100 * c.eu.com_3000 / max(1, c.eu.turnos):.0f}%"))
    for titulo, contas in medidas.items():
        print(f"\nO que cada um faz num duelo contra {titulo}\n{'':24}" + "".join(f"{nome:>13}" for nome, _ in colunas))
        for nome in quem:
            print(f"{guia.nome_de(nome):24}" + "".join(f"{conta(contas[nome]):>13}" for _, conta in colunas))


def narrar(simulador, deck, quem, nivel, duelos, campo, com):
    titulo, lista = deck
    print(f"{titulo} contra {guia.nome_de(quem)}, {NIVEIS[nivel]}. Depois de cada fase, os monstros com o ATK de agora (D: em defesa;\n"
          "?: virado) e, entre colchetes, o que está posto atrás.\n")
    contado = simulador.rodar(simulador.arquivo(lista), [quem], nivel, duelos, campo, {**com, "narra": 1})
    print("\n".join(contado[:-1]).replace("_", " "))
    vitorias = int(contado[-1].split("\t")[3])
    print(f"\nquem joga {'venceu' if vitorias else 'perdeu'}" if duelos == 1 else f"\nquem joga venceu {vitorias} de {duelos}")


def mostrar_custo(jogo, decks):
    print(f"{'vitórias para juntar (S/A por força)':40}{'1 carta':>9}{'3 cartas':>10}{'5 cartas':>10}")
    for titulo, lista in decks:
        contas = [custo(premios_por_forca(jogo), lista[0], n) for n in (1, 3, 5)]
        print(f"{titulo:40}{contas[0]:9.0f}{contas[1]:10.0f}{contas[2]:10.0f}")


def premios_por_forca(jogo):
    return {nome: tres["pow"] for nome, tres in jogo.premios_finais.items() if nome != gerar.VITRINE}


def mostrar_maos(jogo):
    print(f"{'de cada 100 primeiras mãos':32}{'vale fundir':>12}{'dá 2000+':>10}")

    def linha(titulo, contas):
        print(f"{titulo:32}{contas[0]:12.0f}{contas[1]:10.0f}")
    dos_temas = [(tema["nome"], maos(jogo, dos_iniciais(jogo, [tema]))) for tema in iniciais.TEMAS]
    for titulo, contas in dos_temas:
        linha("deck inicial " + titulo, contas)
    linha("os doze, na média", [sum(c[i] for _, c in dos_temas) / len(dos_temas) for i in (0, 1)])
    sorteio = random.Random(20261224)
    original = iniciais.do_disco(RAIZ, jogo.do_disco)
    linha("o deck inicial do disco", maos(jogo, [iniciais.tirar(original, sorteio) for _ in range(240)]))
    deles = [maos(jogo, do_adversario(jogo, nome), 1000) for nome in jogo.finais]
    linha("os adversários, na média", [sum(c[i] for c in deles) / len(deles) for i in (0, 1)])


# --- as regras (o ctest) ---------------------------------------------------------------

def conferir(simulador):
    """O que uma mudança não pode estragar sem ninguém ver. Os duelos são sempre os mesmos: um número só muda se um deck, uma
    carta ou a IA mudar. Se a mudança era para isso, o limite muda junto."""
    jogo, erros = simulador.jogo, []
    decks = {**dict(decks_pedidos(jogo, None)), "inicial": dos_iniciais(jogo)}

    def regra(texto, medida, de, ate):
        certo = de <= medida <= ate
        print(f"{'certo' if certo else 'ERRADO':7}{texto}: {medida:.1f}% (de {de} a {ate})")
        if not certo:
            erros.append(texto)

    def vitorias(deck, quem, nivel, duelos=1000):
        return simulador.medir([(deck, decks[deck])], quem, nivel, duelos)[deck]

    primeiros, chefes = ["Simon Muran", "Teana", "Jono"], ["DarkNite", "Nitemare"]
    ultimos = adversarios("últimos")
    regra("quem começa vence os três primeiros, no nível padrão", media(vitorias("inicial", primeiros, PADRAO).values()), 90, 100)
    regra("... e em Minha Dificuldade", media(vitorias("inicial", primeiros, MINHA).values()), 60, 90)
    regra("... e Shadi, sem ter juntado nada, no nível padrão", por_cento(vitorias("inicial", ["Shadi"], PADRAO)["Shadi"]), 5, 45)
    for nivel in (PADRAO, MINHA):
        contas = {nome: vitorias(nome, ultimos, nivel) for nome in decks}
        dos_chefes = {nome: media(c[chefe] for chefe in chefes) for nome, c in contas.items()}
        regra(f"{NIVEIS[nivel]}: o melhor deck contra DarkNite e Nitemare", max(dos_chefes.values()), 50, 72)
        regra(f"{NIVEIS[nivel]}: o quanto o dos três dragões passa do melhor sem dragões",
              dos_chefes["tres-meteoros"] - dos_chefes["magos-e-demonios"], -30, 2)
    minha = vitorias("meio-do-jogo", list(jogo.finais), MINHA, 400)
    no_primeiro = {nome: 100 * c.ele.no_primeiro / c.duelos for nome, c in minha.items()}
    regra("Minha Dificuldade: fundem no primeiro turno, na média", sum(no_primeiro.values()) / len(no_primeiro), 15, 27)
    regra("... e quem mais funde", max(no_primeiro.values()), 25, 55)
    escada = [media(vitorias("meio-do-jogo", ultimos + adversarios("magos"), nivel, 400).values()) for nivel in (PASSEIO, 2, 3, 4, 5)]
    degraus = [antes - depois for antes, depois in zip(escada, escada[1:])]
    regra("cada nível é mais difícil que o anterior; o menor degrau", min(degraus), .5, 40)
    return erros


def main():
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--nivel", default=str(PADRAO), help="o número ou o nome (padrão: Torneio KaibaCorp)")
    opcoes.add_argument("--contra", default="últimos", help="nomes, etapas ou todos, separados por vírgulas; etapas: " +
                        ", ".join(gerar.ETAPAS))
    opcoes.add_argument("--deck", action="append", default=[], help="de decks/, um arquivo, inicial ou inicial:Tema; pode repetir")
    opcoes.add_argument("--duelos", type=int, help="contra cada adversário (padrão: 4000)")
    opcoes.add_argument("--campo", type=int, choices=range(7), help="0 a 6; sem ele, o de cada duelo na história")
    opcoes.add_argument("--com", default="", metavar="CHAVE=N,...", help="habilidade, funde, truques, jogador (0 a 100), sorte")
    for nome, ajuda in (("detalhes", "mostra também o que cada um fez"), ("narrar", "conta um duelo, turno a turno"),
                        ("custo", "quantas vitórias custa juntar cada deck"), ("maos", "fusões na primeira mão"),
                        ("conferir", "só as regras de equilíbrio")):
        opcoes.add_argument(f"--{nome}", action="store_true", help=ajuda)
    opcoes = opcoes.parse_args()
    simulador = Simulador()
    if opcoes.conferir:
        erros = conferir(simulador)
        print(f"{len(erros)} regra(s) não vale(m) mais" if erros else "o equilíbrio continua o mesmo")
        return 1 if erros else 0
    if opcoes.maos:
        mostrar_maos(simulador.jogo)
        return 0
    decks = decks_pedidos(simulador.jogo, opcoes.deck)
    if opcoes.custo:
        mostrar_custo(simulador.jogo, [d for d in decks if len(d[1]) == 1])
        return 0
    com = dict(par.split("=") for par in opcoes.com.split(",") if par)
    nivel, quem = nivel_pedido(opcoes.nivel), adversarios(opcoes.contra)
    if opcoes.narrar:
        narrar(simulador, decks[0], quem[-1], nivel, opcoes.duelos or 1, opcoes.campo, com)
        return 0
    duelos = opcoes.duelos or 4000
    medidas = simulador.medir(decks, quem, nivel, duelos, opcoes.campo, com)
    print(f"{NIVEIS[nivel]}: em quantos de cada 100 duelos quem joga vence ({duelos} contra cada um)\n")
    mostrar_vitorias(medidas, quem)
    if opcoes.detalhes:
        mostrar_detalhes(medidas, quem)
    return 0


if __name__ == "__main__":
    sys.exit(main())
