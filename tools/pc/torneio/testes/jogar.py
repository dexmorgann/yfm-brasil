#!/usr/bin/env python3
"""Joga o Torneio KaibaCorp no programa de verdade, sem janela e sem o disco do jogo, e confere o que acontece:

    python3 tools/pc/torneio/testes/jogar.py [tmp/pc/game32/memories-pc] [--so tudo] [--guardar pasta]

- tudo: do primeiro ao último duelo, cada adversário na sua vez (a ordem de mods/grande-torneio), com 8000 de vida,
  até a cena de depois do Kaiba;
- perder: perder para um adversário novo acaba o jogo, como para os do disco (a cena em que se perde deles é do disco);
- salvar: quem salva na loja, fecha o programa, abre de novo e carrega enfrenta o mesmo adversário que enfrentaria;
- livre: um adversário novo já vencido está na segunda página do Duelo Livre, dá as cartas da opção escolhida e o jogo
  volta para lá; um que ainda não apareceu fica trancado.

O disco é o de disco_de_mentira.py: figuras, sons e a história de verdade não passam por aqui. Quem manda no programa é
yfm_control.py, e cada duelo é ganho (ou perdido) zerando a vida de um lado: como os adversários jogam é com
tests/pc/ai_levels_test.c.

Com --celular, o disco leva o que o aplicativo do Android lê nele, e a prova livre, que olha variáveis só da versão do PC,
fica de fora. O programa pode ser um roteiro que abra o aplicativo com as variáveis MEMORIES_* que recebeu e encaminhe a
porta MEMORIES_CONTROL (adb forward)."""
import argparse
import concurrent.futures
import json
import os
import struct
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).parent), str(RAIZ / "tools/pc/editor_facil"), str(RAIZ / "tools/pc")]

import cenas_da_historia as cenas            # noqa: E402
import disco_de_mentira as mentira           # noqa: E402
import montar                                # noqa: E402
import yfm_control                           # noqa: E402

PULADO = 77
CAMPANHA, DUELO, MAPA, DUELO_LIVRE, FIM_DE_JOGO, CREDITOS = 2, 3, 5, 6, 12, 15      # src/game/main_modes.h
ESPERA_ESCOLHA = 0x0D                                        # o comando do roteiro que abre a loja (notes/torneio.md)
PRIMEIRO_NOVO, TEXTO_DO_AVISO = 40, 0x20
CARTAS = 5


def ordem():
    """Os números dos adversários, na ordem: cada novo vem antes do que a ficha dele diz."""
    fichas = [json.loads(f.read_text(encoding="utf-8")) for f in (RAIZ / "mods/grande-torneio/duelists").glob("*.json")]
    antes = {montar.DUELISTAS.index(f["campaign"]["before"]): f["slot"] for f in fichas}
    return [quem for do_disco in range(9, 18) for quem in (antes.get(do_disco), do_disco) if quem]


