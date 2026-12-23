"""O banco de cenas da campanha do disco de mentira: a história inteira, do quarto do Simon aos créditos.

Os números das cenas, dos textos e das marcas estão no que o projeto publica (notes/research/the-game.md, notes/text-control-bytecode.md
e os textos de languages/). Que cena mostra que texto é dedução minha, pelas marcas que cada uma olha e pelo que os textos dizem: o
roteiro de verdade está no disco. Um comando por linha:

    fala T        abre o texto T                     se M rótulo     vai para o rótulo se a marca M está posta
    loja T C      a loja (texto T, volta na cena C)   vai rótulo      vai para o rótulo (ou para o começo da cena, com cena:N)
    mapa L        abre o mapa no lugar L              fim             fim de jogo
    nada          a cena para aqui                    creditos        o fim da história
    imagem        troca a imagem do fundo, o que acende a tela; toda cena começa com uma

Os lugares do mapa são 0 a 15, e entrar no lugar L começa a cena 20 + L (em hexadecimal). A marca 20 é "venceu o adversário 1",
a 21 "o adversário 2" e assim por diante; a 47, "voltou ao Egito"; a 6F, "o Seto marcou o duelo"."""
import struct

BYTES, CENAS, PARADA = 0x1000, 199, 0x18E   # o banco, quantas cenas tem e, logo depois dos números, uma que só para

# As dos nove duelos do torneio que o disco tem: a loja, a fala de abertura e a cena de quem salva ali.
PRIMEIRA_LOJA = 0x31
LOJAS = [0x054A, 0x056C, 0x056D, 0x056E, 0x056F, 0x0570, 0x0571, 0x0572, 0x0573]
ABERTURAS = [0x054B, 0x054E, 0x0551, 0x0554, 0x0557, 0x055D, 0x0560, 0x0563, 0x0566]
VITORIAS = [0x054C, 0x054F, 0x0552, 0x0555, 0x055B, 0x055E, 0x0561, 0x0564, 0x0567]
DERROTAS = [0x054D, 0x0550, 0x0553, 0x0556, 0x055C, 0x055F, 0x0562, 0x0565, 0x0568]
PRIMEIRO_DUELO, VENCEU_O_KAIBA = 0x76, 0x86

HISTORIA = """
30: fala 0546 | fala 0501 | mapa 14

# O Egito, antes do golpe
2E: se 47 depois | se 26 noite | se 20 conto | fala 0502 | mapa 14
    conto: se 48 vazio | fala 0505 | mapa 14
    vazio: fala 0506 | mapa 14
    noite: fala 053F | nada
    depois: fala 057D | mapa 14
2C: se 47 depois | se 26 noite | fala 0507 | mapa 12
    noite: fala 052C | mapa 12
    depois: se 5A vazio | fala 0583 | mapa 15
    vazio: fala 0584 | mapa 12
2A: fala 051F | mapa 10
2B: se 6F magos | vai guarda
    magos: se 4D guarda | fala 053D | mapa 11
    guarda: fala 053C | mapa 11
2D: se 47 vazio | fala 053E | loja 05F9 2D | mapa 13
    vazio: fala 0584 | mapa 13
60: fala 0503 | mapa 14
62: fala 0517 | mapa 12
64: fala 0519 | mapa 12
66: fala 051B | mapa 12
68: fala 051D | mapa 12
6A: fala 0525 | mapa 12
6C: fala 0529 | mapa 12
6E: fala 0534 | mapa 12
70: fala 0537 | mapa 12
72: fala 053A | mapa 12
61: fala 0504 | fim
63: fala 0518 | fim
65: fala 051A | fim
67: fala 051C | fim
69: fala 051E | fim
6B: fala 0526 | fim
6D: fala 052A | fim
6F: fala 0535 | fim
71: fala 0538 | fim
73: fala 053B | fim
74: fala 0545 | nada
75: fala 0544 | fala 0547 | vai cena:31

# Depois do torneio: a volta ao Egito
86: fala 0567 | imagem | fala 056A | imagem | fala 057B | mapa 5
25: fala 057C | mapa 5
23: fala 0575 | mapa 3
2F: fala 05D8 | loja 05F9 2F | mapa 15
21: se 37 vazio | fala 0596 | mapa 1
    vazio: fala 0597 | mapa 1
22: se 3B vazio | fala 05AA | mapa 2
    vazio: fala 05AB | mapa 2
24: se 35 vazio | fala 058C | mapa 4
    vazio: fala 058D | mapa 4
26: se 39 vazio | fala 05A0 | mapa 6
    vazio: fala 05A1 | mapa 6
28: se 3D vazio | fala 05B4 | mapa 8
    vazio: fala 05B5 | mapa 8
29: fala 05D9 | mapa 9
88: fala 057E | mapa 14
8A: fala 0590 | mapa 4
8C: fala 0595 | mapa 4
8E: fala 059A | mapa 1
90: fala 059F | mapa 1
92: fala 05A4 | mapa 6
94: fala 05A9 | mapa 6
96: fala 05AE | mapa 2
98: fala 05B3 | mapa 2
9A: fala 05B8 | mapa 8
9C: fala 05BD | mapa 8
9E: fala 05C5 | nada
A0: fala 05C7 | imagem | fala 05C8 | nada
A2: fala 05CA | imagem | fala 05CB | nada
A4: fala 05CD | fala 05CE | nada
A6: fala 05D4 | nada
A8: fala 05D6 | creditos
B1: fala 05E3 | mapa 15
B3: fala 05E5 | mapa 15
B5: fala 05E7 | mapa 15
B7: fala 05E9 | mapa 15
B9: fala 05F2 | mapa 15
BB: fala 05F4 | mapa 15
89: fala 057F | fim
8B: fala 058F | fim
8D: fala 0594 | fim
8F: fala 0599 | fim
91: fala 059E | fim
93: fala 05A3 | fim
95: fala 05A8 | fim
97: fala 05AD | fim
99: fala 05B2 | fim
9B: fala 05B7 | fim
9D: fala 05BC | fim
9F: fala 05C4 | fim
A1: fala 05C6 | fim
A3: fala 05C9 | fim
A5: fala 05CC | fim
A7: fala 05D3 | fim
A9: fala 05D5 | fim
B2: fala 05E4 | fim
B4: fala 05E6 | fim
B6: fala 05E8 | fim
B8: fala 05EA | fim
BA: fala 05F3 | fim
BC: fala 05F5 | fim
"""


