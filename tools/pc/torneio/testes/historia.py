"""As provas da história, que jogar.py roda: um jogo novo começa no título, com o nome digitado, e segue pelo Egito, pelo
torneio e pela volta, como um jogador, até os créditos.

As cenas do disco são as de cenas_da_historia.py; as novas, as de mods/grande-torneio/story, cujo nome o programa escreve no
registro quando elas começam (MEMORIES_TRACE=mods)."""
import json
import re
import struct
import sys
from collections import deque
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(RAIZ / "tools/pc/torneio")]

import cenas as roteiro                      # noqa: E402
import cenas_da_historia as cenas            # noqa: E402
import disco_de_mentira as mentira           # noqa: E402

CAMPANHA, DUELO, MAPA, DUELO_LIVRE, FIM_DE_JOGO, CREDITOS = 2, 3, 5, 6, 12, 15      # src/game/main_modes.h
SELOS = 0x418                                # onde o save guarda as marcas da história, a partir do deck
PALACIO, ARENA, PRACA, SANTUARIO, LOJA, LOJA_ESCONDIDA = 14, 12, 10, 11, 13, 15      # lugares do mapa da cidade
VALE, GRANDE_SANTUARIO, MAR, FLORESTA, MONTANHA, DESERTO, CAMPINA = 3, 9, 4, 1, 6, 2, 8      # e os do mapa grande
HEISHIN = 8                                  # o duelo do golpe, que a história perde
ZERADA = 0x706                               # venceu o último do disco: a marca que os créditos deixam (duelists.c)
PRIMEIRO_NOVO = 40
CENA_DA_PRACA, CENA_DA_ARENA, CENA_DO_PALACIO = 0x2A, 0x2C, 0x2E      # cenas_da_historia.py
RETRATO, LADO = (0xF0, 0x60), 48             # onde o retrato de quem fala fica na tela (Text_HandleDisplayEffectCommand)
BOTOES = {0x1000: "up", 0x2000: "right", 0x4000: "down", 0x8000: "left"}


def marca(g, numero):
    """Se a marca da história está posta."""
    return bool(g.u8("gDuel_awPlayerDeck", SELOS + (numero >> 3)) & 0x80 >> (numero & 7))


def na_tela(g):
    """O retrato de quem fala, ponto a ponto, em cores de 15 bits."""
    foto = g.shot("tela.ppm").read_bytes()
    assert foto.split(maxsplit=3)[:3] == [b"P6", b"320", b"240"], foto[:20]
    pontos = foto[-320 * 240 * 3:]
    (x, y), saida = RETRATO, []
    for linha in range(y, y + LADO):
        tres = pontos[3 * (linha * 320 + x):3 * (linha * 320 + x + LADO)]
        saida += [r >> 3 | g >> 3 << 5 | b >> 3 << 10 for r, g, b in zip(tres[::3], tres[1::3], tres[2::3])]
    return tuple(saida)


def quem_fala():
    """Uma lista de quem foi visto falando, pelo retrato, e a função que olha a tela e a completa. Um do disco vem pelo código do
    retrato ("41" a "59"); um novo, pelo nome da ficha dele, se usa o retrato de alguém do disco em outras cores."""
    conhecidos, vistos = {}, []
    for quem, figura in mentira.jogo_falso.rostos(mentira.montar().arquivos[mentira.WA]).items():
        conhecidos.setdefault(figura, quem)

    def olhar(g):
        if g.espera() in (g.RESPOSTA, g.PAGINA):
            figura = na_tela(g)
            quem = conhecidos.get(figura, "alguém que não se conhece") if len(set(figura)) > 1 else None
            if quem and vistos[-1:] != [quem]:
                vistos.append(quem)

    return vistos, olhar


def novo_jogo(g, demora=0):
    """Do título ao começo da história, como quem joga: Novo Jogo, algumas letras e FIM. `demora` são os quadros a mais que se
    fica na tela do nome: o jogo sorteia um número a cada um, e o deck inicial sai do que estiver na vez."""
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
    g.step(60 + demora)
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


def andar(g, destino):
    for botao in caminho(g, destino):
        g.press(botao, hold=3, after=60)
    assert g.u8("gCampaignMap_Location") == destino, f"foi parar no lugar {g.u8('gCampaignMap_Location')}, e não no {destino}"


def ir(g, destino):
    """Anda no mapa até o lugar e entra nele. Os lugares de 10 em diante são os da cidade, que no mapa grande é o 0."""
    g.wait_until(lambda g: g.u8("gMain_bActiveModeState") & 0x40, 600, what="o mapa")
    g.step(20)
    aqui = g.u8("gCampaignMap_Location")
    if aqui < 10 <= destino:
        andar(g, 0)
        g.press("cross", hold=3, after=1)
        g.wait_until(lambda g: g.u8("gCampaignMap_Location") >= 10, 600, what="a cidade")
        g.step(120)
    elif destino < 10 <= aqui:
        g.press("circle", hold=3, after=1)
        g.wait_until(lambda g: g.u8("gCampaignMap_Location") < 10, 600, what="o mapa grande")
        g.step(120)
    andar(g, destino)
    g.press("cross", hold=3, after=1)
    g.wait_until(lambda g: g.mode() != MAPA, 900, what="a entrada no lugar")