class Partida(yfm_control.Game):
    originais = False       # as variáveis nos endereços originais: o aplicativo do celular não traz a tabela delas

    def __init__(self, programa, pasta, paciencia):
        super().__init__(executable=programa, out=pasta, env={"MEMORIES_NO_MONITOR": "1", "MEMORIES_LAUNCHER": "0"},
                         settings={"language": 6, "card_drops": CARTAS, "skip_intro": 1}, command_timeout=paciencia, timeout=paciencia)

    def locate(self, where):
        return self.symbols[where] if self.originais and isinstance(where, str) else super().locate(where)

    def menu(self):
        self.wait_until(lambda g: g.resident("main_menu"), 4000, every=10, what="o menu")

    def comecar(self, codigo=0x1234567):
        """O torneio, desde a primeira cena, com um deck qualquer e este código de duelista."""
        self.menu()
        self.goto("debug")
        self.step(30)
        self.poke("gDuel_awPlayerDeck", struct.pack("<40H", *range(1, 41)))
        self.poke("gDuel_awPlayerDeck", struct.pack("<I", codigo), 0x334)
        self.poke("gCampaignSceneIndex", bytes([cenas.PRIMEIRA_LOJA]))
        self.poke("gMain_bActiveModeState", bytes([CAMPANHA]))
        self.wait_until(lambda g: g.mode() == CAMPANHA, 600, what="a campanha")

    def na_loja(self):
        """A loja está aberta, à espera da escolha."""
        palavra = self.u16("gScript_wCommandWord")
        return self.mode() == CAMPANHA and palavra & 0x1F == ESPERA_ESCOLHA and palavra & 0x6080 == 0x4000

    def passar_fala(self):
        palavra = self.u16("gScript_wCommandWord")
        if palavra & 0x1F == ESPERA_ESCOLHA and palavra != 0x800D:
            self.step(4)                                     # a loja se abrindo ou se fechando
        else:
            self.press("cross", hold=3, after=9)

    def ate_a_loja(self):
        for _ in range(600):
            if self.na_loja():
                return
            self.passar_fala()
        raise RuntimeError("não chegou à loja")

    def ate_o_duelo(self):
        """Segue pela última escolha da loja e pelas falas; o adversário, ou None se o torneio acabou."""
        for _ in range(900):
            if self.mode() == DUELO:
                return self.u8("gDuel_bOpponentID")
            if self.mode() == FIM_DE_JOGO or self.acabou():
                return None
            if self.na_loja():
                while self.u8("gDialog_bChoice") < self.u8("gDialog_bChoiceCount") - 1:
                    self.press("down", hold=3, after=6)
                self.press("cross", hold=3, after=8)
            else:
                self.passar_fala()
        raise RuntimeError(f"parou no modo {self.mode()}, cena {self.u8('gCampaignSceneIndex'):02X}")

    def acabou(self):
        return self.mode() == CAMPANHA and self.u8("gCampaignSceneIndex") == cenas.VENCEU_O_KAIBA

    def duelar(self, vencer=True):
        """Joga um monstro com a vida de um lado em zero, e passa tudo até sair do duelo. A vida com que ele começou. (O disco
        de mentira não tem as animações das mágicas, e a do Dark Hole nunca acabaria.)"""
        self.duel_ready()
        vida = self.duel()[1]["lp"]
        self.poke("gDuel_aSideStates", struct.pack("<HH", 0, 0), (yfm_control.SIDE_SIZE if vencer else 0) + 0x12)
        self.play_card(next(i for i, carta in enumerate(self.duel()[0]["hand"]) if carta and carta["attack"]))
        for i in range(1500):
            if self.mode() != DUELO:
                return vida
            if i % 6:
                self.step(4)
            else:
                self.press("cross", hold=3, after=1)
        raise RuntimeError("o duelo não acaba")


def confere(erros, o_que, veio, esperado):
    if veio != esperado:
        erros.append(f"{o_que}: veio {veio}, esperado {esperado}")


def tudo(abrir, pasta):
    erros, veio = [], []
    with abrir(pasta) as g:
        g.comecar()
        while (quem := g.ate_o_duelo()) is not None and len(veio) < 2 * len(ordem()):
            veio.append(quem)
            confere(erros, f"a vida do adversário {quem}", g.duelar(), 8000)
        confere(erros, "o torneio acabou bem", g.acabou(), True)
    confere(erros, "a ordem", veio, ordem())
    return erros, f"{len(veio)} duelos"


def perder(abrir, pasta, rodada):
    erros = []
    with abrir(pasta) as g:
        g.comecar()
        for r in range(1, rodada + 1):
            quem = g.ate_o_duelo()
            g.duelar(vencer=r < rodada)
        g.ate_o_duelo()
        confere(erros, f"depois de perder para o adversário {quem}, o modo", g.mode(), FIM_DE_JOGO)
    return erros, f"perdeu na rodada {rodada}, para o adversário {quem}"


def salvar(abrir, pasta, vitorias):
    erros = []
    with abrir(pasta) as g:
        g.comecar(codigo=0x1234567 + vitorias)
        for _ in range(vitorias):
            g.ate_o_duelo()
            g.duelar()
        g.ate_a_loja()
        for _ in range(9):                                   # a primeira escolha é salvar; depois, as perguntas do cartão
            g.press("cross", hold=3, after=30)
            if list((pasta / "user/duelists").glob("*.txt")):
                break
        else:
            erros.append("não salvou")
    with abrir(pasta) as g:
        g.menu()
        g.goto("title")
        g.step(60)
        for _ in range(20):
            if g.u8("gMainMenu_bShadeLevel"):
                break
            g.press("start", hold=4, after=26)
        g.step(90)
        g.press("down", hold=4, after=30)                    # Continuar
        for _ in range(14):
            if g.mode() == CAMPANHA:
                break
            g.press("cross", hold=4, after=50)
        quem = g.ate_o_duelo()
    confere(erros, f"salvo depois de {vitorias} vitórias, o próximo", quem, ordem()[vitorias])
    return erros, f"salvou depois de {vitorias}; carregado, o próximo é o {quem}"


