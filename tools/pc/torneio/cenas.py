"""As cenas novas da história: lê roteiro.txt e escreve o que o jogo lê
(story/scenes.json e story/text-pt.txt, text-en.txt do mod do torneio; o
formato está em src/pc/free_duel/story.h e em notes/historia.md).

O roteiro, linha por linha:

    == nome                 começa uma cena
    @onde 053C 051F         ela vem antes do texto original com um desses números
    @depois-de 05D6         ou depois dele
    @na-marca 6E            ou onde um texto põe essa marca da história
    @no-duelo Seto 3rd      ou logo antes de um texto começar esse duelo do disco,
                            que vem depois dela; pede @uma-vez
    @em-vez-do-original     no lugar do original, que não é contado
    @se marca, @sem marca   só com a marca posta, só sem ela (MARCAS e DO_JOGO)
    @se-uma marca marca     com pelo menos uma delas
    @uma-vez marca          uma vez só, e a marca lembra
    @sempre                 mesmo com a opção "Cenas novas na história" do mod desligada
    @volta loja             depois do duelo, volta à loja de onde o jogador veio
    @derrota repete         perder o duelo não é fim de jogo: dá para tentar outra vez

    simon: Fala.            a fala de alguém, com o retrato (RETRATOS ou um adversário novo)
    [simon]: Fala.          a dele quando já está em cena, grande: sem retrato
    - Narração.             sem retrato
    = Line.                 a linha de cima em inglês
    ? Sim -> a | Não -> b   uma pergunta, e para que rótulo cada resposta vai
    :a                      um rótulo                 -> a      vai para ele
    !se marca a             vai para ele com a marca posta; !sem, sem ela
    !duelo quem campo musica          o duelo, que fecha a cena
    !duelo-do-disco Seto 3rd          um do disco, com o que vem depois dele
    !mapa 15                o mapa aberto nesse lugar, que também fecha a cena
    !marca nome             põe uma marca; !tira, apaga
    !libera Heishin         põe no Duelo Livre um adversário do disco
    !musica 7180            troca a música
    !entra 24               a figura grande de alguém entra em cena; !sai 24
    !sem-retrato            tira o retrato de quem falou por último, antes disso
    !imagem 05 00           troca o fundo; !escurece 1E  apaga e acende a tela
    !acende                 acende a tela, que o texto original deixou apagada; !apaga
    !pagina                 fecha a página que o texto original deixou aberta
    + bloco                 o que está em "== *bloco"

" / " numa fala força uma página nova; o resto se divide sozinho, frase por
frase, em páginas de até três linhas de 32 letras. NOME é o nome do jogador.

Uma cena com duelo tem três marcas, pelo nome dela: ana-conhecida, ana-vencida
e ana-contou. "ana" é o primeiro encontro, "ana-volta" vem enquanto o duelo não
for ganho, e "ana-venceu", uma vez, depois disso; as duas herdam os @ dela."""
import functools
import re
from pathlib import Path

from adversarios import HISTORIA, JOGO, RIVAIS

# A opção do mod que liga as cenas. Desligada, fica a história do disco com o que
# as cenas @sempre mudam (não há mais atalho no começo, e do fim se pode voltar à
# cidade) e o torneio de 18.
OPCAO = {"key": "cenas", "label": "Cenas novas na história", "type": "bool", "default": 1, "restart": True,
         "description": "Desligado, fica só a história do disco. O torneio de 18 continua."}

LINHAS, LETRAS = 3, 32
LETRAS_DO_NOME = 7          # o nome do jogador, no espaço que ele pode ocupar
MAXIMO_DE_CENAS, MAXIMO_DE_ROTULOS, MAXIMO_DE_TEXTO = 128, 48, 0x4000      # story.c: SCENES_MAX, LABELS_MAX, TEXT_MAX