def quem_e(numero):
    """Um adversário novo pelo nome da ficha dele; um do disco, pelo número."""
    if numero < PRIMEIRO_NOVO:
        return str(numero)
    fichas = {json.loads(f.read_text(encoding="utf-8"))["slot"]: f.stem for f in (RAIZ / "mods/grande-torneio/duelists").glob("*.json")}
    return fichas[numero]


def contadas(g):
    """As cenas novas que começaram desde a última vez, pelo registro do programa."""
    with open(g.log_path, encoding="utf-8", errors="replace") as registro:
        registro.seek(g.lido)
        texto = registro.read()
        g.lido = registro.tell()
    return re.findall(r"story: ([\w-]+)$", texto, re.M)


def primeira_e_sair(g, texto, vez, quantas):
    """A primeira resposta (duelar, fugir, ir), menos quebrar o Enigma, que é a segunda; nas arenas, quando a mesma fala
    já perguntou duas vezes, a última (sair)."""
    cena = g.u8("gCampaignSceneIndex")
    if texto == 0x0544:
        return 1
    return quantas - 1 if vez >= 2 and (cena in (0x2C, 0x2F) or 0x60 <= cena < 0x74 or cena >= 0xB1) else 0


def seguir(g, passeio, respostas=None, escolher=primeira_e_sair, ate=lambda g: False, perder=None, passos=9000):
    """Segue a história e conta o que houve, em ordem: "@14" (entrou no lugar 14 do mapa), o nome de uma cena nova, "duelo:7",
    "perde:8", "loja", "créditos", "fim de jogo" e as respostas dadas, (texto, vez, qual).

    Passa as falas, sai das lojas e ganha os duelos, menos os de `perder` ({quem: quantas vezes}). A cada vez que o mapa abre,
    vai ao próximo lugar de `passeio`, que pode trazer o que responder ali: (lugar, {texto ou cena nova: [respostas]}); o que
    ele não disser é de `respostas`, do mesmo jeito, depois a primeira opção de uma cena nova e escolher(g, texto, vez, quantas)
    de um texto do disco. Para quando o passeio acaba, quando `ate` diz, no fim de jogo ou nos créditos."""
    perguntam = {ficha["id"] for ficha, passos_dela in roteiro._cenas() if any(passo[1] == "pergunta" for passo in passos_dela)}
    passeio, perder = deque(passeio), dict({HEISHIN: 1} if perder is None else perder)
    respostas = {chave: deque(lista) for chave, lista in (respostas or {}).items()}
    daqui, diario, esperando, texto, vez, cena, na_mesma = {}, [], deque(), None, 0, None, False

    def resposta(chave, padrao):
        for lista in (daqui.get(chave), respostas.get(chave)):
            if lista:
                return lista.popleft()
        return padrao()

    for _ in range(passos):
        for nome in contadas(g):
            diario.append(nome)
            if nome in perguntam:
                esperando.append(nome)
        modo = g.mode()
        if ate(g):
            return diario
        if modo == DUELO:
            quem = g.u8("gDuel_bOpponentID")
            perde = perder.get(quem, perder.get(quem_e(quem), 0)) > 0
            if perde:
                chave = quem if quem in perder else quem_e(quem)
                perder[chave] -= 1
            diario.append(f"{'perde' if perde else 'duelo'}:{quem_e(quem)}")
            g.duelar(vencer=not perde)
            cena = None
            esperando.clear()
        elif modo == MAPA:
            if not passeio:
                return diario
            lugar, daqui = passeio[0] if isinstance(passeio[0], tuple) else (passeio[0], {})
            daqui = {chave: deque(lista) for chave, lista in daqui.items()}
            passeio.popleft()
            diario.append(f"@{lugar}")
            ir(g, lugar)
            cena = None
        elif modo in (FIM_DE_JOGO, CREDITOS):
            return diario + ["fim de jogo" if modo == FIM_DE_JOGO else "créditos"]
        elif modo != CAMPANHA:
            g.step(4)
        else:
            if cena != g.u8("gCampaignSceneIndex"):
                cena, texto = g.u8("gCampaignSceneIndex"), None
            if g.na_loja():
                if not na_mesma:
                    diario.append("loja")
                na_mesma = True
                while g.u8("gDialog_bChoice") < g.u8("gDialog_bChoiceCount") - 1:
                    g.press("down", hold=3, after=6)
                g.press("cross", hold=3, after=8)
                continue
            na_mesma = False
            if g.espera() == g.RESPOSTA:
                quantas = g.u8("gDialog_bChoiceCount")
                if esperando:
                    nome = esperando.popleft()
                    qual = resposta(nome, lambda: 0)
                    diario.append((nome, qual))
                else:
                    if texto != g.u16("gText_aChannels", 0x36):
                        texto, vez = g.u16("gText_aChannels", 0x36), 0
                    qual = resposta(texto, lambda: escolher(g, texto, vez, quantas))
                    diario.append((f"{texto:04X}", vez, qual))
                    vez += 1
                    if vez > 40:
                        break
                while g.u8("gDialog_bChoice") < min(qual, quantas - 1):
                    g.press("down", hold=3, after=6)
            g.passar_fala()
    raise RuntimeError(f"a história não anda: {diario[-8:]}")


def sem_respostas(diario):
    """O diário sem as respostas, e com o tema do deck inicial, que muda a cada jogo novo, trocado por "deck"."""
    return [re.sub(r"^deck-.*", "deck", passo) for passo in diario if isinstance(passo, str)]


