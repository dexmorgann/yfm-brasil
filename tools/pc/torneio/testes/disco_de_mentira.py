#!/usr/bin/env python3
"""Um disco de mentira com que o programa joga de verdade, para testar o torneio sem o disco:

    python3 tools/pc/torneio/testes/disco_de_mentira.py disco.bin [--celular]

Tem o tamanho do disco americano e os nomes, números e tabelas que o projeto publica em notes/ (jogo_falso.py, do
editor fácil). O resto é meu e mínimo: os roteiros dos adversários, as cenas da campanha (cenas_da_historia.py) e, no
lugar das animações do duelo, um programa de onze instruções que conta até sete e diz que elas acabaram. Onde ficam
figuras, sons e modelos há zeros. Nada aqui vem do jogo.

--celular serve ao aplicativo do Android (e ao do macOS). Ele lê os valores iniciais das variáveis do jogo no executável
do disco, em vez de levá-los no programa: sem eles não acha nem os arquivos. Vão tirados dos objetos da versão de 32 bits
(python3 tools/pc/build_game32.py, antes), que saem do código-fonte."""
import argparse
import json
import re
import struct
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
OBJETOS = RAIZ / "tmp/pc/game32/obj"
sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).parent), str(RAIZ / "tools/pc/editor_facil/testes")]

import cenas_da_historia                     # noqa: E402
import jogo_falso                            # noqa: E402

SETOR, CRU = 2048, 2352                      # os dados de um setor e o setor inteiro, como está no .bin
SETORES = 220184
RAIZ_DO_DISCO, PASTA_DATA = 20, 21           # os setores das duas pastas
INICIO = 0x80010000                          # onde o executável fica na memória; no arquivo, depois de um cabeçalho de 0x800

# Nome, primeiro setor e tamanho (notes/disc-layout.md).
EXE, SU, WA = "SLUS_014.11", "DATA/SU.MRG", "DATA/WA_MRG.MRG"
ARQUIVOS = [(EXE, 24, 1902592), (SU, 954, 2537472), ("DATA/SD_SE.DAT", 2193, 1521664), ("DATA/SD_BGM.DAT", 2936, 14675968),
            (WA, 10102, 37748736), ("DATA/MODEL.MRG", 28534, 351019008), ("DATA/MASTER.XA", 199930, 5742592),
            ("DATA/MOVIE.STR", 202734, 35430400)]
# Registrado no setor 0: o motor de som do jogo o toma por ausente (SD_InitDataSourceFlags) e segue calado. As vozes
# (MASTER.XA) ficam, em silêncio: o Dark Hole e o Dragon Capture Jar esperam a deles tocar.
CALADOS = ("DATA/SD_SE.DAT",)

# O que identifica cada módulo na memória (config/slus_01411/overlays.json, tools/pc/build_config.py).
MODULOS = {"safecheck2003": 0x16, "free_duel": 0x13, "password": 0x15, "name_entry": 0x15, "overworld_before_coup": 0x14,
           "overworld_after_coup": 0x14, "main_menu": 0x0F, "credits": 0x10, "duel_effects": 0x18}
# Os módulos como o código-fonte os chama, com as imagens que têm os dados de cada um.
IMAGENS = {"main_menu": ["main_menu"], "credits": ["credits"], "password": ["password", "name_entry"], "free_duel": ["free_duel"],
           "overworld": ["overworld_before_coup", "overworld_after_coup"], "duel_effects": ["duel_effects"]}
TAMANHO_DE_UM_MODULO = 0x18000

ROTEIROS_DO_DUELO, UM_TERRENO, NA_MAO, NO_CAMPO = 0x16C6, 0xEB, 184, 187   # setores de WA (notes/ai-scripts.md)
CENAS = (0x1E57 + 17) * SETOR                # o banco de cenas da campanha
LUGARES = 0x801691A8                         # a tabela dos lugares do mapa (src/overlays/overworld/location_table.c)


def modulos():
    """{nome: (arquivo, setores dentro dele, endereço de carga)} dos módulos de MODULOS."""
    lista = json.loads((RAIZ / "config/slus_01411/overlays.json").read_text())["modules"]
    return {m["name"]: (m["archive"].removeprefix("game/"), [m["sector_offset"], *m.get("duplicate_sector_offsets", [])], int(m["load_address"], 16))
            for m in lista if m["name"] in MODULOS}