# As marcas livres vão de 0x70 a 0x11F. Um jogo salvo guarda os números: eles
# não mudam de dono, nem se uma cena sair.
COM_DUELO = {                       # conhecida, vencida, contou
    "mana": 0x70, "mahad": 0x73, "isis-sacerdotisa": 0x76, "ladrao": 0x7A, "solomon": 0x80,
    "joey-reino": 0x84, "yugi": 0x87, "mana-maga": 0x90, "shada": 0x93, "mahad-mago": 0x96,
    "karim": 0x99, "kisara": 0x9C, "rei-dos-ladroes": 0x9F, "yami-yugi": 0xA2, "aknadin": 0xA5,
    "odion": 0xB4, "noah": 0xB7, "rafael": 0xBA, "marik": 0xBD, "dartz": 0xC0,
}
MARCAS = {
    "cartas-em-branco": 0x79, "sonho-do-kaiba": 0x83, "so-o-bakura": 0x8A, "a-pedra-do-pegasus": 0x8B,
    "vespera": 0x8C, "de-onde-voce-e": 0x8D, "chegada": 0x8E,
    # Os duelos em fila do fim: até onde o jogador já chegou.
    "neku-espera": 0xA8, "heishin-espera": 0xA9, "seto-espera": 0xAA, "darknite-espera": 0xAB,
    "nitemare-espera": 0xAC, "saiu-do-labirinto": 0xAD, "seto-no-labirinto": 0xAE, "forasteiros": 0xAF,
}
RIVAL_VENCIDO = 0xD0                # mais o lugar do rival no torneio
TEMA = 0x100                        # 0x100 a 0x10B, os temas de iniciais.py
# As que o próprio jogo põe.
DO_JOGO = {
    "seto-vencido": 0x26, "voltou-ao-egito": 0x47, "mapa-das-ruinas": 0x51, "mapa-dos-santuarios": 0x54,
    "festival": 0x6F,
    # Os cinco Sumos Magos: mar, floresta, montanha, deserto e campina.
    "secmeton-vencido": 0x35, "anubisius-vencido": 0x37, "atenza-vencida": 0x39, "martis-vencido": 0x3B,
    "kepura-vencido": 0x3D,
    "labirinto-vencido": 0x3E, "teana-salva": 0x3F, "jono-avisou": 0x5B, "foi-buscar-a-teana": 0x5C,
    "reviu-o-velho": 0x5E,
    # Os cinco vencidos, com a Teana a salvo: o Grande Santuário abre. Se ela
    # ainda está presa, o jogo põe a outra no lugar, e do labirinto vai direto
    # ao Santuário das Trevas, sem volta; aqui não mais ("a volta", no roteiro).
    "magos-vencidos": 0x5D, "magos-vencidos-cedo": 0x6D,
}
LIVRE = 0x6E0                       # mais o número do adversário: está no Duelo Livre
# Os números de quem uma cena do roteiro cita, entre os do disco.
NO_DISCO = {"Heishin": 0x08, "Labyrinth Mage": 0x1F, "Seto 2nd": 0x20, "Guardian Neku": 0x22, "Heishin 2nd": 0x23,
            "Seto 3rd": 0x24, "DarkNite": 0x25, "Nitemare": 0x26}

# Os retratos pequenos que toda cena do disco tem ({fx NN}).
RETRATOS = {"simon": 0x41, "jono": 0x42, "teana": 0x43, "seto": 0x44, "heishin": 0x46, "yugi": 0x49, "joey": 0x4B,
            "shadi": 0x4C, "sadin": 0x4D, "locutor": 0x54, "bakura": 0x55, "pegasus": 0x56, "isis": 0x57,
            "kaiba": 0x58}
# Quem já está em cena, grande, quando fala: a caixa vem sem retrato.
EM_CENA = {"velho", "tea"}

ROTEIRO = Path(__file__).resolve().with_name("roteiro.txt")
FRASE = re.compile(r"(?<=[.!?:;])(?<!\.\.\.)['\"]?\s+|(?<=\.\.\.)\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÀÇ'\"])")


class Erro(Exception):
    pass


def _tema(nome):
    limpo = nome.lower().translate(str.maketrans("ãáâàéêíóôõúç", "aaaaeeiooouc"))
    return "tema-" + limpo


def marca(nome):
    """O número de uma marca, pelo nome dela ou como ele é."""
    import iniciais
    if nome in MARCAS:
        return MARCAS[nome]
    if nome in DO_JOGO:
        return DO_JOGO[nome]
    if re.fullmatch(r"[0-9A-F]{2,3}", nome):
        return int(nome, 16)
    for tema in iniciais.TEMAS:
        if nome == _tema(tema["nome"]):
            return tema["marca"]
    achado = re.fullmatch(r"(.+)-(conhecid[ao]|vencid[ao]|contou)", nome)
    if achado:
        qual = ("conhecid", "vencid", "contou").index(re.sub(r"(id)[ao]$", r"\1", achado[2]))
        if achado[1] in COM_DUELO:
            return COM_DUELO[achado[1]] + qual
        if achado[1] in RIVAIS and qual == 1:
            return RIVAL_VENCIDO + list(RIVAIS).index(achado[1])
    raise Erro(f"marca desconhecida: {nome}")


