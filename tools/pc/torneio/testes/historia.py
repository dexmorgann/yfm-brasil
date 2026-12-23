"""As provas da história, que jogar.py roda: um jogo novo começa no título, com o nome digitado, e segue pelo Egito,
pelo torneio e pela volta, como um jogador. As cenas são as de cenas_da_historia.py."""
import struct
from collections import deque

import cenas_da_historia as cenas
import disco_de_mentira as mentira

CAMPANHA, DUELO, MAPA, FIM_DE_JOGO, CREDITOS = 2, 3, 5, 12, 15      # src/game/main_modes.h
SELOS = 0x418                                # onde o save guarda as marcas da história, a partir do deck
PALACIO, ARENA, PRACA, SANTUARIO, LOJA = 14, 12, 10, 11, 13         # lugares do mapa da cidade
HEISHIN = 8                                  # o duelo do golpe, que a história perde
BOTOES = {0x1000: "up", 0x2000: "right", 0x4000: "down", 0x8000: "left"}


def marca(g, numero):
    """Se a marca da história está posta."""
    return bool(g.u8("gDuel_awPlayerDeck", SELOS + (numero >> 3)) & 0x80 >> (numero & 7))


def novo_jogo(g):
    """Do título ao começo da história, como quem joga: Novo Jogo, algumas letras e FIM."""
    g.menu()
    g.goto("title")
    g.step(60)
    for _ in range(20):
        if g.u8("gMainMenu_bShadeLevel"):
            break
        g.press("start", hold=4, after=26)
    g.step(90)
    g.press("cross", hold=4, after=30)
    g.wait_until(lambda g: g.u32(0x80168000) == mentira.MODULOS["name_entry"], 900, every=10, what="a tela do nome")
    g.step(60)
    g.press_until(lambda g: len(g.player_name()) >= 4, "cross", every=24, what="o nome")
    g.press_until(lambda g: g.mode() == CAMPANHA, ["start", "cross"], every=40, what="o começo da história")


def caminho(g, destino):
    """Os botões, no mapa, do lugar em que se está até o destino, pelas saídas que as marcas deixam abertas."""
    tabela, aqui = mentira.lugares(), g.u8("gCampaignMap_Location")
    fila, veio = deque([aqui]), {aqui: None}
    while fila:
        lugar = fila.popleft()
        if lugar == destino:
            botoes = []
            while veio[lugar]:
                lugar, botao = veio[lugar]
                botoes.insert(0, botao)
            return botoes
        for saida in range(4):
            condicao, _, _, botao, _, para, _, _ = struct.unpack_from("<H2hH4B", tabela, lugar * 66 + 18 + 12 * saida)
            if para != 16 and para not in veio and (not condicao or marca(g, condicao & 0x7FFF) != bool(condicao & 0x8000)):
                veio[para] = lugar, BOTOES[botao]
                fila.append(para)
    raise RuntimeError(f"no mapa, não há caminho do lugar {aqui} ao {destino}")


def ir(g, destino):
    """Anda no mapa até o lugar e entra nele."""
    g.wait_until(lambda g: g.u8("gMain_bActiveModeState") & 0x40, 600, what="o mapa")
    g.step(20)
    for botao in caminho(g, destino):
        g.press(botao, hold=3, after=60)
    assert g.u8("gCampaignMap_Location") == destino, f"foi parar no lugar {g.u8('gCampaignMap_Location')}, e não no {destino}"
    g.press("cross", hold=3, after=1)
    g.wait_until(lambda g: g.mode() != MAPA, 900, what="a entrada no lugar")


def primeira_e_sair(g, texto, vez, quantas):
    """A primeira resposta (duelar, fugir, ir), menos quebrar o Enigma, que é a segunda; nas arenas, quando a mesma fala
    já perguntou duas vezes, a última (sair)."""
    cena = g.u8("gCampaignSceneIndex")
    if texto == 0x0544:
        return 1
    return quantas - 1 if vez >= 2 and (cena in (0x2C, 0x2F) or 0x60 <= cena < 0x74 or cena >= 0xB1) else 0


def seguir(g, passeio, escolher=primeira_e_sair, ate=lambda g: False, perder=(HEISHIN,), passos=6000):
    """Segue a história e conta o que houve: ("cena", n), ("duelo", quem), ("loja", texto), ("mapa", lugar), ("fim",).

    Passa as falas, responde às perguntas com escolher(g, texto, vez, quantas), ganha os duelos (menos os de `perder`), sai das
    lojas e, a cada vez que o mapa abre, vai ao próximo lugar de `passeio`; para quando ele acaba ou quando `ate` diz."""
    passeio, diario, texto, vez, cena, na_mesma = deque(passeio), [], None, 0, None, False
    for _ in range(passos):
        modo = g.mode()
        if ate(g):
            return diario
        if modo == DUELO:
            quem = g.u8("gDuel_bOpponentID")
            diario.append(("duelo", quem))
            g.duelar(vencer=quem not in perder)
            cena = None
        elif modo == MAPA:
            if not passeio:
                return diario
            diario.append(("mapa", passeio[0]))
            ir(g, passeio.popleft())
            cena = None
        elif modo in (FIM_DE_JOGO, CREDITOS):
            return diario + [("fim" if modo == FIM_DE_JOGO else "créditos",)]
        elif modo != CAMPANHA:
            g.step(4)
        else:
            if cena != g.u8("gCampaignSceneIndex"):
                cena, texto = g.u8("gCampaignSceneIndex"), None
                diario.append(("cena", cena))
            if g.na_loja():
                if not na_mesma:
                    diario.append(("loja", g.u16("gScript_SavePromptSceneOperand")))
                na_mesma = True
                while g.u8("gDialog_bChoice") < g.u8("gDialog_bChoiceCount") - 1:
                    g.press("down", hold=3, after=6)
                g.press("cross", hold=3, after=8)
                continue
            na_mesma = False
            if g.u8("gText_aChannels", 0x51) & 0x1F == 1:            # a fala espera uma resposta
                if texto != g.u16("gText_aChannels", 0x36):
                    texto, vez = g.u16("gText_aChannels", 0x36), 0
                qual = escolher(g, texto, vez, g.u8("gDialog_bChoiceCount"))
                diario.append(("resposta", texto, vez, qual))
                vez += 1
                if vez > 40:
                    break
                while g.u8("gDialog_bChoice") < qual:
                    g.press("down", hold=3, after=6)
            g.passar_fala()
    raise RuntimeError(f"a história não anda: {diario[-8:]}")


def duelos(diario):
    return [item[1] for item in diario if item[0] == "duelo"]