def _do_torneio():
    """A loja e a abertura antes de cada duelo, e o que vem depois de ganhar e de perder."""
    linhas = []
    for r, (loja, abertura, venceu, perdeu) in enumerate(zip(LOJAS, ABERTURAS, VITORIAS, DERROTAS)):
        linhas.append(f"{PRIMEIRA_LOJA + r:02X}: loja {loja:04X} {PRIMEIRA_LOJA + r:02X} | fala {abertura:04X} | nada")
        if PRIMEIRO_DUELO + 2 * r != VENCEU_O_KAIBA:
            linhas.append(f"{PRIMEIRO_DUELO + 2 * r:02X}: fala {venceu:04X} | vai cena:{PRIMEIRA_LOJA + r + 1:02X}")
        linhas.append(f"{PRIMEIRO_DUELO + 2 * r + 1:02X}: fala {perdeu:04X} | fim")
    return "\n".join(linhas)


def montar():
    """O banco: o lugar de cada cena, em dois bytes, e os comandos delas (Script_RunTick, src/game/script_scene.c)."""
    simples, imagem = {"nada": 0x00, "fim": 0x12, "creditos": 0x13}, b"\x01\0\0"
    codigo, onde, faltam, cena = bytearray(), {}, [], None
    for linha in (HISTORIA + _do_torneio()).splitlines():
        for comando in linha.split("#")[0].split("|"):
            while (palavras := comando.split()) and palavras[0].endswith(":"):
                nome, comando = palavras[0][:-1], comando.split(":", 1)[1]
                if len(nome) == 2:                  # duas letras em hexadecimal: uma cena; o resto são rótulos dela
                    cena, nome = nome, "cena:" + nome
                assert (cena, nome) not in onde, f"{cena}: {nome} está duas vezes"
                onde[None if nome.startswith("cena:") else cena, nome] = len(codigo)
                if nome.startswith("cena:"):
                    codigo += imagem
            if not palavras:
                continue
            o_que, *valores = palavras
            if o_que in simples:
                codigo.append(simples[o_que])
            elif o_que == "imagem":
                codigo += imagem
            elif o_que == "fala":
                codigo += struct.pack("<BH", 0x02, int(valores[0], 16))
            elif o_que == "mapa":
                codigo += bytes([0x08, int(valores[0])])
            elif o_que == "loja":
                codigo += struct.pack("<BHH", 0x0D, int(valores[0], 16), int(valores[1], 16))
            elif o_que in ("se", "vai"):
                codigo += struct.pack("<BH", 0x03, int(valores[0], 16)) if o_que == "se" else b"\x0c"
                faltam.append((len(codigo), cena, valores[-1]))
                codigo += b"\0\0"
            else:
                raise ValueError(f"comando desconhecido: {comando.strip()}")
    comeco = PARADA + 2
    for em, cena, nome in faltam:
        struct.pack_into("<H", codigo, em, comeco + onde[None if nome.startswith("cena:") else cena, nome])
    banco = bytearray(struct.pack("<H", PARADA) * CENAS + b"\0\0") + codigo
    for (_, nome), em in onde.items():
        if nome.startswith("cena:"):
            struct.pack_into("<H", banco, 2 * int(nome[5:], 16), comeco + em)
    assert len(banco) <= BYTES, f"o banco de cenas tem {len(banco)} bytes; cabem {BYTES}"
    return bytes(banco.ljust(BYTES, b"\0"))