def no_disco(nome):
    if nome not in NO_DISCO:
        raise Erro(f"falta o número de {nome} em NO_DISCO")
    return NO_DISCO[nome]


@functools.lru_cache(maxsize=None)
def duelo_do_disco(nome):
    """O código com que o texto do disco começa o duelo contra ele, com as cenas de depois, o terreno e a música."""
    texto_ = (ROTEIRO.parents[3] / "languages/pt.txt").read_text(encoding="utf-8")
    codigos = set(re.findall(r"\{f8 0D %02X [^}]*\}" % no_disco(nome), texto_))
    if len(codigos) != 1:
        raise Erro(f"o duelo contra {nome} começa de {len(codigos)} jeitos nos textos do disco")
    return codigos.pop()


# --- leitura -------------------------------------------------------------------

def ler(caminho=ROTEIRO):
    """O roteiro: [(nome, {chave: valores}, [passos])], na ordem do arquivo."""
    cenas, blocos, atual = [], {}, None
    linhas = [(n, linha.strip()) for n, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), 1)]
    linhas = [(n, linha) for n, linha in linhas if linha and not linha.startswith("#")]
    i = 0
    while i < len(linhas):
        n, linha = linhas[i]
        i += 1

        def ingles():
            nonlocal i
            if i >= len(linhas) or not linhas[i][1].startswith("= "):
                raise Erro(f"linha {n}: falta o inglês embaixo")
            i += 1
            return linhas[i - 1][1][2:].strip()
        if linha.startswith("== "):
            nome = linha[3:].strip()
            atual = ({}, [])
            if nome.startswith("*"):
                blocos[nome[1:]] = atual[1]
            else:
                if any(nome == outra for outra, _, _ in cenas):
                    raise Erro(f"linha {n}: a cena {nome} está duas vezes")
                cenas.append((nome, *atual))
            continue
        if atual is None:
            raise Erro(f"linha {n}: fora de uma cena")
        chaves, passos = atual
        if linha.startswith("@"):
            chave, *valores = linha[1:].split()
            chaves.setdefault(chave, []).extend(valores)
        elif linha.startswith("+ "):
            passos.extend(blocos[linha[2:].strip()])
        elif linha.startswith(":"):
            passos.append((n, "rotulo", linha[1:]))
        elif linha.startswith("-> "):
            passos.append((n, "vai", linha[3:].strip()))
        elif linha.startswith("? "):
            respostas = [parte.split("->") for parte in linha[2:].split("|")]
            em_ingles = [parte.strip() for parte in ingles().split("|")]
            if any(len(r) != 2 for r in respostas) or len(em_ingles) != len(respostas):
                raise Erro(f"linha {n}: respostas sem rótulo, ou em número diferente em inglês")
            passos.append((n, "pergunta", [r[1].strip() for r in respostas],
                           {"pt": [r[0].strip() for r in respostas], "en": em_ingles}))
        elif linha.startswith("!"):
            comando, *valores = linha[1:].split()
            passos.append((n, comando, *([" ".join(valores)] if comando in ("duelo-do-disco", "libera") else valores)))
        elif linha.startswith("- "):
            passos.append((n, "fala", None, {"pt": linha[2:].strip(), "en": ingles()}))
        else:
            quem, dois_pontos, fala = linha.partition(": ")
            if not dois_pontos or " " in quem:
                raise Erro(f"linha {n}: não entendi: {linha}")
            passos.append((n, "fala", quem, {"pt": fala.strip(), "en": ingles()}))
    return cenas


# --- as páginas ------------------------------------------------------------------

def _tamanho(texto):
    return len(texto.replace("NOME", "N" * LETRAS_DO_NOME))


def _linhas(texto, n):
    """O texto em até `n` linhas, as mais iguais que dá, ou None se não couber."""
    palavras = texto.split()
    larguras = [_tamanho(p) for p in palavras]

    @functools.lru_cache(maxsize=None)
    def melhor(i, faltam):
        if i == len(palavras):
            return 0, ()
        if not faltam:
            return None
        saida, largura = None, -1
        for j in range(i, len(palavras)):
            largura += 1 + larguras[j]
            if largura > LETRAS:
                break
            resto = melhor(j + 1, faltam - 1)
            if resto and (saida is None or resto[0] + (LETRAS - largura) ** 2 < saida[0]):
                saida = resto[0] + (LETRAS - largura) ** 2, (j + 1, *resto[1])
        return saida
    for quantas in range(1, n + 1):
        achado = melhor(0, quantas)
        if achado:
            cortes = (0, *achado[1])
            return [" ".join(palavras[a:b]) for a, b in zip(cortes, cortes[1:])]
    return None