# --- as partidas ---------------------------------------------------------------

NO_VALE = {0x0575: [1, 2], 0x0585: [1, 2]}                        # perguntar das ruínas e sair, na primeira visita
COM_O_MAPA = {0x0575: [0, 0, 2], 0x0585: [0, 0, 2]}               # dar o mapa, olhar o mapa da câmara e voltar
SAIR_DO_VALE = {0x0575: [1], 0x0585: [1]}
NA_ARENA = {0x05D8: [1, 2]}                                       # da loja escondida para a arena, e sair
LABIRINTO = [0, 0, 1, 0]                                          # o caminho certo
RESGATE = {0x05D8: [1], 0x05F2: LABIRINTO}                        # a Teana foi levada; o Seto espera no fim
# Os cinco que chegam pela porta aberta: o santuário de cada um, a cena do disco que o abre, o guarda de lá e a marca de que o
# Sumo Mago perdeu, com que o santuário fica vazio.
FORASTEIROS = {"dartz": (MAR, 0x24, 21, 0x35), "odion": (FLORESTA, 0x21, 23, 0x37), "noah": (MONTANHA, 0x26, 25, 0x39),
               "marik": (DESERTO, 0x22, 27, 0x3B), "rafael": (CAMPINA, 0x28, 29, 0x3D)}
SANTUARIOS = [lugar for lugar, *_ in FORASTEIROS.values()]

# Quem aceita tudo, vence tudo e vai buscar a Teana assim que o Jono avisa. Nos santuários entra duas vezes: quem vence o
# forasteiro volta ao mapa, e o guarda fica para a visita seguinte.
ACEITA = [
    PALACIO, PALACIO, LOJA, PRACA, PRACA, SANTUARIO, ARENA, SANTUARIO, SANTUARIO, ARENA, ARENA, PALACIO,
    PALACIO, (VALE, NO_VALE), PALACIO, (VALE, COM_O_MAPA), PALACIO, (VALE, SAIR_DO_VALE), ARENA, LOJA_ESCONDIDA,
    (VALE, SAIR_DO_VALE), MAR, MAR, (LOJA_ESCONDIDA, NA_ARENA), FLORESTA, FLORESTA, (LOJA_ESCONDIDA, RESGATE), LOJA_ESCONDIDA,
    LOJA_ESCONDIDA, MONTANHA, MONTANHA, LOJA_ESCONDIDA, DESERTO, DESERTO, CAMPINA, CAMPINA, (VALE, SAIR_DO_VALE),
    (VALE, SAIR_DO_VALE), GRANDE_SANTUARIO]

# Quem recusa cada convite da primeira vez, perde da segunda e só vai atrás da Teana depois dos cinco Sumos Magos: no jogo
# original, daí até os créditos não havia mais volta. Este volta à cidade em todo lugar em que agora pode. Pelos forasteiros
# passa sem duelar, e vai atrás deles quando os santuários já estão vazios.
RECUSA = [
    PALACIO, (PALACIO, {0x0505: [1]}), LOJA, PRACA, PRACA, PRACA, PRACA, SANTUARIO, (ARENA, {0x0517: [2]}), ARENA, PRACA,
    SANTUARIO, SANTUARIO, SANTUARIO, SANTUARIO, ARENA, ARENA, PALACIO,
    PALACIO, (VALE, NO_VALE), PALACIO, (VALE, COM_O_MAPA), PALACIO, PALACIO, PALACIO, (VALE, SAIR_DO_VALE), (VALE, SAIR_DO_VALE),
    ARENA, LOJA_ESCONDIDA, LOJA_ESCONDIDA, LOJA_ESCONDIDA, (VALE, SAIR_DO_VALE), (VALE, SAIR_DO_VALE), MAR, FLORESTA, MONTANHA,
    DESERTO, CAMPINA, DESERTO, FLORESTA, CAMPINA, MONTANHA, MAR,
    (VALE, SAIR_DO_VALE), (VALE, SAIR_DO_VALE), LOJA_ESCONDIDA, LOJA_ESCONDIDA, LOJA_ESCONDIDA,
    (LOJA_ESCONDIDA, NA_ARENA), LOJA_ESCONDIDA, LOJA_ESCONDIDA, (LOJA_ESCONDIDA, NA_ARENA), (LOJA_ESCONDIDA, RESGATE),
    (LOJA_ESCONDIDA, NA_ARENA), LOJA_ESCONDIDA] + [GRANDE_SANTUARIO] * 11
VOLTAS = {"labirinto": [1], "volta-ao-labirinto": [1, 0, 0], "seto-no-labirinto": [1]}
for quem in ("neku", "heishin", "seto", "darknite", "nitemare"):
    VOLTAS |= {f"antes-do-{quem}": [1], f"volta-ao-{quem}": [1, 0]}
OPCIONAIS = [nome for nome in roteiro.COM_DUELO if nome not in ("ladrao", "aknadin")]

