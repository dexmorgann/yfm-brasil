#!/usr/bin/env python3
"""Joga a história e o Torneio KaibaCorp no programa de verdade, sem janela e sem o disco do jogo, e confere o que acontece:

    python3 tools/pc/torneio/testes/jogar.py [tmp/pc/game32/memories-pc] [--so tudo] [--guardar pasta]

- historia: um jogo novo, do título aos créditos, com cada cena nova na sua hora (historia.py): quem aceita todos os
  convites, em português, e quem recusa, perde e tenta de novo, em inglês e pelo outro caminho até o fim;
- do_disco: com a opção "Cenas novas na história" desligada, a história do disco, sem o atalho do começo, com os 18 do torneio;
- abertura: nenhuma resposta do começo pula o Egito e vai direto ao torneio;
- decks: jogos novos começam com decks iniciais de temas diferentes, cada um com uma carta nova;
- desfecho: perder um duelo obrigatório dos novos na história acaba o jogo, como os do disco;
- retratos: cada um fala com o próprio rosto, também o guarda do palácio, cujo lugar as cenas novas usam antes dele;
- outro_mod: as cenas de um mod de fora, que ninguém desta edição escreveu, são contadas como o guia diz;
- estado: um estado salvo no meio de um convite, ou no duelo dele, continua em outra execução do programa;
- idiomas: nos idiomas sem tradução das cenas novas, elas vêm em inglês e o texto do disco segue delas;
- tudo: do primeiro ao último duelo do torneio, cada adversário na sua vez (a ordem de mods/grande-torneio), com 8000 de
  vida, até a cena de depois do Kaiba;
- perder: perder para um adversário novo acaba o jogo, como para os do disco (a cena em que se perde deles é do disco);
- salvar: quem salva na loja, fecha o programa, abre de novo e carrega enfrenta o mesmo adversário que enfrentaria;
- parada: em cada duelo do fim em que agora se pode voltar à cidade, quem volta salva, fecha o programa, abre de novo, acha no
  Duelo Livre quem acabou de vencer, duela com ele outra vez e segue a história de onde parou;
- santuario: cada um dos cinco que esperam à entrada dos santuários, com o guarda e com o santuário vazio: voltar, passar por
  ele, perder e vencer;
- livre: um adversário novo já vencido está na segunda página do Duelo Livre, dá as cartas da opção escolhida e o jogo
  volta para lá; um que ainda não apareceu fica trancado;
- zerada: com a história no fim, todos os personagens que ela traz estão no Duelo Livre;
- versoes: quem só existe no Duelo Livre (o Joey, a Mai e o Kaiba da Batalha da Cidade) aparece com as vitórias que pede;
- desligar: cada um dos quatro mods da edição pode ser desligado sozinho, e um jogo novo começa do mesmo jeito;
- cartas: os rituais, equipamentos, mágicas, armadilhas e monstros novos que fazem alguma coisa fazem o que dizem
  (cartas_no_duelo.py);
- efeitos: um duelo só com um pouco de tudo o que "cartas" confere, para caber também no celular.

Em todas, o programa não pode ter nenhuma queixa dos mods que vêm com ele.

O disco é o de disco_de_mentira.py: figuras, sons e a história de verdade não passam por aqui. Quem manda no programa é
yfm_control.py, e cada duelo é ganho (ou perdido) zerando a vida de um lado: como os adversários jogam é com
tests/pc/ai_levels_test.c.

Com --celular, o disco leva o que o aplicativo do Android (e o do iPhone) lê nele, e as provas que olham variáveis só da
versão do PC ou o registro do programa (NO_PC) ficam de fora. O programa pode ser um roteiro que abra o aplicativo com as
variáveis MEMORIES_* que recebeu e encaminhe a porta MEMORIES_CONTROL (adb forward; o do simulador do iPhone é o de
tools/pc/test_ios_simulator.py). Com --disco, o disco de mentira vem pronto de outra máquina: montar o do celular pede a
versão de 32 bits compilada."""
import argparse
import concurrent.futures
import json
import os
import re
import struct
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).parent), str(RAIZ / "tools/pc/editor_facil"), str(RAIZ / "tools/pc")]