def paginas(texto):
    """As páginas de uma fala: as que " / " manda e, dentro delas, tantas
    frases quantas couberem em cada uma."""
    saida = []
    for parte in texto.split(" / "):
        frases = [f for f in FRASE.split(parte.strip()) if f]
        atual = ""
        for frase in frases:
            junto = f"{atual} {frase}".strip()
            if _linhas(junto, LINHAS):
                atual = junto
                continue
            if not _linhas(frase, LINHAS):
                raise Erro(f"frase comprida demais para uma página: {frase!r}")
            saida.append(_linhas(atual, LINHAS))
            atual = frase
        saida.append(_linhas(atual, LINHAS))
    return saida


# --- o texto do jogo ---------------------------------------------------------------

def _retrato(quem, como=""):
    if quem in RETRATOS:
        return f"{{fx {RETRATOS[quem]:02X} {'80' if como == 'off' else '00'}}}"
    if quem not in HISTORIA and quem not in RIVAIS:
        raise Erro(f"quem é {quem}?")
    return f"{{face {quem}{' off' if como else ''}}}"


def _troca(de, para):
    if de == para:
        return ""
    return (_retrato(de, "off") if de else "") + (_retrato(para) if para else "")


def escrever(passos, idioma):
    """O texto de uma cena, como text-<idioma>.txt o tem."""
    com = {}                        # o retrato que está na tela em cada rótulo
    for _ in range(4):              # até os caminhos que chegam a um rótulo concordarem
        chegam, saida = {}, []
        na_tela, aberto = None, True

        def chega(rotulo, por_salto):
            """O código que deixa a tela como o rótulo a espera."""
            chegam.setdefault(rotulo, set()).add(na_tela)
            if por_salto and rotulo in com:
                return _troca(na_tela, com[rotulo])
            return ""
        for n, tipo, *valores in passos:
            if not aberto and tipo != "rotulo":
                raise Erro(f"linha {n}: nada chega aqui")
            if tipo == "fala":
                quem = None if valores[0] in EM_CENA or (valores[0] or "").startswith("[") else valores[0]
                saida.append(_troca(na_tela, quem))
                na_tela = quem
                try:
                    for pagina in paginas(valores[1][idioma]):
                        saida.append("\n".join(pagina).replace("NOME", "{call L125A}") + "{page}")
                except Erro as erro:
                    raise Erro(f"linha {n}: {erro}") from None
            elif tipo == "pergunta":
                respostas = valores[1][idioma]
                for resposta in respostas:
                    if len(resposta) + 2 > LETRAS:
                        raise Erro(f"linha {n}: resposta comprida demais: {resposta}")
                for rotulo in valores[0]:
                    chega(rotulo, False)
                saida.append(f"{{choice {len(respostas):02}}}" + "\n".join(f"«{r}»" for r in respostas) +
                             f"\n{{choose 80 {' '.join('@' + r for r in valores[0])}}}\n\n")
                aberto = False
            elif tipo == "rotulo":
                if aberto:
                    saida.append(chega(valores[0], True) + f"{{jump @{valores[0]}}}\n\n")
                saida.append(f"{{:@{valores[0]}}}\n")
                na_tela, aberto = com.get(valores[0]), True
            elif tipo == "vai":
                saida.append(chega(valores[0], True) + f"{{jump @{valores[0]}}}\n\n")
                aberto = False
            elif tipo in ("se", "sem"):
                chega(valores[1], False)
                saida.append(f"{{if {marca(valores[0]) | (0x8000 if tipo == 'sem' else 0):04X} @{valores[1]}}}")
            elif tipo == "duelo":
                campo, musica = (valores[1:] + ["00", "7200"][len(valores) - 1:])[:2]
                saida.append(f"{{duel {valores[0]} {campo} {musica}}}{{end}}\n\n")
                aberto = False
            elif tipo in ("imagem", "entra", "sai") and na_tela:
                raise Erro(f"linha {n}: !{tipo} com o retrato de {na_tela} na tela: antes, !sem-retrato")
            elif tipo == "sem-retrato":
                saida.append(_troca(na_tela, None))
                na_tela = None
            elif tipo in ("duelo-do-disco", "mapa"):
                codigo = duelo_do_disco(valores[0]) if tipo != "mapa" else f"{{f8 14 {int(valores[0]):02X}}}"
                saida.append(_troca(na_tela, None) + f"{{f8 11 00}}{codigo}{{end}}\n\n")
                aberto = False
            elif tipo in ("marca", "tira", "libera"):
                numero = LIVRE + no_disco(valores[0]) if tipo == "libera" else marca(valores[0])
                saida.append(f"{{set {numero | (0xC000 if tipo == 'tira' else 0x4000):04X}}}")
            elif tipo == "musica":
                saida.append(f"{{f8 0E {valores[0][2:]} {valores[0][:2]}}}")
            elif tipo in ("entra", "sai"):
                saida.append(f"{{fx {valores[0]} {'00' if tipo == 'entra' else '80'}}}")
            elif tipo == "imagem":
                saida.append("{f8 15 A1}{state 05 %s}{f8 15 A0}" % " ".join(valores))
            elif tipo == "escurece":
                saida.append("{f8 15 A1}{state 0F %s 00}{f8 15 A0}" % valores[0])
            elif tipo in ("acende", "apaga"):
                saida.append("{f8 15 A0}" if tipo == "acende" else "{f8 15 A1}")
            elif tipo == "pagina":
                saida.append("{page}")
            else:
                raise Erro(f"linha {n}: comando desconhecido: !{tipo}")
        if aberto:
            saida.append(_troca(na_tela, None) + "{f8 16}{end}")
        novos = {rotulo: next(iter(quais)) if len(quais) == 1 else None for rotulo, quais in chegam.items()}
        if novos == com:
            return "".join(saida).strip() + "\n"
        com = novos
    raise Erro("os retratos dos rótulos não se acertam")