# O que cada uma encontra, na ordem. "deck" é a fala sobre o deck inicial, que muda com o tema que saiu.
DO_TORNEIO_ATE_O_KAIBA = """
    loja duelo:mokuba loja duelo:9 loja duelo:tea loja duelo:10 sonho-do-kaiba loja duelo:bonz loja duelo:11 {joey}
    loja duelo:12 loja duelo:espa-roba loja duelo:13 {yugi}
    loja duelo:14 so-o-bakura loja duelo:para-e-dox loja duelo:15 a-pedra-do-pegasus loja duelo:arkana loja duelo:16
    vespera loja duelo:joey loja duelo:17 chegada
"""
ESPERADO = {
    "aceita": """
    deck @14 duelo:1 @14 @13 cartas-em-branco loja
    @10 isis-sacerdotisa duelo:isis-sacerdotisa isis-sacerdotisa-venceu
    @10 mana duelo:mana mana-venceu
    @11 @12 duelo:2 duelo:4 duelo:5 duelo:6
    @11 @11 mahad duelo:mahad mahad-venceu
    @12 duelo:3 duelo:7 duelo:3 @12 de-onde-voce-e duelo:3
    @14 ladrao duelo:bakura-ladrao ladrao-venceu perde:8
    solomon duelo:solomon solomon-venceu
    """ + DO_TORNEIO_ATE_O_KAIBA.format(
        joey="joey-reino duelo:joey-reino joey-reino-venceu loja duelo:mako",
        yugi="yugi duelo:yugi yugi-venceu loja duelo:panik") + """
    @14 duelo:18 @3 @14 @3 @14 karim duelo:karim karim-venceu
    @3 shada duelo:shada shada-venceu
    @12 duelo:19 duelo:20 duelo:4 duelo:5
    @15 mana-maga duelo:mana-maga mana-maga-venceu loja
    @3 mahad-mago duelo:mahad-mago mahad-mago-venceu
    @4 dartz duelo:dartz dartz-venceu @4 duelo:21 duelo:22
    @15 @1 odion duelo:odion odion-venceu @1 duelo:23 duelo:24 @15 duelo:31 labirinto seto-no-labirinto duelo:32
    @15 kisara duelo:kisara kisara-venceu loja @15 loja
    @6 noah duelo:noah noah-venceu @6 duelo:25 duelo:26
    @15 rei-dos-ladroes duelo:rei-dos-ladroes rei-dos-ladroes-venceu loja
    @2 marik duelo:marik marik-venceu @2 duelo:27 duelo:28 @8 rafael duelo:rafael rafael-venceu @8 duelo:29 duelo:30
    @3 yami-yugi duelo:yami-yugi yami-yugi-venceu @3
    @9 aknadin duelo:aknadin aknadin-venceu
    duelo:33 antes-do-neku duelo:34 antes-do-heishin duelo:35 antes-do-seto duelo:36
    antes-do-darknite duelo:37 antes-do-nitemare duelo:38 epilogo créditos""",
    "recusa": """
    deck @14 duelo:1 @14 @13 cartas-em-branco loja
    @10 isis-sacerdotisa @10 mana
    @10 isis-sacerdotisa-volta perde:isis-sacerdotisa mana-volta perde:mana
        isis-sacerdotisa-volta duelo:isis-sacerdotisa isis-sacerdotisa-venceu
    @10 mana-volta duelo:mana mana-venceu
    @11 @12 duelo:2 @12 duelo:3 duelo:7 duelo:3 @10 @11
    @11 mahad @11 mahad-volta perde:mahad mahad-volta duelo:mahad mahad-venceu @11
    @12 de-onde-voce-e duelo:3 @12 duelo:3
    @14 ladrao duelo:bakura-ladrao ladrao-venceu perde:8
    solomon
    """ + DO_TORNEIO_ATE_O_KAIBA.format(
        joey="joey-reino loja duelo:mako joey-reino-volta perde:joey-reino joey-reino-volta duelo:joey-reino joey-reino-venceu",
        yugi="yugi loja duelo:panik yugi-volta perde:yugi yugi-volta duelo:yugi yugi-venceu") + """
    @14 duelo:18 @3 @14 @3
    @14 karim @14 karim-volta perde:karim karim-volta duelo:karim karim-venceu @14
    @3 shada @3 shada-volta perde:shada shada-volta duelo:shada shada-venceu
    @12 duelo:19 duelo:20 duelo:4 duelo:5
    @15 mana-maga loja @15 forasteiros loja
    @15 mana-maga-volta perde:mana-maga mana-maga-volta duelo:mana-maga mana-maga-venceu loja
    @3 mahad-mago @3 mahad-mago-volta perde:mahad-mago mahad-mago-volta duelo:mahad-mago mahad-mago-venceu
    @4 dartz duelo:21 duelo:22 @1 odion duelo:23 duelo:24 @6 noah duelo:25 duelo:26 @2 marik duelo:27 duelo:28
    @8 rafael duelo:29 duelo:30
    @2 marik-volta perde:marik marik-volta duelo:marik marik-venceu @1 odion-volta perde:odion odion-volta duelo:odion odion-venceu
    @8 rafael-volta perde:rafael rafael-volta duelo:rafael rafael-venceu @6 noah-volta perde:noah noah-volta duelo:noah noah-venceu
    @4 dartz-volta perde:dartz dartz-volta duelo:dartz dartz-venceu
    @3 yami-yugi @3 yami-yugi-volta perde:yami-yugi yami-yugi-volta duelo:yami-yugi yami-yugi-venceu
    @15 rei-dos-ladroes loja @15 rei-dos-ladroes-volta perde:rei-dos-ladroes
        rei-dos-ladroes-volta duelo:rei-dos-ladroes rei-dos-ladroes-venceu loja @15 loja
    @15 duelo:31 labirinto
    @15 kisara loja @15 kisara-volta perde:kisara kisara-volta duelo:kisara kisara-venceu loja
    @15 volta-ao-labirinto @15 volta-ao-labirinto duelo:31 labirinto-de-novo seto-no-labirinto
    @15 volta-ao-labirinto duelo:32 caminho-aberto @15 loja
    @9 aknadin duelo:aknadin aknadin-venceu
    duelo:33 antes-do-neku @9 volta-ao-neku @9 volta-ao-neku duelo:34 antes-do-heishin @9 volta-ao-heishin
    @9 volta-ao-heishin duelo:35 antes-do-seto @9 volta-ao-seto @9 volta-ao-seto duelo:36
    antes-do-darknite @9 volta-ao-darknite @9 volta-ao-darknite duelo:37
    antes-do-nitemare @9 volta-ao-nitemare @9 volta-ao-nitemare duelo:38 epilogo créditos""",
}
# As cenas que ficam quando a opção "Cenas novas na história" é desligada: só a que tira o atalho do começo.
SEMPRE = {ficha["id"] for ficha, _ in roteiro._cenas() if "setting" not in ficha}
# Os três jeitos de responder ao Simon no começo: fugir do palácio na hora, continuar ouvindo até ele se cansar, e voltar para
# o quarto quando ele manda. No jogo original, os dois últimos pulam o Egito inteiro.
ABERTURAS = {
    "fugir": ([PALACIO], {}),
    "ouvir": ([PALACIO], {0x0501: [1, 1, 1, 1]}),
    "quarto": ([PALACIO, PALACIO], {0x0502: [1, 1]}),
}


