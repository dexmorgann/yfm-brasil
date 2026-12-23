#!/usr/bin/env python3
"""Confere o editor fácil (tools/pc/editor_facil) sem o disco do jogo:

    python3 tools/pc/editor_facil/testes/testar.py [--jogo tmp/pc/game32/memories-pc] [--guardar pasta] [--fotos]

- a página se monta;
- as contas dela (força, prêmios por raridade) dão o mesmo que o gerador do
  torneio (tools/pc/torneio/gerar.py);
- um mod com um pouco de tudo é escrito, lido de volta e continua igual, e os
  mods do projeto abrem nela sem perder nada (logica.js, que precisa do Node);
- o .zip abre fora do navegador, e o mod passa na conferência do editor
  avançado (tools/pc/fm_editor check) sobre um disco de mentira;
- num navegador, os caminhos da pessoa funcionam, no celular e no computador,
  e nenhuma tela sai torta (telas.js, se houver Playwright);
- com --jogo, o programa de verdade lê o mod sem reclamar de nada.

Sem o Node, sai com 77 (o ctest mostra o teste como pulado)."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(RAIZ / "tools/pc/torneio"), str(RAIZ / "tools/pc")]

import cartas_novas                          # noqa: E402
import gerar                                 # noqa: E402
import jogo_falso                            # noqa: E402
import montar                                # noqa: E402

PULADO = 77
DA_EDICAO = ("equilibrio", "cartas-novas", "grande-torneio", "decks-iniciais")


def fusoes_so_das_novas():
    return sorted(" + ".join([*sorted(nomes[:2]), nomes[2]]) for nomes in cartas_novas.FUSOES)


def casos():
    """Os decks e prêmios do gerador, com os números das cartas."""
    do_disco = gerar.ler_cartas()
    cartas, fusoes = gerar.com_novas(do_disco), gerar.ler_fusoes(do_disco)
    originais = gerar.ler_decks_originais()
    fichas = {**gerar.JOGO, **gerar.RIVAIS, **gerar.HISTORIA}
    decks = gerar.montar_decks(do_disco, fusoes, originais, gerar.JOGO, completar=True, novas=gerar.NOVAS_NO_JOGO)
    for nossos in (gerar.RIVAIS, gerar.HISTORIA):
        decks.update(gerar.montar_decks(cartas, gerar.herdar_fusoes(fusoes), originais, nossos, completar=False))
    com_numeros = lambda pesos: {cartas[nome]["id"]: peso for nome, peso in pesos.items()}
    lista = []
    for nome, deck in decks.items():
        premios = gerar.montar_premios(cartas, gerar.etapa(nome), deck)
        lista.append({"nome": nome, "deck": com_numeros(deck), "forca": gerar.melhor_da_mao(cartas, deck),
                      "etapa": gerar.etapa(nome), "noTorneio": nome in gerar.TORNEIO or nome in gerar.RIVAIS,
                      "premios": {qual: com_numeros(p) for qual, p in premios.items()}})
    return lista


def nas_telas(node, pagina, jogo, pasta, fotos):
    """Quantos erros há em usar a página num navegador."""
    (pasta / "pagina.html").write_text(pagina, encoding="utf-8")
    (pasta / "pontos.json").write_text(json.dumps(jogo_falso.disco(jogo, pasta / "disco.bin")))
    (pasta / "telas").mkdir(exist_ok=True)
    fim = subprocess.run([node, str(AQUI / "telas.js"), *(str(pasta / nome) for nome in ("pagina.html", "disco.bin", "pontos.json", "mod-cheio.zip", "telas")),
                          *(["fotos"] if fotos else [])]).returncode
    return 0 if fim == PULADO else fim


def no_jogo(programa, jogo, mod, pasta):
    """O programa de verdade, com os mods do projeto e este, no disco de mentira, até ter dito o que leu deles."""
    import test_launcher
    mods, nossos = pasta / "mods-do-jogo", [RAIZ / "mods" / nome for nome in DA_EDICAO]
    shutil.rmtree(mods, ignore_errors=True)
    for de in (*nossos, mod):
        shutil.copytree(de, mods / de.name)
    shutil.rmtree(pasta / "jogador", ignore_errors=True)
    (pasta / "jogador").mkdir()
    if not (pasta / "disco.bin").is_file():
        jogo_falso.disco(jogo, pasta / "disco.bin")
    manifesto = json.loads((mod / "mod.json").read_text(encoding="utf-8"))
    quem = manifesto["duelists"] + [json.loads(d.read_text(encoding="utf-8")) for d in sorted((RAIZ / "mods/grande-torneio/duelists").glob("*.json"))]
    novos, trocados = sum("copy" in d for d in quem), sum(":" not in d.get("replace", ":") for d in quem)
    todos = [manifesto, *(json.loads((m / "mod.json").read_text(encoding="utf-8")) for m in nossos)]
    esperado = [f"{len(todos)} mods found", f"rivals: {sum('campaign' in d for d in quem)} more rounds in the tournament",
                f"duelists: {novos} added, {trocados} replaced",
                f"tables: {sum(len(m.get('fusions', [])) for m in todos)} fusion rules, "
                f"{sum(len(e.get('add', [])) + len(e.get('remove', [])) + e.get('replace', False) for m in todos for e in m.get('equips', []))} equip rules",
                f"{sum(len(m.get('rituals', [])) for m in todos)} rituals", *(f" {c['replace']} " for c in manifesto["cards"])]
    with test_launcher.Screen() as tela:
        ambiente = {nome: valor for nome, valor in os.environ.items() if not nome.startswith("MEMORIES_")}
        ambiente.update(test_launcher.graphics(pasta), DISPLAY=tela.name, SDL_AUDIODRIVER="dummy", LIBGL_ALWAYS_SOFTWARE="1",
                        MEMORIES_USER_DIR=str(pasta / "jogador"), MEMORIES_MODS_DIR=str(mods), MEMORIES_LAUNCHER="0", MEMORIES_TRACE="mods",
                        MEMORIES_NO_MONITOR="1", MEMORIES_DISC=str(pasta / "disco.bin"))
        with open(pasta / "programa.txt", "w+b") as saida:
            jogando = subprocess.Popen([programa.resolve(), jogo / "SLUS_014.11"], env=ambiente, cwd=pasta, stdout=subprocess.DEVNULL, stderr=saida)
            disse, ate = "", time.monotonic() + 30
            while time.monotonic() < ate and jogando.poll() is None and not all(frase in disse for frase in esperado):
                time.sleep(.2)
                disse = (pasta / "programa.txt").read_text(encoding="utf-8", errors="replace")
            time.sleep(1)          # o que ainda tiver a reclamar
            jogando.kill()
            jogando.wait()
    disse = (pasta / "programa.txt").read_text(encoding="utf-8", errors="replace")
    erros = [f"o programa não disse: {frase}" for frase in esperado if frase not in disse]
    erros += [f"o programa reclamou: {linha}" for linha in re.findall(rf"memories-pc: mod {mod.name}: .*", disse)]
    for erro in erros:
        print("ERRADO ", erro)
    print(f"no jogo: {len(esperado)} coisas conferidas, {len(erros)} erradas")
    return len(erros)


def main():
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--guardar", type=Path, help="deixa aqui os mods gerados e o disco de mentira")
    opcoes.add_argument("--jogo", type=Path, help="o programa do jogo, para ele também ler o mod")
    opcoes.add_argument("--fotos", action="store_true", help="com --guardar, uma foto de cada tela, em telas/")
    opcoes = opcoes.parse_args()
    node = shutil.which("node")
    if not node:
        print("sem o Node: a lógica da página não foi conferida")
        return PULADO
    with tempfile.TemporaryDirectory() as temporaria:
        pasta = (opcoes.guardar or Path(temporaria)).resolve()
        pasta.mkdir(parents=True, exist_ok=True)
        pagina = montar.montar()
        if "/*DADOS*/" in pagina or not pagina.startswith("<!DOCTYPE html>"):
            sys.exit("a página não se montou")
        (pasta / "dados.json").write_text(json.dumps(montar.dados(), ensure_ascii=False), encoding="utf-8")
        mods = sorted(str(m.parent) for m in (RAIZ / "mods").glob("*/mod.json"))
        lista = casos()
        # A lista leva junto as pastas dos mods do projeto.
        (pasta / "casos.json").write_text(json.dumps({"casos": lista, "mods": mods, "fusoes": fusoes_so_das_novas()},
                                                      ensure_ascii=False), encoding="utf-8")
        erros = subprocess.run([node, str(AQUI / "logica.js"), str(pasta / "dados.json"), str(pasta / "casos.json"), str(pasta)]).returncode
        with zipfile.ZipFile(pasta / "mod-cheio.zip") as z:
            if z.testzip():
                print("ERRADO  o .zip tem um arquivo estragado:", z.testzip())
                erros += 1
            z.extractall(pasta / "mods")
        jogo = jogo_falso.escrever(pasta / "jogo")
        r = subprocess.run([sys.executable, "-B", str(RAIZ / "tools/pc/fm_editor"), "check", str(pasta / "mods/mod-cheio"), "--game", str(jogo)],
                           capture_output=True, text=True)
        print(r.stdout + r.stderr.strip())
        if r.returncode:
            erros += 1
        erros += nas_telas(node, pagina, jogo, pasta, opcoes.fotos)
        if opcoes.jogo:
            erros += no_jogo(opcoes.jogo, jogo, pasta / "mods/mod-cheio", pasta)
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