# --- as cenas -----------------------------------------------------------------------

def _base(nome):
    """O nome da cena de duelo a que esta pertence, e a parte: 0 depois de
    vencer, 1 o encontro, 2 a volta."""
    for fim, parte in (("-venceu", 0), ("-volta", 2)):
        if nome.endswith(fim) and nome[:-len(fim)] in COM_DUELO:
            return nome[:-len(fim)], parte
    return nome, 1


def _montar():
    """As cenas na ordem em que o jogo as procura: ele conta a primeira que
    servir, e por isso o que vem depois de vencer passa na frente."""
    roteiro = ler()
    chaves = {nome: quais for nome, quais, _ in roteiro}
    cenas = []
    for nome, _, passos in roteiro:
        base, parte = _base(nome)
        suas = chaves[base]
        cena = {"id": nome}
        for chave, no_jogo in (("onde", "before"), ("depois-de", "follows")):
            if chave in suas:
                numeros = [f"0x{int(v, 16):04X}" for v in suas[chave]]
                cena[no_jogo] = numeros if len(numeros) > 1 else numeros[0]
        if "na-marca" in suas:
            cena["at_flag"] = f"0x{marca(suas['na-marca'][0]):X}"
        if "no-duelo" in suas:
            cena["at_duel"] = " ".join(suas["no-duelo"])
        if "em-vez-do-original" in suas:
            cena["instead"] = True
        if "sempre" not in suas:
            cena["setting"] = OPCAO["key"]
        se, sem = [marca(v) for v in suas.get("se", [])], [marca(v) for v in suas.get("sem", [])]
        uma = [marca(v) for v in suas.get("se-uma", [])]
        duelo = any(passo[1] == "duelo" for passo in passos)
        if base in COM_DUELO:
            conhecida, vencida, contou = range(COM_DUELO[base], COM_DUELO[base] + 3)
            tem_volta = base + "-volta" in chaves
            if parte == 0:
                se, sem, uma = [vencida], [], []
                cena["once"] = contou
            elif parte == 2:
                se, uma = [conhecida], []       # quem já o conhece passou pelas outras
                sem.append(vencida)
            elif tem_volta:
                cena["once"] = conhecida
                sem.append(vencida)
            else:
                sem.append(vencida)     # sem volta: enquanto não for vencida, é sempre esta
            if duelo:
                cena["won"] = vencida
        elif "uma-vez" in suas:
            cena["once"] = marca(suas["uma-vez"][0])
        if se:
            cena["if"] = se
        if uma:
            cena["any"] = uma
        if sem:
            cena["unless"] = sem
        if duelo and suas.get("volta") == ["loja"]:
            cena["after"] = "shop"
        if duelo and suas.get("derrota") == ["repete"]:
            cena["loss"] = "again"
        for chave in ("once", "won"):
            if chave in cena:
                cena[chave] = f"0x{cena[chave]:X}"
        for chave in ("if", "any", "unless"):
            if chave in cena:
                numeros = [f"0x{v:X}" for v in cena[chave]]
                cena[chave] = numeros if len(numeros) > 1 else numeros[0]
        cenas.append((parte, cena, passos))
    return [(cena, passos) for _, cena, passos in sorted(cenas, key=lambda c: c[0])]