import cartas_no_duelo                       # noqa: E402
import cenas_da_historia as cenas            # noqa: E402
import disco_de_mentira as mentira           # noqa: E402
import historia                              # noqa: E402
import montar                                # noqa: E402
import yfm_control                           # noqa: E402

PULADO = 77
CAMPANHA, DUELO, MAPA, DUELO_LIVRE, FIM_DE_JOGO, CREDITOS = 2, 3, 5, 6, 12, 15      # src/game/main_modes.h
ESPERA_ESCOLHA = 0x0D                                        # o comando do roteiro que abre a loja (notes/torneio.md)
PRIMEIRO_NOVO, TEXTO_DO_AVISO = 40, 0x20
COLUNAS_DO_LIVRE = 5
HISTORIA_NO_MENU = 5                                         # MAIN_MENU_SELECTION_CAMPAIGN; a de baixo é o Duelo Livre
NOME_DO_JOGADOR = 0x801B125A                                 # onde os textos o leem
CARTAS = 5
DA_EDICAO = ("cartas-novas", "decks-iniciais", "equilibrio", "grande-torneio")
PLACAR = 0x51C                                               # as vitórias e derrotas dos do disco, a partir do deck


def fichas():
    """Os adversários novos: {nome do arquivo: o que ele diz}."""
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (RAIZ / "mods/grande-torneio/duelists").glob("*.json")}


def ordem():
    """Os números dos adversários do torneio, na ordem: cada novo vem antes do que a ficha dele diz."""
    antes = {montar.DUELISTAS.index(f["campaign"]["before"]): f["slot"] for f in fichas().values() if "campaign" in f}
    return [quem for do_disco in range(9, 18) for quem in (antes.get(do_disco), do_disco) if quem]


def com_visitas():
    """A mesma ordem, com quem uma cena nova da história traz à loja antes de uma rodada, e que duela com quem aceita."""
    saida, numeros = ordem(), {chave: f["slot"] for chave, f in fichas().items()}
    cenas_novas = json.loads((RAIZ / "mods/grande-torneio/story/scenes.json").read_text(encoding="utf-8"))["scenes"]
    for cena in cenas_novas:
        antes = cena.get("before", [])
        lojas = [int(t, 0) for t in (antes if isinstance(antes, list) else [antes]) if int(t, 0) in cenas.LOJAS]
        if lojas and "won" in cena and not cena["id"].endswith("-volta"):
            primeiro_da_rodada = 2 * cenas.LOJAS.index(lojas[0])
            saida.insert(saida.index(ordem()[primeiro_da_rodada]), numeros[cena["id"]])
    return saida