def livre(abrir, pasta):
    """Vence até a Téa, a segunda dos novos, e a enfrenta no Duelo Livre."""
    erros, novos = [], [quem for quem in ordem() if quem >= PRIMEIRO_NOVO]
    with abrir(pasta) as g:
        g.comecar()
        while g.ate_o_duelo() != novos[1]:
            g.duelar()
        g.duelar()
        g.goto("free_duel")
        g.step(120)
        for _ in range(12):
            if not g.u8("gFreeDuel_bScreenFlags") & TEXTO_DO_AVISO:
                break
            g.press("cross", hold=3, after=20)
        for _ in range(8):
            if g.u32("gFreeDuel_nPage") == 1:
                break
            g.press("r1", hold=6, after=40)
        abertos = g.peek("gFreeDuel_abExtraAvailable", len(novos), PRIMEIRO_NOVO)
        confere(erros, "os adversários novos abertos no Duelo Livre", [PRIMEIRO_NOVO + i for i, sim in enumerate(abertos) if sim], novos[:2])
        g.press("right", hold=4, after=30)
        for _ in range(20):
            g.press("cross", hold=4, after=50)
            if g.mode() == DUELO:
                break
        confere(erros, "o adversário do Duelo Livre", g.u8("gDuel_bOpponentID"), novos[1])
        antes = sum(g.state()["chest"].values())
        g.duelar()
        g.step(200)
        ganhou = sum(g.state()["chest"].values()) - antes
        confere(erros, "as cartas ganhas", ganhou, CARTAS)
        confere(erros, "depois do Duelo Livre, o modo", g.mode(), DUELO_LIVRE)
    return erros, f"venceu o {novos[1]} de novo e ganhou {ganhou} cartas"


# Perde na rodada 1 e na 3, dos novos; salva antes de um do disco, de um novo, no meio e perto do fim.
PROVAS = {"tudo": [(tudo,)], "perder": [(perder, 1), (perder, 3)], "salvar": [(salvar, v) for v in (1, 2, 5, 12)], "livre": [(livre,)]}


def main():
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("programa", nargs="?", type=Path, default=RAIZ / "tmp/pc/game32/memories-pc")
    opcoes.add_argument("--so", choices=PROVAS, action="append", help="só esta prova (pode repetir)")
    opcoes.add_argument("--guardar", type=Path, help="deixa aqui o disco, os saves e o que o programa disse")
    opcoes.add_argument("--de-uma-vez", type=int, default=max(1, min(4, os.cpu_count() or 1)), metavar="N", help="quantas partidas ao mesmo tempo")
    opcoes.add_argument("--paciencia", type=float, default=120, metavar="S", help="segundos que um comando pode levar")
    opcoes.add_argument("--celular", action="store_true", help="para o aplicativo do Android (leia acima)")
    opcoes = opcoes.parse_args()
    if not opcoes.programa.is_file():
        print(f"sem {opcoes.programa} (python3 tools/pc/build_game32.py): o torneio não foi jogado")
        return PULADO
    erros = 0
    with tempfile.TemporaryDirectory() as temporaria:
        pasta = (opcoes.guardar or Path(temporaria)).resolve()
        pasta.mkdir(parents=True, exist_ok=True)
        mentira.montar(opcoes.celular).gravar(pasta / "disco.bin")
        os.environ["MEMORIES_DISC"] = str(pasta / "disco.bin")
        Partida.originais = opcoes.celular

        def abrir(onde):
            return Partida(opcoes.programa, onde, opcoes.paciencia)

        def provar(prova, *valores):
            comeco = time.monotonic()
            onde = pasta / "-".join([prova.__name__, *map(str, valores)])
            try:
                return onde.name, *prova(abrir, onde, *valores), time.monotonic() - comeco
            except Exception as erro:                        # o que houver, com o nome da prova; as outras seguem
                return onde.name, [f"{type(erro).__name__}: {erro}"], "parou", time.monotonic() - comeco

        with concurrent.futures.ThreadPoolExecutor(opcoes.de_uma_vez) as fila:
            quais = opcoes.so or [nome for nome in PROVAS if nome != "livre" or not opcoes.celular]
            pedidos = [fila.submit(provar, *p) for nome in quais for p in PROVAS[nome]]
            for pedido in concurrent.futures.as_completed(pedidos):
                nome, os_erros, resumo, segundos = pedido.result()
                print(f"{'ERRADO' if os_erros else 'certo '}  {nome}: {resumo} ({segundos:.0f} s)", flush=True)
                for erro in os_erros:
                    print("        ", erro, flush=True)
                erros += len(os_erros)
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