@functools.lru_cache(maxsize=None)
def _cenas():
    return _montar()


def cenas_json():
    return {"scenes": [cena for cena, _ in _cenas()]}


def texto(idioma):
    return "\n".join(f"[{cena['id']}]\n{escrever(passos, idioma)}" for cena, passos in _cenas())


# --- a tela, acesa ou apagada ---------------------------------------------------------

CODIGO = re.compile(r"\{(?:f8 15 (?P<tela>[0-9A-F]{2})|:(?P<rotulo>[^}]+)|(?:jump|if \w+|choose \w+) (?P<para>[^}]+)|"
                    r"(?P<pagina>page)|(?P<fim>end)|(?P<duelo>f8 0D|f8 14|duel)[^}]*)\}")


@functools.lru_cache(maxsize=None)
def _tela(texto_, inicio=0):
    """Por onde um texto passa a partir de `inicio`, seguindo os saltos: o que cada caminho faz primeiro com a tela (True
    acende, False apaga, None nada), se já havia uma página antes disso, e como ela está quando ele acaba."""
    rotulos = {m["rotulo"]: m.end() for m in CODIGO.finditer(texto_) if m["rotulo"]}
    fila, vistos, comecos, fins = [(inicio, None, False)], set(), set(), set()
    while fila:
        lugar, acesa, falou = fila.pop()
        while (lugar, acesa, falou) not in vistos:
            vistos.add((lugar, acesa, falou))
            codigo = CODIGO.search(texto_, lugar)
            if not codigo:
                break
            lugar = codigo.end()
            if codigo["tela"]:
                if acesa is None:
                    comecos.add((not int(codigo["tela"], 16) & 1, falou))
                acesa = not int(codigo["tela"], 16) & 1
            elif codigo["pagina"]:
                falou = True
            elif codigo["para"]:
                fila += [(rotulos[p], acesa, falou) for p in codigo["para"].split() if p in rotulos]
                if not codigo[0].startswith("{if"):
                    break
            elif codigo["fim"]:
                fins.add(acesa)
                break
            elif codigo["duelo"]:
                break
    return comecos, fins


def _tela_errada(cena, texto_dela, disco):
    """Se a cena é contada com a tela apagada, ou devolve ao texto original uma tela que ele não espera."""
    numeros = [cena.get("follows") or cena.get("before", [])]
    numeros = numeros[0] if isinstance(numeros[0], list) else numeros
    comecos, fins = _tela(texto_dela)
    for numero in numeros:
        acha = re.search(rf"^\[[0-9A-F ]*\b{int(numero, 16):04X}\b[0-9A-F ]*\]", disco, re.M)
        if not acha:
            yield f"não há um texto {numero} no jogo"
            continue
        dele, fim_dele = _tela(disco, acha.end())
        if "follows" not in cena:
            if any(acende and not falou for acende, falou in dele):
                yield f"o texto {numero} começa com a tela apagada"
            if False in fins:
                yield "ela acaba com a tela apagada"
            continue
        # Um caminho que não mexe na tela a deixa como a cena do disco a pôs: acesa.
        apagada = {acesa is False for acesa in fim_dele}
        if len(apagada) != 1:
            yield f"o texto {numero} acaba às vezes com a tela apagada, às vezes não"
        elif apagada == {True} and (not comecos or any(falou or not acende for acende, falou in comecos) or fins != {False}):
            yield f"o texto {numero} acaba com a tela apagada: a cena começa com !acende e acaba com !apaga"
        elif apagada == {False} and False in fins:
            yield "ela acaba com a tela apagada"