def comparar(veio, esperado):
    """Onde os dois diários se separam, ou nada."""
    for i, (um, outro) in enumerate(zip(veio + ["(acabou)"], esperado + ["(acabou)"])):
        if um != outro:
            return [f"depois de {' '.join(map(str, esperado[max(0, i - 4):i])) or 'nada'}, veio {um}, e não {outro}"]
    return []


def no_escuro(g):
    """Uma fala, do disco ou nova, nunca espera o jogador com a tela apagada."""
    return [f"a tela estava apagada na fala {fala}" for fala in g.no_escuro]


def do_fim(g, veio):
    """O que a história deixa: o fim marcado, e no Duelo Livre todos os do disco que ela viu perder, com o Heishin do golpe."""
    vencidos = {int(passo[6:]) for passo in sem_respostas(veio) if re.fullmatch(r"duelo:\d+", passo)} | {HEISHIN}
    fora = [str(quem) for quem in sorted(vencidos) if not marca(g, roteiro.LIVRE + quem)]
    return ([f"não estão no Duelo Livre: {', '.join(fora)}"] if fora else []) + (
        [] if marca(g, ZERADA) else ["o fim da história não ficou marcado"])


def historia(abrir, pasta, rota):
    """A história inteira, do título aos créditos."""
    recusas = rota == "recusa"
    with abrir(pasta, idioma=1 if recusas else 6) as g:
        novo_jogo(g)
        veio = seguir(g, RECUSA if recusas else ACEITA, {nome: [1] for nome in OPCIONAIS} | VOLTAS if recusas else None,
                      perder={HEISHIN: 1, **{nome: 1 for nome in OPCIONAIS if recusas}})
        erros = comparar(sem_respostas(veio), ESPERADO[rota].split()) + no_escuro(g) + do_fim(g, veio)
    return erros, f"{sum(isinstance(p, str) and p.startswith(('duelo:', 'perde:')) for p in veio)} duelos até os créditos"


def retratos(abrir, pasta):
    """Na noite do golpe, o ladrão fala com o rosto dele, e quem chega depois para avisar o Simon é o guarda do palácio, com o dele:
    as cenas novas mostram os retratos delas no lugar de dois do disco, e o texto original tem de achar os seus."""
    esperados = "bakura-ladrao 41 53 41 53 41 53 41".split()
    vistos, olhar = quem_fala()
    with abrir(pasta) as g:
        g.comecar(cena=CENA_DO_PALACIO, marcas=[0x20, 0x26, 0x6F])
        seguir(g, [], ate=lambda g: olhar(g) or len(vistos) == len(esperados))
    return comparar(vistos, esperados), " ".join(vistos)


# Um mod como o de qualquer pessoa (notes/historia.md, "Cenas em outro mod"), que só existe nesta prova.
OUTRO_MOD = {
    "mod.json": {"id": "prova", "name": "Prova", "version": "1", "enabled": True, "after": ["grande-torneio"]},
    "story/scenes.json": {"scenes": [
        {"id": "roda", "before": "0x051F", "once": "0xB0"}, {"id": "pergunta", "follows": "0x051F"},
        {"id": "duelo", "before": "0x0507", "once": "0xB1", "won": "0xB2", "after": "shop"},
        {"id": "mapa", "before": "0x053E", "once": "0xB3"}, {"id": "errada", "before": "0x051F"}]},
    "story/text-pt.txt": """[roda]
{face grande-torneio:shada}Um.{page}{face grande-torneio:shada off}{face grande-torneio:solomon}Dois.{page}\
{face grande-torneio:solomon off}{fx 53 00}O guarda.{page}{fx 53 80}{face grande-torneio:yugi}Três.{page}\
{face grande-torneio:yugi off}{f8 16}{end}

[pergunta]
E então?{page}{choice 02}Sim
Não
{choose 80 @sim 0}

{:@sim}
Então sim.{page}{f8 16}{end}

[duelo]
Um duelo?{page}{duel grande-torneio:mana}

[mapa]
Abre o mapa.{page}{f8 11 00}{f8 14 0C}{end}

[errada]
Isto não aparece.{page}{jump sim}
"""}
TEXTO_DE_CENA = 0xFE82                       # o número da fala que segue um texto (TEXT_OWN_STORY, src/pc/text/text.h)