class Disco:
    """O conteúdo dos arquivos, escrito aos pedaços em qualquer ordem."""

    def __init__(self):
        self.arquivos = {nome: bytearray() for nome, _, _ in ARQUIVOS}

    def por(self, nome, em, dados):
        arquivo = self.arquivos[nome]
        arquivo.extend(bytes(max(0, em + len(dados) - len(arquivo))))
        arquivo[em:em + len(dados)] = dados

    def na_memoria(self, endereco, dados):
        """No executável, o que o jogo vê neste endereço."""
        self.por(EXE, endereco - INICIO + 0x800, dados)

    def gravar(self, caminho):
        """O .bin; os setores só de zeros não ocupam lugar (o arquivo é esparso)."""
        setores = {}
        raiz = _registro(b"\0", RAIZ_DO_DISCO, SETOR, True) + _registro(b"\1", RAIZ_DO_DISCO, SETOR, True) + _registro(b"DATA", PASTA_DATA, SETOR, True)
        data = _registro(b"\0", PASTA_DATA, SETOR, True) + _registro(b"\1", RAIZ_DO_DISCO, SETOR, True)
        for nome, primeiro, tamanho in ARQUIVOS:
            registro = _registro(nome.split("/")[-1].encode() + b";1", 0 if nome in CALADOS else primeiro, tamanho, False)
            if "/" in nome:
                data += registro
            else:
                raiz += registro
            conteudo = self.arquivos[nome]
            assert len(conteudo) <= tamanho, f"{nome}: {len(conteudo)} bytes não cabem em {tamanho}"
            for i in range(0, len(conteudo), SETOR):
                pedaco = bytes(conteudo[i:i + SETOR])
                if any(pedaco):
                    setores[primeiro + i // SETOR] = pedaco
        volume = bytearray(SETOR)
        volume[:7] = b"\1CD001\1"
        volume[80:88] = struct.pack("<I", SETORES) + struct.pack(">I", SETORES)
        volume[156:190] = _registro(b"\0", RAIZ_DO_DISCO, SETOR, True)
        setores.update({16: bytes(volume), RAIZ_DO_DISCO: raiz, PASTA_DATA: data})
        with open(caminho, "wb") as arquivo:
            arquivo.truncate(SETORES * CRU)
            for numero, dados in setores.items():
                arquivo.seek(numero * CRU)
                arquivo.write(_cabecalho(numero) + dados.ljust(SETOR, b"\0"))
        return len(setores)


def _registro(nome, setor, tamanho, pasta):
    """Uma linha de uma pasta ISO 9660."""
    r = bytearray(33 + len(nome) + (len(nome) + 1) % 2)
    r[0] = len(r)
    r[2:10] = struct.pack("<I", setor) + struct.pack(">I", setor)
    r[10:18] = struct.pack("<I", tamanho) + struct.pack(">I", tamanho)
    r[25] = 2 if pasta else 0
    r[32] = len(nome)
    r[33:33 + len(nome)] = nome
    return bytes(r)


def _cabecalho(setor):
    """O começo de um setor cru: a sincronia, o minuto, o segundo e o quadro (em BCD, com 2 s de folga) e o tipo."""
    minuto, segundo, quadro = (lambda q: (q // 4500, q // 75 % 60, q % 75))(setor + 150)
    return b"\0" + b"\xff" * 10 + b"\0" + bytes([*((v // 10 << 4) | v % 10 for v in (minuto, segundo, quadro)), 2]) + b"\0\0\x08\0" * 2


def roteiros():
    """Os dois roteiros de um adversário (notes/ai-scripts.md), que só valem no nível Original: na mão, a carta mais
    forte; no campo, o monstro mais forte ataca o mais fraco."""
    def guarda(onde, valor):
        return struct.pack("<BHB", 0x3F, valor, onde)

    mao = b"".join(guarda(onde, valor) for valor, onde in ((0, 0), (1, 1), (2, 2), (5, 3)))
    mao += bytes([0x1E, 0, 2, 0, 0, 5, 0x2E, 5, 0, 0, 0, 0, 0x22, 0, 6])
    mao += struct.pack("<BBBH", 4, 6, 3, len(mao) + 9) + bytes([0x41, 6, 1, 6, 0x2F, 6, 0x0D])
    campo = b"".join(guarda(onde, valor) for valor, onde in ((0, 0), (1, 1), (3, 3), (255, 4), (5, 6)))
    campo += bytes([0x1E, 0, 1, 0, 0, 5])
    fim = len(campo) + 29
    campo += struct.pack("<BBBH", 4, 5, 0, fim) + bytes([0x22, 6, 7]) + struct.pack("<BBBH", 4, 7, 0, fim - 5)
    campo += bytes([0x1F, 0, 3, 0, 0, 8, 0x0C, 5, 0, 0, 8, 0x0C, 5, 0, 0, 4, 0x0E])
    return mao, campo


def lugares():
    """Os 16 lugares do mapa e as saídas de cada um: o programa os lê no módulo do mapa, e não no código dele."""
    texto = (RAIZ / "src/overlays/overworld/location_table.c").read_text().split("#else", 2)[-1].replace("LOCATION_9_EXIT_Y", "192")
    numeros = [int(n, 0) for n in re.findall(r"-?\b(?:0x[0-9A-Fa-f]+|\d+)\b", texto.split("{", 1)[1])]
    assert len(numeros) == 16 * (10 + 4 * 8), f"{len(numeros)} números na tabela dos lugares"
    tabela = b""
    for i in range(0, len(numeros), 42):
        tabela += struct.pack("<H7h2B", *numeros[i:i + 10])
        tabela += b"".join(struct.pack("<H2hH4B", *numeros[i + j:i + j + 8]) for j in range(10, 42, 8))
    return tabela


def montar(celular=False):
    disco, os_modulos = Disco(), modulos()
    with tempfile.TemporaryDirectory() as pasta:
        jogo_falso.escrever(pasta)
        for nome in (EXE, WA):
            disco.arquivos[nome][:] = (Path(pasta) / nome).read_bytes()
    jogo_falso.pintar_falas(disco.arquivos[WA])
    if celular:
        valores_iniciais(disco, os_modulos)
    for nome, (arquivo, setores, _) in os_modulos.items():
        for setor in setores:
            disco.por(arquivo, setor * SETOR, struct.pack("<I", MODULOS[nome]))
    # O fim das listas de desenho, que a biblioteca gráfica traz no executável (src/pc/compat/libgs_ot.c).
    disco.na_memoria(0x80094714, struct.pack("<5I", 0x04FFFFFF, 0, 0, 0, 0))
    disco.na_memoria(0x80094728, struct.pack("<5I", 0, 0x80000000, 0, 0, 0x00010002))
    # Os endereços de carga que o programa lê no executável (src/game/high_memory_addresses.c, file_bank_addresses.c).
    disco.na_memoria(0x80010000, struct.pack("<14I", 0x80100000, 0x80140000, 0x80180000, 0x8013A000, 0x8017A000, 0x8013B000, 0x8017B000,
                                             0x80135000, 0x80175000, 0x80136000, 0x80176000, 0x80180000, 0x80180000, 0x80185CD4))
    disco.na_memoria(0x800101D8, struct.pack("<2I", 0x80168000, 0x80146000))
    mao, campo = roteiros()
    for terreno in range(7):
        disco.por(WA, (ROTEIROS_DO_DUELO + terreno * UM_TERRENO + NA_MAO) * SETOR, mao)
        disco.por(WA, (ROTEIROS_DO_DUELO + terreno * UM_TERRENO + NO_CAMPO) * SETOR, campo)
    # Uma animação sem nada para ver, que passa por todos os passos que o jogo espera de alguma (o Raigeki conta cinco,
    # um por coluna): progress++, e no sétimo gDuelEffect_bRequestFinished = 1.
    for setor in os_modulos["duel_effects"][1]:
        disco.por(WA, setor * SETOR + 0x2B0, struct.pack("<11I", 0x90E8001D, 0x25080001, 0xA0E8001D, 0x2D090007, 0x15200004, 0,
                                                         0x3C09800A, 0x24080001, 0xA128B261, 0x03E00008, 0))
    disco.por(WA, CENAS, cenas_da_historia.montar())
    for nome in ("overworld_before_coup", "overworld_after_coup"):
        arquivo, setores, carga = os_modulos[nome]
        for setor in setores:
            disco.por(arquivo, setor * SETOR + LUGARES - carga, lugares())
    return disco


# ---- Os valores iniciais, para o celular ----

def enderecos():
    """{módulo ou "SLUS_014.11": {nome: endereço no jogo original}} (config/pc/guest_addresses.txt)."""
    grupos = {}
    for linha in (RAIZ / "config/pc/guest_addresses.txt").read_text().splitlines():
        partes = linha.split()
        if linha.startswith("["):
            grupo = grupos.setdefault(linha.strip("[]"), {})
        elif grupos and len(partes) == 2:
            grupo.setdefault(partes[0], int(partes[1], 16))
    return grupos


class Objeto:
    """O que interessa de um .o de 32 bits: seções, símbolos (nome, valor, tamanho, tipo, seção) e realocações."""

    def __init__(self, caminho):
        self.bytes = b = caminho.read_bytes()
        assert b[:5] == b"\x7fELF\x01", f"{caminho} não é um objeto de 32 bits"
        (inicio,), (cada, quantas, _) = struct.unpack_from("<I", b, 32), struct.unpack_from("<3H", b, 46)
        quantas = quantas or struct.unpack_from("<I", b, inicio + 20)[0]
        self.secoes = [struct.unpack_from("<10I", b, inicio + i * cada) for i in range(quantas)]
        self.simbolos, self.realocacoes = [], {}
        for s in self.secoes:
            if s[1] == 2:                                   # SHT_SYMTAB
                nomes = self.secoes[s[6]][4]
                for em in range(s[4], s[4] + s[5], 16):
                    nome, valor, tamanho, info, _, secao = struct.unpack_from("<IIIBBH", b, em)
                    self.simbolos.append((b[nomes + nome:b.index(b"\0", nomes + nome)].decode("latin1"), valor, tamanho, info & 15, secao))
            elif s[1] == 9:                                 # SHT_REL
                for em in range(s[4], s[4] + s[5], 8):
                    onde, info = struct.unpack_from("<II", b, em)
                    self.realocacoes.setdefault(s[7], {})[onde] = info & 255, info >> 8

    def tem_dados(self, secao):
        """Uma seção com conteúdo, que vai para a memória e não é código."""
        return 0 < secao < len(self.secoes) and self.secoes[secao][1] == 1 and self.secoes[secao][2] & 6 == 2

    def conteudo(self, secao):
        return self.bytes[self.secoes[secao][4]:self.secoes[secao][4] + self.secoes[secao][5]]


def valores_iniciais(disco, os_modulos):
    """Cada variável que o código-fonte inicia, no endereço original dela, com os ponteiros no endereço original do que apontam."""
    grupos, textos, livre = enderecos(), {}, 0x80030000     # livre: no lugar do código, que o programa traz traduzido
    principal = grupos[EXE]
    # O que a versão do PC põe no lugar de uma função do disco (src/pc/cards/passwords.h).
    trocadas = {"CardPassword_RunLibraryMenu": "Main_RunLibraryMenu", "CardPassword_UpdateViewer": "DuelEffect_UpdateCardViewerState"}
    objetos = [o for o in sorted(OBJETOS.glob("src_*.o")) if o.name.startswith(("src_game_", "src_overlays_"))]
    if not objetos:
        sys.exit(f"não há objetos em {OBJETOS}: rode antes python3 tools/pc/build_game32.py")
    for caminho in objetos:
        do_modulo = next((m for m in IMAGENS if caminho.name.startswith(f"src_overlays_{m}_")), None)
        objeto = Objeto(caminho)

        def endereco(nome):
            nome, grupo = trocadas.get(nome, nome), do_modulo
            if "__" in nome and nome.split("__", 1)[0] in IMAGENS:      # o PC põe o módulo na frente do nome repetido
                grupo, nome = nome.split("__", 1)
            return grupos[grupo].get(nome, principal.get(nome)) if grupo else principal.get(nome)

        def destino(simbolo, soma):
            nonlocal livre
            nome, _, _, tipo, secao = objeto.simbolos[simbolo]
            if tipo != 3:                                   # um nome, e não só uma seção (STT_SECTION)
                original = endereco(nome)
                return original + soma if original else 0
            for nome, valor, tamanho, tipo, dele in objeto.simbolos:
                if dele == secao and tipo == 1 and valor <= soma < valor + tamanho and endereco(nome):
                    return endereco(nome) + soma - valor
            texto = objeto.conteudo(secao)[soma:]           # um texto sem nome
            texto = texto[:texto.index(b"\0") + 1]
            if texto not in textos:
                textos[texto] = livre
                disco.na_memoria(livre, texto)
                livre += (len(texto) + 3) & ~3
            return textos[texto]

        for nome, valor, tamanho, tipo, secao in objeto.simbolos:
            onde = endereco(nome)
            if tipo != 1 or not tamanho or not objeto.tem_dados(secao) or onde is None:
                continue
            dados = bytearray(objeto.conteudo(secao)[valor:valor + tamanho])
            for em, (como, simbolo) in objeto.realocacoes.get(secao, {}).items():
                if valor <= em < valor + tamanho:
                    assert como == 1, f"{caminho.name}: {nome}: realocação {como}"
                    struct.pack_into("<I", dados, em - valor, destino(simbolo, *struct.unpack_from("<I", dados, em - valor)))
            imagens = [os_modulos[i] for i in IMAGENS[do_modulo]] if do_modulo else []
            if imagens and 0 <= onde - imagens[0][2] < TAMANHO_DE_UM_MODULO:
                for arquivo, setores, carga in imagens:
                    for setor in setores:
                        disco.por(arquivo, setor * SETOR + onde - carga, dados)
            else:
                disco.na_memoria(onde, dados)


if __name__ == "__main__":
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("saida", type=Path)
    opcoes.add_argument("--celular", action="store_true", help="com os valores iniciais que o aplicativo lê no disco")
    opcoes = opcoes.parse_args()
    print(montar(opcoes.celular).gravar(opcoes.saida), "setores com dados")