class Partida(yfm_control.Game):
    originais = False       # as variáveis nos endereços originais: o aplicativo do celular não traz a tabela delas
    RESPOSTA, PAGINA = 1, 4  # o que uma fala espera (gTextBox_apfnStateCallbacks, src/game/duel_effect_text.c)
    lido = 0                # até onde o registro do programa já foi lido (historia.contadas); o do iPhone começa vazio

    def __init__(self, programa, pasta, paciencia, idioma=6, desligado=None, opcoes=None, dificuldade=0):
        """`desligado` é um mod que fica de fora; `opcoes`, os ajustes de cada mod: {mod: {ajuste: valor}}; `dificuldade`,
        o nível (src/pc/cards/ai_levels.h)."""
        ambiente = {"MEMORIES_NO_MONITOR": "1", "MEMORIES_LAUNCHER": "0", "MEMORIES_TRACE": "mods"}
        ambiente |= {f"{mod}_{ajuste}": valor for mod, dele in (opcoes or {}).items() for ajuste, valor in dele.items()}
        if desligado:
            ambiente[desligado] = 0
        ambiente = {chave if chave.startswith("MEMORIES_") else "MEMORIES_MOD_" + chave.upper().replace("-", "_"): str(valor)
                    for chave, valor in ambiente.items()}
        self.no_escuro = []                                  # as falas que esperaram o jogador com a tela apagada
        registro = Path(pasta) / "game.log"                  # o de outra partida na mesma pasta continua nele
        self.lido = registro.stat().st_size if registro.is_file() else 0
        super().__init__(executable=programa, out=pasta, env=ambiente,
                         settings={"language": idioma, "card_drops": CARTAS, "skip_intro": 1, "difficulty": dificuldade},
                         command_timeout=paciencia, timeout=paciencia)

    def locate(self, where):
        return self.symbols[where] if self.originais and isinstance(where, str) else super().locate(where)

    def menu(self):
        self.wait_until(lambda g: g.resident("main_menu"), 4000, every=10, what="o menu")

    def marcar(self, n, sim=True):
        """Põe ou tira uma marca da história."""
        byte, bit = historia.SELOS + (n >> 3), 0x80 >> (n & 7)
        antes = self.u8("gDuel_awPlayerDeck", byte)
        self.poke("gDuel_awPlayerDeck", bytes([antes | bit if sim else antes & ~bit]), byte)

    def comecar(self, codigo=0x1234567, cena=cenas.PRIMEIRA_LOJA, marcas=()):
        """O torneio, desde a primeira cena (ou desde outra), com um deck e um nome quaisquer e este código de duelista."""
        self.menu()
        self.goto("debug")
        self.step(30)
        self.poke("gDuel_awPlayerDeck", struct.pack("<40H", *range(1, 41)))
        self.poke("gDuel_awPlayerDeck", struct.pack("<I", codigo), 0x334)
        self.poke(NOME_DO_JOGADOR, bytes([20, 21, 22, 0xFF]))
        for n in marcas:
            self.marcar(n)
        self.poke("gCampaignSceneIndex", bytes([cena]))
        self.poke("gMain_bActiveModeState", bytes([CAMPANHA]))
        self.wait_until(lambda g: g.mode() == CAMPANHA, 600, what="a campanha")

    def na_loja(self):
        """A loja está aberta, à espera da escolha."""
        palavra = self.u16("gScript_wCommandWord")
        return self.mode() == CAMPANHA and palavra & 0x1F == ESPERA_ESCOLHA and palavra & 0x6080 == 0x4000

    def espera(self):
        """O que a fala aberta espera do jogador: RESPOSTA, PAGINA ou outra coisa."""
        return self.u8("gText_aChannels", 0x51) & 0x1F

    def passar_fala(self):
        if not self.originais and self.espera() in (self.RESPOSTA, self.PAGINA):
            nivel, vai_a, como = self.peek("gFade_State", 3, 4)              # FadeTransitionState (src/ygo_types.h)
            fala = f"{self.u16('gText_aChannels', 0x36):04X} (cena {self.u8('gCampaignSceneIndex'):02X})"
            if nivel != 0xFF and not (como & 0x80 and vai_a == 0xFF) and fala not in self.no_escuro:
                self.no_escuro.append(fala)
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

    def ate_o_do_torneio(self):
        """O próximo adversário do torneio: os duelos que as cenas novas trazem à loja, no caminho, são ganhos."""
        while (quem := self.ate_o_duelo()) is not None and quem not in ordem():
            self.duelar()
        return quem

    def gravar(self):
        """Na loja, a primeira escolha é salvar; depois, as perguntas do cartão. Se o arquivo do save foi mesmo escrito."""
        def salvos():
            return {f: f.stat().st_mtime_ns for f in (self.out / "user/saves").glob("*.sav")}
        self.ate_a_loja()
        antes = salvos()
        for _ in range(9):
            self.press("cross", hold=3, after=30)
            if salvos() != antes:
                return True
        return False

    def carregar(self, para=CAMPANHA):
        """Do título, com o programa recém-aberto: Continuar, o cartão e, no menu que se abre, a história ou o Duelo Livre."""
        self.menu()
        self.goto("title")
        self.step(60)
        for _ in range(20):
            if self.u8("gMainMenu_bShadeLevel"):
                break
            self.press("start", hold=4, after=26)
        self.step(90)
        self.press("down", hold=4, after=30)                 # Continuar
        for _ in range(14):
            if self.u8("gMain_bMenuID") >= HISTORIA_NO_MENU:
                break
            self.press("cross", hold=4, after=50)
        self.do_menu(para)

    def do_menu(self, para):
        """Do menu de quem já carregou o jogo para a história ou para o Duelo Livre."""
        self.wait_until(lambda g: g.resident("main_menu"), 900, every=10, what="o menu")
        self.step(90)
        quer = HISTORIA_NO_MENU + (para == DUELO_LIVRE)
        for _ in range(12):
            if self.u8("gMain_bMenuID") == quer:
                break
            self.press("down" if self.u8("gMain_bMenuID") < quer else "up", hold=4, after=30)
        for _ in range(6):
            if self.mode() == para:
                return
            self.press("cross", hold=4, after=50)
        raise RuntimeError(f"o menu parou na opção {self.u8('gMain_bMenuID')}, no modo {self.mode()}")

    def fechar_aviso(self):
        """O texto com que o Duelo Livre às vezes se abre."""
        self.step(120)
        for _ in range(12):
            if not self.u8("gFreeDuel_bScreenFlags") & TEXTO_DO_AVISO:
                break
            self.press("cross", hold=3, after=20)

    def no_livre(self, quem):
        """No Duelo Livre, um duelo contra este do disco, vencido, e a volta à tela. O placar dele."""
        self.fechar_aviso()
        for botao, vezes in ("right", quem % COLUNAS_DO_LIVRE), ("down", quem // COLUNAS_DO_LIVRE):
            for _ in range(vezes):
                self.press(botao, hold=4, after=30)
        for _ in range(20):
            self.press("cross", hold=4, after=50)
            if self.mode() == DUELO:
                break
        contra = self.u8("gDuel_bOpponentID")
        self.duelar()
        self.wait_until(lambda g: g.mode() == DUELO_LIVRE, 900, every=10, what="a volta ao Duelo Livre")
        self.step(200)
        return contra, self.u16("gDuel_awPlayerDeck", PLACAR + 4 * quem)

    def no_bau(self):
        """Quantas cartas o jogador tem fora do deck: as do disco e as que os mods trazem, que ficam noutra tabela."""
        novas = self.u32("gCard_nCount") - yfm_control.CARDS
        return sum(self.state()["chest"].values()) + sum(self.peek("gCard_abExtraChest", novas, yfm_control.CARDS + 1))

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
        while (quem := g.ate_o_duelo()) is not None and len(veio) < 2 * len(com_visitas()):
            veio.append(quem)
            confere(erros, f"a vida do adversário {quem}", g.duelar(), 8000)
        confere(erros, "o torneio acabou bem", g.acabou(), True)
    confere(erros, "a ordem", veio, com_visitas())
    return erros, f"{len(veio)} duelos"


def perder(abrir, pasta, rodada):
    erros = []
    with abrir(pasta) as g:
        g.comecar()
        for r in range(1, rodada + 1):
            quem = g.ate_o_do_torneio()
            g.duelar(vencer=r < rodada)
        g.ate_o_duelo()
        confere(erros, f"depois de perder para o adversário {quem}, o modo", g.mode(), FIM_DE_JOGO)
    return erros, f"perdeu na rodada {rodada}, para o adversário {quem}"


def salvar(abrir, pasta, vitorias):
    erros = []
    with abrir(pasta) as g:
        g.comecar(codigo=0x1234567 + vitorias)
        for _ in range(vitorias):
            g.ate_o_do_torneio()
            g.duelar()
        if not g.gravar():
            erros.append("não salvou")
    with abrir(pasta) as g:
        g.carregar()
        quem = g.ate_o_duelo()                               # nem as visitas já feitas voltam
    confere(erros, f"salvo depois de {vitorias} vitórias, o próximo", quem, ordem()[vitorias])
    return erros, f"salvou depois de {vitorias}; carregado, o próximo é o {quem}"


def livre(abrir, pasta):
    """Vence até a Téa, a segunda dos novos, e a enfrenta no Duelo Livre."""
    erros, novos, vencidos = [], [quem for quem in ordem() if quem >= PRIMEIRO_NOVO], []
    with abrir(pasta) as g:
        g.comecar()
        while novos[1] not in vencidos:
            vencidos.append(g.ate_o_duelo())
            g.duelar()
        g.goto("free_duel")
        g.fechar_aviso()
        for _ in range(8):
            if g.u32("gFreeDuel_nPage") == 1:
                break
            g.press("r1", hold=6, after=40)
        abertos = g.peek("gFreeDuel_abExtraAvailable", len(fichas()), PRIMEIRO_NOVO)
        confere(erros, "os adversários novos abertos no Duelo Livre", [PRIMEIRO_NOVO + i for i, sim in enumerate(abertos) if sim],
                sorted(quem for quem in vencidos if quem >= PRIMEIRO_NOVO))
        g.press("right", hold=4, after=30)
        for _ in range(20):
            g.press("cross", hold=4, after=50)
            if g.mode() == DUELO:
                break
        confere(erros, "o adversário do Duelo Livre", g.u8("gDuel_bOpponentID"), novos[1])
        antes = g.no_bau()
        g.duelar()
        g.step(200)
        ganhou = g.no_bau() - antes
        confere(erros, "as cartas ganhas", ganhou, CARTAS)
        confere(erros, "depois do Duelo Livre, o modo", g.mode(), DUELO_LIVRE)
    return erros, f"venceu o {novos[1]} de novo e ganhou {ganhou} cartas"


def versoes(abrir, pasta):
    """Cada um que o Duelo Livre abre por vitórias sobre outro (os da Batalha da Cidade) entra com as que pede, e nem uma antes,
    e só depois da volta ao Egito."""
    erros, todos = [], fichas()
    pedem = {f["slot"]: (f["unlock"]["beat"], f["unlock"]["wins"]) for f in todos.values() if "unlock" in f}
    voltou, = {f["unlock"]["story"] for f in todos.values() if "unlock" in f}
    with abrir(pasta) as g:
        g.comecar()
        g.step(60)
        for falta, no_egito, esperados in ((0, False, []), (1, True, []), (0, True, sorted(pedem))):
            g.marcar(voltou, no_egito)
            for quem, vitorias in pedem.values():
                if (nosso := quem.split(":")[-1]) in todos:
                    onde = "gFreeDuel_aExtraRecords", 4 * todos[nosso]["slot"]
                else:
                    onde = "gDuel_awPlayerDeck", PLACAR + 4 * montar.DUELISTAS.index(quem)
                g.poke(onde[0], struct.pack("<H", vitorias - falta), onde[1])
            g.goto("debug")
            g.step(30)
            g.goto("free_duel")
            g.step(120)
            confere(erros, f"abertos com {'uma vitória a menos' if falta else 'as vitórias pedidas'}, {'depois' if no_egito else 'antes'} da volta",
                    [quem for quem in sorted(pedem) if g.u8("gFreeDuel_abExtraAvailable", quem)], esperados)
    return erros, " e ".join(f"{historia.quem_e(quem)} com {n} sobre {sobre}" for quem, (sobre, n) in sorted(pedem.items()))


def desligar(abrir, pasta, mod):
    """Cada mod nosso pode ser desligado sozinho: um jogo novo começa com um deck que vale, e só quem cita as cartas novas se
    queixa da falta delas, uma vez cada."""
    import iniciais
    erros = []
    with abrir(pasta, desligado=mod) as g:
        historia.novo_jogo(g)
        deck = struct.unpack("<40H", g.peek("gDuel_awPlayerDeck", 80))
        if min(deck) < 1 or max(map(deck.count, deck)) > 3:
            erros.append(f"o deck inicial não vale: {sorted(deck)}")
        novas = sum(carta > 722 for carta in deck)
        confere(erros, "cartas novas no deck inicial", novas,
                0 if mod in ("cartas-novas", "decks-iniciais") else 1 + iniciais.MAIS_NOVAS)
    ditas = re.findall(r"^memories-pc: mod (\S+): (.*)", Path(g.log_path).read_text(encoding="utf-8", errors="replace"), re.M)
    confere(erros, "quem se queixou", sorted(quem for quem, _ in ditas),
            ["decks-iniciais", "grande-torneio"] if mod == "cartas-novas" else [])
    return erros, f"{len(ditas)} avisos, {novas} cartas novas no deck inicial"


# Perde na rodada 1 e na 3, dos novos; salva antes de um do disco, de um novo, no meio e perto do fim. As mais demoradas primeiro.
PROVAS = {
    "historia": [(historia.historia, rota) for rota in historia.ESPERADO], "do_disco": [(historia.do_disco,)],
    "tudo": [(tudo,)], "desfecho": [(historia.desfecho, quem) for quem in ("aknadin", "ladrao")],
    "retratos": [(historia.retratos,)], "outro_mod": [(historia.outro_mod,)], "estado": [(historia.estado,)],
    "idiomas": [(historia.idiomas, idioma) for idioma in (2, 3, 4, 5)],
    "parada": [(historia.parada, onde) for onde in historia.PARADAS],
    "santuario": [(historia.santuario, quem) for quem in historia.FORASTEIROS],
    "salvar": [(salvar, v) for v in (12, 5, 2, 1)], "abertura": [(historia.abertura, qual) for qual in historia.ABERTURAS],
    "decks": [(historia.decks, 9)], "livre": [(livre,)], "zerada": [(historia.zerada,)],
    "versoes": [(versoes,)], "perder": [(perder, 3), (perder, 1)], "desligar": [(desligar, mod) for mod in DA_EDICAO], "cartas": cartas_no_duelo.PROVAS,
    "efeitos": [(cartas_no_duelo.efeitos,)]}
NO_PC = ("historia", "do_disco", "desfecho", "retratos", "outro_mod", "estado", "parada", "santuario", "idiomas", "abertura",
         "decks", "livre", "zerada", "versoes", "desligar", "cartas")


def queixas(pasta):
    """O que o programa disse de errado nos mods, nos registros das partidas desta pasta."""
    ditas = set()
    for registro in pasta.rglob("game.log"):
        ditas |= set(re.findall(r"^memories-pc: mod .*", registro.read_text(encoding="utf-8", errors="replace"), re.M))
    return [f"o programa se queixou: {dita}" for dita in sorted(ditas)[:5]]


def main():
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("programa", nargs="?", type=Path, default=RAIZ / "tmp/pc/game32/memories-pc")
    opcoes.add_argument("--so", choices=PROVAS, action="append", help="só esta prova (pode repetir)")
    opcoes.add_argument("--guardar", type=Path, help="deixa aqui, numa pasta nova, o disco, os saves e o que o programa disse")
    opcoes.add_argument("--de-uma-vez", type=int, default=max(1, min(4, os.cpu_count() or 1)), metavar="N", help="quantas partidas ao mesmo tempo")
    opcoes.add_argument("--paciencia", type=float, default=120, metavar="S", help="segundos que um comando pode levar")
    opcoes.add_argument("--celular", action="store_true", help="para o aplicativo do Android ou do iPhone (leia acima)")
    opcoes.add_argument("--disco", type=Path, help="o disco de mentira já montado (disco_de_mentira.py)")
    argumentos, opcoes = opcoes, opcoes.parse_args()
    if opcoes.guardar and opcoes.guardar.is_dir() and any(opcoes.guardar.iterdir()):
        argumentos.error(f"{opcoes.guardar} não está vazia, e o que outra vez deixou nela confundiria as provas")
    if not opcoes.programa.is_file():
        print(f"sem {opcoes.programa} (python3 tools/pc/build_game32.py): o torneio não foi jogado")
        return PULADO
    erros = 0
    with tempfile.TemporaryDirectory() as temporaria:
        pasta = (opcoes.guardar or Path(temporaria)).resolve()
        pasta.mkdir(parents=True, exist_ok=True)
        disco = opcoes.disco.resolve() if opcoes.disco else pasta / "disco.bin"
        if not opcoes.disco:
            mentira.montar(opcoes.celular).gravar(disco)
        os.environ["MEMORIES_DISC"] = str(disco)
        Partida.originais = opcoes.celular

        def abrir(onde, **mais):
            return Partida(opcoes.programa, onde, opcoes.paciencia, **mais)

        def provar(prova, *valores):
            comeco = time.monotonic()
            onde = pasta / "-".join([prova.__name__, *map(str, valores)])
            try:
                os_erros, resumo = prova(abrir, onde, *valores)
                if prova not in (desligar, historia.outro_mod):   # estas olham elas mesmas as queixas que esperam
                    os_erros = os_erros + queixas(onde)
                return onde.name, os_erros, resumo, time.monotonic() - comeco
            except Exception as erro:                        # o que houver, com o nome da prova; as outras seguem
                return onde.name, [f"{type(erro).__name__}: {erro}"], "parou", time.monotonic() - comeco

        with concurrent.futures.ThreadPoolExecutor(opcoes.de_uma_vez) as fila:
            quais = opcoes.so or [nome for nome in PROVAS if nome not in NO_PC or not opcoes.celular]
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