def outro_mod(abrir, pasta):
    """As cenas de um mod qualquer: retratos de vários numa só, uma pergunta depois do texto do disco, uma vez a cada visita e também
    de um estado salvo, um duelo antes de qualquer loja e uma cena que abre o mapa. A que tem um erro fica de fora, e Mods diz."""
    def com_ele(onde):
        for nome, conteudo in OUTRO_MOD.items():
            arquivo = onde / "user/mods/prova" / nome
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            arquivo.write_text(conteudo if isinstance(conteudo, str) else json.dumps(conteudo), encoding="utf-8")
        return abrir(onde, opcoes={"grande-torneio": {"cenas": 0}})

    vistos, olhar = quem_fala()
    with com_ele(pasta / "visitas") as g:
        g.comecar(cena=CENA_DA_PRACA, marcas=[0x20])
        veio = sem_respostas(seguir(g, [PRACA, ARENA, LOJA, PRACA], {TEXTO_DE_CENA: [0, 1, 0]}, ate=olhar))
        ditas = re.findall(r"^memories-pc: mod .*", Path(g.log_path).read_text(encoding="utf-8", errors="replace"), re.M)
    erros = comparar(veio, "roda pergunta @10 pergunta @12 duelo duelo:mana duelo:2 duelo:4 duelo:5 duelo:6 @13 mapa @10 pergunta".split())
    erros += comparar(vistos[:4], ["shada", "solomon", "53", "49"])          # o do Yugi é o dele nas falas do disco
    if len(ditas) != 1 or "scene errada: " not in ditas[0]:
        erros.append(f"o programa disse {ditas}, e não só o erro da cena errada")
    with com_ele(pasta / "pergunta") as g:
        g.comecar(cena=CENA_DA_PRACA, marcas=[0x20])
        seguir(g, [], ate=lambda g: g.espera() == g.RESPOSTA and g.u16("gText_aChannels", 0x36) == TEXTO_DE_CENA)
        g.save(pasta / "pergunta.sav")
    for resposta in (0, 1):
        with com_ele(pasta / f"resposta-{resposta}") as g:
            g.menu()
            g.load(pasta / "pergunta.sav")
            erros += comparar(seguir(g, [], {TEXTO_DE_CENA: [resposta]}), [(f"{TEXTO_DE_CENA:04X}", 0, resposta)])
    return erros, " ".join(veio)


def do_disco(abrir, pasta):
    """Com as cenas novas desligadas, a história é a do disco, do começo aos créditos, com os 18 do torneio e sem o atalho: quem
    volta para o quarto na primeira noite foge pela janela. Os personagens das cenas esperam o fim dela no Duelo Livre."""
    def uma_visita(passos, santuarios):          # sem forasteiros, não há por que entrar duas vezes nos santuários
        return [passo for i, passo in enumerate(passos) if passo not in santuarios or passo not in passos[:i]]

    passeio, respostas = ABERTURAS["quarto"]
    so_deles = uma_visita([passo for passo in ESPERADO["aceita"].split()[4:]
                           if passo not in {ficha["id"] for ficha, _ in roteiro._cenas()} - SEMPRE
                           and passo.partition(":")[2] not in roteiro.HISTORIA], [f"@{lugar}" for lugar in SANTUARIOS])
    with abrir(pasta, opcoes={"grande-torneio": {"cenas": 0}}) as g:
        novo_jogo(g)
        veio = seguir(g, passeio + uma_visita(ACEITA[2:], SANTUARIOS), respostas, perder={HEISHIN: 1})
        erros = comparar(sem_respostas(veio), "@14 janela @14 duelo:1".split() + so_deles) + no_escuro(g) + do_fim(g, veio)
    return erros, f"{sum(isinstance(p, str) and p.startswith(('duelo:', 'perde:')) for p in veio)} duelos até os créditos"


def zerada(abrir, pasta):
    """Com a história no fim, todos os que ela traz estão no Duelo Livre, mesmo quem o jogador nunca encontrou. Os do torneio só
    entram vencidos, e o fim não chega sem isso; as outras versões, depois de tantas vitórias sobre quem elas são."""
    with abrir(pasta) as g:
        g.comecar(marcas=[ZERADA])
        g.step(60)
        g.goto("free_duel")
        g.step(120)
        fichas = [json.loads(f.read_text(encoding="utf-8")) for f in (RAIZ / "mods/grande-torneio/duelists").glob("*.json")]
        abertos = {ficha["slot"] for ficha in fichas if g.u8("gFreeDuel_abExtraAvailable", ficha["slot"])}
    esperados = {ficha["slot"] for ficha in fichas if "campaign" not in ficha and "unlock" not in ficha}
    return ([f"{quem_e(n)} não está lá" for n in sorted(esperados - abertos)] +
            [f"{quem_e(n)} não devia estar lá" for n in sorted(abertos - esperados)]), f"{len(abertos)} personagens da história"