def conferir():
    """O que o roteiro tem de errado."""
    import iniciais
    try:
        cenas = _cenas()
    except (Erro, KeyError) as erro:
        return [f"roteiro.txt: {erro}"]
    erros = []
    usadas = {}
    for nome, numero in [(f"{base}-{i}", n + i) for base, n in COM_DUELO.items() for i in range(3)] + \
            list(MARCAS.items()) + [(f"rival {i + 1}", RIVAL_VENCIDO + i) for i in range(len(RIVAIS))] + \
            [(tema["nome"], tema["marca"]) for tema in iniciais.TEMAS]:
        if numero in usadas or not 0x70 <= numero <= 0x11F:
            erros.append(f"roteiro.txt: a marca {numero:X} ({nome}) é de {usadas.get(numero, 'um texto do jogo')}")
        usadas[numero] = nome
    if len(cenas) > MAXIMO_DE_CENAS:
        erros.append(f"roteiro.txt: {len(cenas)} cenas; cabem {MAXIMO_DE_CENAS}")
    do_jogo = {idioma: (ROTEIRO.parents[3] / "languages" / f"{arquivo}.txt").read_text(encoding="utf-8")
               for idioma, arquivo in (("pt", "pt"), ("en", "en-eu"))}
    letras = set("".join(do_jogo.values()))
    com_duelo = set()
    for cena, passos in cenas:
        nome = cena["id"]
        com_duelo |= {passo[2] for passo in passos if passo[1] == "duelo"}
        rotulos = {passo[2] for passo in passos if passo[1] == "rotulo"}
        pedidos = set()
        for passo in passos:
            pedidos |= set(passo[2]) if passo[1] == "pergunta" else {passo[2]} if passo[1] == "vai" else \
                {passo[3]} if passo[1] in ("se", "sem") else set()
        if rotulos != pedidos:
            erros.append(f"cena {nome}: rótulos sem par: {', '.join(sorted(rotulos ^ pedidos))}")
        for idioma in ("pt", "en"):
            try:
                texto_dela = escrever(passos, idioma)
            except Erro as erro:
                erros.append(f"cena {nome}, {idioma}: {erro}")
                continue
            if len(rotulos) > MAXIMO_DE_ROTULOS or len(texto_dela.encode()) > MAXIMO_DE_TEXTO // 2:
                erros.append(f"cena {nome}: rótulos ou texto demais")
            # Um lugar do texto do disco pelo número só existe no idioma de onde ele foi tirado; o nome do jogador, em todos.
            if set(re.findall(r"\bL[0-9A-F]{4}\b", texto_dela)) - {"L125A"}:
                erros.append(f"cena {nome}: um salto para dentro do texto original")
            erros += [f"cena {nome}, {idioma}: {erro}" for erro in _tela_errada(cena, texto_dela, do_jogo[idioma])]
            faltam = set(re.sub(r"\{[^}]*\}", "", texto_dela)) - letras
            if faltam:
                erros.append(f"cena {nome}, {idioma}: letras que o jogo não tem: {''.join(sorted(faltam))}")
        for quem in {passo[2] for passo in passos if passo[1] == "duelo"} - set(HISTORIA):
            erros.append(f"cena {nome}: duelo contra {quem}, que não está em HISTORIA")
        if any(passo[1] == "duelo" for passo in passos) and "won" not in cena:
            erros.append(f"cena {nome}: um duelo sem marca de vitória (COM_DUELO)")
    for quem, ficha in HISTORIA.items():
        if ("libera" in ficha) == (quem in com_duelo):
            erros.append(f"{quem}: " + ("tem \"libera\" e um duelo na história" if quem in com_duelo else
                                        "não tem duelo na história nem \"libera\": nunca apareceria"))
        if "libera" in ficha and ficha["libera"]["beat"] not in {**JOGO, **RIVAIS, **HISTORIA}:
            erros.append(f"{quem}: \"libera\" pede vitórias sobre {ficha['libera']['beat']}, que não existe")
    return erros


CENAS = [cena["id"] for cena, _ in _cenas()] if ROTEIRO.is_file() else []


if __name__ == "__main__":
    import sys
    for erro in conferir():
        print("erro:", erro, file=sys.stderr)
    for cena, passos in _cenas():
        if len(sys.argv) < 3 or cena["id"] in sys.argv[2:]:
            print(cena)
            print(escrever(passos, sys.argv[1] if len(sys.argv) > 1 else "pt"))