def santuario(abrir, pasta, quem):
    """Um forasteiro, com o guarda e sem ele. Com o guarda, quem volta sem duelar cai no mapa e o acha de novo; quem passa por ele
    cai no duelo do guarda. Com o santuário vazio, quem recusa volta ao mapa, quem perde duela de novo, e quem vence não o acha
    mais. A figura do guarda nunca fica na tela para trás."""
    lugar, cena, guarda, vazio = FORASTEIROS[quem]
    marcas, erros, tudo = [0x20, 0x26, 0x6F, 0x47, 0x51, 0x54], [], []
    for nome, mais, passeio, respostas, esperado in (
            ("guarda", [], [lugar], {quem: [2], f"{quem}-volta": [1]}, f"{quem} @{lugar} {quem}-volta"),
            ("vazio", [vazio], [lugar] * 2, {quem: [1]},
             f"{quem} @{lugar} {quem}-volta perde:{quem} {quem}-volta duelo:{quem} {quem}-venceu @{lugar}")):
        with abrir(pasta / nome) as g:
            g.comecar(cena=cena, marcas=marcas + mais)
            veio = sem_respostas(seguir(g, passeio, respostas, perder={quem: 1},
                                        ate=lambda g: g.mode() == DUELO and quem_e(g.u8("gDuel_bOpponentID")) != quem))
            erros += comparar(veio, esperado.split()) + no_escuro(g)
            if not mais and g.u8("gDuel_bOpponentID") != guarda:
                erros.append(f"passou por ele e duela com o {g.u8('gDuel_bOpponentID')}, e não com o guarda {guarda}")
        tudo += veio
    return erros, " ".join(tudo)


def abertura(abrir, pasta, qual):
    """Nenhuma resposta do começo pula o Egito: depois dela, o mapa abre, e a noite do golpe só vem depois do Seto."""
    passeio, respostas = ABERTURAS[qual]
    with abrir(pasta) as g:
        novo_jogo(g)
        veio = sem_respostas(seguir(g, passeio + [PRACA, ARENA], respostas))
        golpe = marca(g, 0x6E)
    duelos = [passo for passo in veio if passo.startswith(("duelo:", "perde:"))]
    erros = [f"pulou para o golpe: {' '.join(veio)}"] if golpe or f"perde:{HEISHIN}" in veio else []
    if "duelo:2" not in duelos or "duelo:4" not in duelos:
        erros.append(f"não encontrou a Teana e os aldeões na arena: {' '.join(veio)}")
    return erros, " ".join(veio)


def desfecho(abrir, pasta, quem):
    """Perder um duelo obrigatório dos novos acaba o jogo, como os do disco."""
    egito = quem == "ladrao"
    with abrir(pasta) as g:
        if egito:
            novo_jogo(g)
            veio = seguir(g, [PALACIO, ARENA, ARENA, PALACIO], perder={"bakura-ladrao": 1})
        else:
            g.comecar(cena=cenas.VENCEU_O_KAIBA, marcas=[0x20, 0x26, roteiro.marca("ladrao-vencido")])
            veio = seguir(g, [PALACIO, (VALE, NO_VALE), PALACIO, (VALE, COM_O_MAPA), ARENA, MAR, FLORESTA, (LOJA_ESCONDIDA, RESGATE),
                              MONTANHA, DESERTO, CAMPINA, GRANDE_SANTUARIO],
                          {nome: [1] for nome in OPCIONAIS}, perder={"aknadin": 1})
    fim = sem_respostas(veio)[-2:]
    esperado = [f"perde:{'bakura-ladrao' if egito else 'aknadin'}", "fim de jogo"]
    return [] if fim == esperado else [f"veio {fim}, e não {esperado}"], " ".join(fim)


# Onde o fim da história agora tem volta: a cena de depois de vencer quem veio antes, quem é ele, quem vem a seguir, e o que
# fazer para chegar a este na volta. No disco, nada disso tinha saída.
DO_LABIRINTO, DA_PASSAGEM = (LOJA_ESCONDIDA, {0x05D8: [1]}), GRANDE_SANTUARIO
PARADAS = {
    "labirinto": (0xB9, 31, 31, DO_LABIRINTO), "seto-no-labirinto": (0xB9, 31, 32, DO_LABIRINTO),
    "antes-do-neku": (0x9E, 33, 34, DA_PASSAGEM), "antes-do-heishin": (0xA0, 34, 35, DA_PASSAGEM),
    "antes-do-seto": (0xA2, 35, 36, DA_PASSAGEM), "antes-do-darknite": (0xA4, 36, 37, DA_PASSAGEM),
    "antes-do-nitemare": (0xA6, 37, 38, DA_PASSAGEM)}


def parada(abrir, pasta, onde):
    """Quem para ali volta à cidade, salva na loja e fecha o programa. Depois, acha no Duelo Livre quem acabou de vencer, e não
    quem ainda não venceu; vence-o de novo ali, e a história segue de onde estava, sem repetir ninguém."""
    cena, vencido, proximo, volta = PARADAS[onde]
    no_labirinto, fim = volta == DO_LABIRINTO, list(PARADAS)[2:]
    # Tudo o que veio antes, as cenas com duelo também, menos a Teana, para quem ainda está atrás dela.
    marcas = [0x20, 0x26, 0x6F, 0x47, 0x51, 0x54, 0x35, 0x37, 0x5B, 0x5C]
    marcas += [] if no_labirinto else [0x39, 0x3B, 0x3D, 0x3E, 0x3F, 0x5D]
    marcas += [roteiro.COM_DUELO[quem] + parte for quem in roteiro.COM_DUELO for parte in range(3)]
    marcas += [roteiro.marca(nome.replace("antes-do-", "") + "-espera") for nome in fim[:fim.index(onde)]] if onde in fim else []
    with abrir(pasta) as g:
        g.comecar(cena=cena, marcas=marcas)
        veio = seguir(g, [LOJA_ESCONDIDA], {onde: [1], 0x05F2: LABIRINTO}, ate=lambda g: g.na_loja())
        erros = comparar(sem_respostas(veio)[-2:], [onde, f"@{LOJA_ESCONDIDA}"]) + no_escuro(g)
        if not g.gravar():
            erros.append("não salvou")
    with abrir(pasta) as g:
        g.carregar(DUELO_LIVRE)
        g.step(120)
        for quem, aberto in {proximo: False, vencido: True}.items():
            if bool(g.u8("gFreeDuel_abGridAvailable", quem)) != aberto:
                erros.append(f"o {quem} {'não ' if aberto else ''}está no Duelo Livre")
        contra, vitorias = g.no_livre(vencido)
        if (contra, vitorias) != (vencido, 1):
            erros.append(f"no Duelo Livre, duelou com o {contra} e tem {vitorias} vitórias sobre o {vencido}")
        g.press("circle", hold=4, after=60)
        g.do_menu(CAMPANHA)
        veio = sem_respostas(seguir(g, [volta], ate=lambda g: g.mode() == DUELO))
        chegou = g.u8("gDuel_bOpponentID")
        erros += no_escuro(g)
        if chegou != proximo or any(passo.startswith("duelo:") for passo in veio):
            erros.append(f"na volta veio {' '.join(veio)}, e o duelo é com o {chegou}, e não com o {proximo}")
    return erros, f"vencido o {vencido}, salvou; no Duelo Livre, venceu-o de novo; na volta, o {chegou}"


def estado(abrir, pasta):
    """Um estado salvo no meio de um convite, e outro quando o duelo dele se abre, abertos em outra execução do programa: o duelo é
    com quem convidou, e o que ele diz depois é o do resultado."""
    erros, estados = [], {"convite": pasta / "convite.sav", "duelo": pasta / "duelo.sav"}
    with abrir(pasta, idioma=2) as g:
        g.comecar(cena=CENA_DA_PRACA, marcas=[0x20])
        seguir(g, [], ate=lambda g: g.espera() == g.RESPOSTA)
        g.save(estados["convite"])
        seguir(g, [], ate=lambda g: g.mode() == DUELO)
        g.step(120)
        g.save(estados["duelo"])
    for onde, perde in (("convite", 0), ("duelo", 0), ("duelo", 1)):
        with abrir(pasta / f"{onde}-{perde}", idioma=2) as g:
            g.menu()
            g.load(estados[onde])
            veio = sem_respostas(seguir(g, [], perder={"isis-sacerdotisa": perde}))
        # Quem perde volta à praça, onde a Mana é a próxima a chamar.
        fim = "perde:isis-sacerdotisa mana duelo:mana mana-venceu" if perde else "duelo:isis-sacerdotisa isis-sacerdotisa-venceu"
        if veio != fim.split():
            erros.append(f"do estado do {onde}, {'perdendo' if perde else 'vencendo'}, veio {veio}, e não {fim}")
    return erros, "o convite e o duelo seguem de onde estavam"


def idiomas(abrir, pasta, idioma):
    """Nos idiomas em que as cenas novas estão em inglês, a conversa da arena entra e o texto do disco segue dela, no idioma dele."""
    with abrir(pasta, idioma=idioma) as g:
        g.comecar(cena=CENA_DA_ARENA, marcas=[0x20, 0x26])
        veio = seguir(g, [])
        erros = no_escuro(g)
    esperado = ["de-onde-voce-e", ("052C", 0, 0), "duelo:3"]
    return erros + ([] if veio[:3] == esperado else [f"veio {veio[:3]}, e não {esperado}"]), " ".join(sem_respostas(veio))


def decks(abrir, pasta, partidas):
    """Jogos novos começados em horas diferentes: os temas variam, e cada deck vale e tem as cartas novas do tema."""
    import iniciais
    novas = 1 + iniciais.MAIS_NOVAS
    erros, temas, decks_ = [], [], []
    for i in range(partidas):
        with abrir(pasta / str(i)) as g:
            novo_jogo(g, demora=7 * i + i * i)
            deck = struct.unpack("<40H", g.peek("gDuel_awPlayerDeck", 80))
            tema = [t["nome"] for t in iniciais.TEMAS if marca(g, t["marca"])]
        temas += tema
        decks_.append(frozenset(deck))
        if len(tema) != 1 or max(map(deck.count, deck)) > 3 or not 1 <= min(deck) or sum(c > 722 for c in deck) != novas:
            erros.append(f"o deck {i} não vale: {tema}, {sorted(deck)}")
    if len(set(temas)) < partidas // 3:
        erros.append(f"os temas quase não mudam: {temas}")
    return erros, f"{len(set(temas))} temas em {partidas} jogos novos"
